"""Write the canonical ONNX opset 20 operator list to spec/opset20.json."""

import json
from pathlib import Path

import onnx
from onnx import defs

OPSET = 20
ONNX_RELEASE = "1.15.0"  # The release that introduced opset 20.
OUTPUT = Path(__file__).parents[1] / "spec" / "opset20.json"


def category(schema):
    """Return the ONNX source folder that defines the operator, e.g. "math"."""
    path = schema.file.replace("\\", "/")
    return path.split("/defs/")[-1].split("/")[0]


def main():
    if onnx.__version__ != ONNX_RELEASE or defs.onnx_opset_version() != OPSET:
        raise SystemExit(f"Needs onnx=={ONNX_RELEASE}, found {onnx.__version__}")

    # The empty domain is the core "ai.onnx" operator set.
    schemas = sorted(
        (s for s in defs.get_all_schemas() if s.domain == ""),
        key=lambda s: s.name,
    )
    spec = {
        "opset": OPSET,
        "onnx_release": ONNX_RELEASE,
        "deprecated": [s.name for s in schemas if s.deprecated],
        "operators": [
            {
                "name": s.name,
                "since_version": s.since_version,
                "category": category(s),
            }
            for s in schemas
            if not s.deprecated
        ],
    }
    OUTPUT.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(spec['operators'])} operators -> {OUTPUT}")


if __name__ == "__main__":
    main()
