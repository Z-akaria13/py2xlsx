# SheetyTorch

Compile neural networks into Excel workbooks that use formulas only, with ONNX
as the intermediate format.

**Progress: [operator tracker](https://z-akaria13.github.io/SheetyTorch/)**

## Scope

The target is ONNX opset 20: the 191 non-deprecated operators of the core
`ai.onnx` domain, as defined by ONNX 1.15.0. They are listed in
[`spec/opset20.json`](spec/opset20.json). `ai.onnx.ml` and training operators
are out of scope.

## Tests

Every operator has a test in `tests/ops`, and starts as a stub that raises
`NotImplementedError`. Name tests `test_<Operator>`, with an optional
`__<case>` suffix, such as `test_Conv__padding`. An operator counts as
implemented when all of its tests pass.

```
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install --group dev
python -m pytest --tb=no -q
```

To build the tracker locally:

```
python -m pytest --tb=no -q --junitxml=results.xml
python scripts/build_tracker.py results.xml site/index.html
```
