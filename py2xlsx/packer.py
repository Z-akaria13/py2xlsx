"""Decide where each block of cells goes. See section 2 of spec/layout.md."""

from dataclasses import dataclass

MAX_ROWS = 1_048_576
MAX_COLUMNS = 16_384

# Row 1 holds the first title and column A holds labels.
FIRST_ROW = 2
FIRST_COLUMN = 2
TALLEST = MAX_ROWS - FIRST_ROW + 1
WIDEST = MAX_COLUMNS - FIRST_COLUMN + 1


@dataclass(frozen=True)
class Block:
    name: str
    rows: int
    columns: int
    label: str


@dataclass(frozen=True)
class Position:
    """The first cell of a block. Rows and columns count from 1, so B2 is 2, 2."""

    label: str
    sheet: int
    row: int
    column: int


def pack(blocks):
    """Stack blocks downwards, one sheet per label. Return {name: Position}."""
    positions = {}
    next_free = {}  # The sheet and row where each label's next block starts.
    for block in blocks:
        if block.name in positions:
            raise ValueError(f"Two blocks are named {block.name!r}")
        if block.rows > TALLEST or block.columns > WIDEST:
            raise ValueError(
                f"Block {block.name!r} is {block.rows:,} × {block.columns:,}, "
                f"but a sheet only fits {TALLEST:,} × {WIDEST:,}"
            )

        sheet, row = next_free.get(block.label, (1, FIRST_ROW))
        if row + block.rows - 1 > MAX_ROWS:
            sheet, row = sheet + 1, FIRST_ROW
        positions[block.name] = Position(block.label, sheet, row, FIRST_COLUMN)

        # Leave a blank row, then a title row.
        next_free[block.label] = (sheet, row + block.rows + 2)
    return positions
