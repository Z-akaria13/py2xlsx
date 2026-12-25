"""Build the tracker page from the operator list and a pytest JUnit report.

Usage: python scripts/build_tracker.py results.xml site/index.html
"""

import json
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from html import escape
from pathlib import Path

SCRIPTS = Path(__file__).parent
SPEC = SCRIPTS.parent / "spec" / "opset20.json"
TEMPLATE = SCRIPTS / "tracker_template.html"

DONE, STARTED, TODO = "implemented", "in progress", "not implemented"
ICONS = {DONE: "✓", STARTED: "◐", TODO: "○"}


def operator_name(test_name):
    """Map test_Conv, test_Conv__padding and test_Conv[case] to Conv."""
    return test_name.split("[")[0].removeprefix("test_").split("__")[0]


def outcome(case):
    """Classify one test case as "passed", "stub" or "failed"."""
    if len(case.findall("failure")) == 1 and case.find("error") is None:
        message = case.find("failure").get("message", "")
        return "stub" if message.startswith("NotImplementedError") else "failed"
    if any(case.find(tag) is not None for tag in ("failure", "error", "skipped")):
        return "failed"
    return "passed"


def read_outcomes(report):
    """Return {operator name: set of test outcomes} for tests under tests/ops."""
    outcomes = defaultdict(set)
    for case in ET.parse(report).iter("testcase"):
        if case.get("classname", "").startswith("tests.ops."):
            outcomes[operator_name(case.get("name"))].add(outcome(case))
    return outcomes


def status(outcomes):
    if outcomes == {"passed"}:
        return DONE
    if outcomes == {"stub"}:
        return TODO
    return STARTED


def render_category(name, operators, statuses):
    done = sum(statuses[op["name"]] == DONE for op in operators)
    items = "\n".join(
        f'<li data-status="{statuses[op["name"]]}">'
        f'<a href="https://onnx.ai/onnx/operators/onnx__{op["name"]}.html">'
        f'<span class="icon" aria-hidden="true">{ICONS[statuses[op["name"]]]}</span>'
        f'{escape(op["name"])}-{op["since_version"]}'
        f'<span class="sr-only">, {statuses[op["name"]]}</span></a></li>'
        for op in operators
    )
    title = escape(name.replace("_", " ").capitalize())
    return (
        f'<section><h2>{title} <span class="count">{done} / {len(operators)}</span></h2>'
        f"\n<ul>\n{items}\n</ul></section>"
    )


def main(report, output):
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    operators = spec["operators"]
    outcomes = read_outcomes(report)

    # The list is the boundary: every operator is tested, and nothing else is.
    expected = {op["name"] for op in operators}
    if expected != set(outcomes):
        raise SystemExit(
            "Tests do not match spec/opset20.json.\n"
            f"  Operators with no test: {sorted(expected - set(outcomes))}\n"
            f"  Tests for unknown operators: {sorted(set(outcomes) - expected)}"
        )

    statuses = {name: status(outcomes[name]) for name in expected}
    counts = {s: list(statuses.values()).count(s) for s in ICONS}
    categories = defaultdict(list)
    for op in operators:
        categories[op["category"]].append(op)

    values = {
        "OPSET": spec["opset"],
        "RELEASE": spec["onnx_release"],
        "TOTAL": len(operators),
        "DONE": counts[DONE],
        "STARTED": counts[STARTED],
        "TODO": counts[TODO],
        "PERCENT": f"{100 * counts[DONE] / len(operators):.1f}",
        "CATEGORIES": "\n".join(
            render_category(name, ops, statuses)
            for name, ops in sorted(categories.items())
        ),
    }
    page = TEMPLATE.read_text(encoding="utf-8")
    for key, value in values.items():
        page = page.replace(f"{{{{{key}}}}}", str(value))

    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(page, encoding="utf-8")
    print(f"{counts[DONE]} / {len(operators)} implemented -> {output}")


if __name__ == "__main__":
    main(*sys.argv[1:])
