"""Tests for the packer, as listed in section 4 of spec/layout.md."""

import random

import pytest

from py2xlsx.packer import MAX_COLUMNS, MAX_ROWS, Block, Position, pack

# A title row and column A take up space on every sheet.
TALLEST = MAX_ROWS - 1
WIDEST = MAX_COLUMNS - 1


def test_one_block_starts_at_b2():
    assert pack([Block("x", 3, 4, "fc1")]) == {"x": Position("fc1", 1, 2, 2)}


def test_spec_example():
    positions = pack(
        [
            Block("fc1.weight", 4, 3, "fc1"),
            Block("fc1.bias", 1, 4, "fc1"),
            Block("Gemm output", 1, 4, "fc1"),
            Block("Relu output", 1, 4, "fc1"),
        ]
    )
    assert [p.row for p in positions.values()] == [2, 8, 11, 14]
    assert {p.column for p in positions.values()} == {2}


def test_new_label_starts_a_new_sheet():
    positions = pack([Block("x", 3, 3, "fc1"), Block("y", 3, 3, "fc2")])
    assert positions["y"] == Position("fc2", 1, 2, 2)


def test_repeated_label_returns_to_its_sheet():
    positions = pack(
        [Block("x", 3, 3, "fc1"), Block("y", 3, 3, "fc2"), Block("z", 3, 3, "fc1")]
    )
    assert positions["z"] == Position("fc1", 1, 7, 2)


def test_block_that_exactly_fills_an_empty_sheet():
    positions = pack([Block("x", TALLEST, WIDEST, "fc1")])
    assert positions["x"] == Position("fc1", 1, 2, 2)


@pytest.mark.parametrize("rows, columns", [(TALLEST + 1, 1), (1, WIDEST + 1)])
def test_block_too_big_for_a_sheet(rows, columns):
    with pytest.raises(ValueError) as error:
        pack([Block("big", rows, columns, "fc1")])
    for detail in ("big", f"{rows:,} × {columns:,}", "1,048,575 × 16,383"):
        assert detail in str(error.value)


def test_block_that_exactly_fills_the_rows_left():
    # "x" ends on row 11, so "y" has its title on row 13 and starts on row 14.
    left = MAX_ROWS - 13
    fits = pack([Block("x", 10, 1, "fc1"), Block("y", left, 1, "fc1")])
    assert fits["y"] == Position("fc1", 1, 14, 2)

    spills = pack([Block("x", 10, 1, "fc1"), Block("y", left + 1, 1, "fc1")])
    assert spills["y"] == Position("fc1", 2, 2, 2)


def test_later_blocks_stay_on_the_continuation_sheet():
    positions = pack(
        [
            Block("x", 10, 1, "fc1"),
            Block("y", TALLEST - 5, 1, "fc1"),
            Block("other", 1, 1, "fc2"),
            Block("z", 1, 1, "fc1"),
        ]
    )
    assert positions["y"].sheet == 2
    assert positions["z"].sheet == 2
    assert positions["other"].sheet == 1


def test_duplicate_name():
    with pytest.raises(ValueError, match="x"):
        pack([Block("x", 1, 1, "fc1"), Block("x", 1, 1, "fc2")])


def test_empty_list():
    assert pack([]) == {}


def random_blocks(seed):
    """Return up to 60 blocks, some of them big enough to spill over."""
    rng = random.Random(seed)
    return [
        Block(
            name=f"block {i}",
            rows=rng.randint(1, rng.choice([5, 1_000, TALLEST])),
            columns=rng.randint(1, rng.choice([5, WIDEST])),
            label=rng.choice("abcd"),
        )
        for i in range(rng.randint(1, 60))
    ]


@pytest.mark.parametrize("seed", range(100))
def test_fuzz(seed):
    blocks = random_blocks(seed)
    positions = pack(blocks)
    assert list(positions) == [block.name for block in blocks]

    ends = {}  # The sheet and last row used so far, for each label.
    for block in blocks:
        position = positions[block.name]
        assert position.label == block.label

        last_row = position.row + block.rows - 1
        assert position.row >= 2 and last_row <= MAX_ROWS
        assert position.column == 2
        assert position.column + block.columns - 1 <= MAX_COLUMNS

        # Going strictly downwards also means that blocks never overlap.
        sheet, end = ends.get(block.label, (1, -1))
        if position.sheet == sheet:
            assert position.row == end + 3
        else:
            assert position.sheet == sheet + 1
            assert position.row == 2
            assert end + 2 + block.rows > MAX_ROWS
        ends[block.label] = (position.sheet, last_row)

    assert pack(blocks) == positions
