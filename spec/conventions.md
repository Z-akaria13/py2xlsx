# Conventions

Status: draft

Rules shared by every operator. Where tensors go in the workbook is covered in
[layout.md](layout.md).

## 1. Scope

The input is a PyTorch model exported with `torch.onnx.export` at opset 20.

- **Static:** every shape is known when the workbook is built.
- **DAG:** no loops or branches in the graph.
- **Inference:** the model is exported in eval mode.

The test for an operator is: can a static PyTorch model produce it? Of the 191
operators in [opset20.json](opset20.json), 178 are in scope.

| Status | Operators | Reason |
|---|---|---|
| Later (4) | `If`, `Loop`, `Scan`, `SequenceMap` | Loops and branches |
| Out (4) | `NonZero`, `Unique`, `Compress`, `NonMaxSuppression` | Output size depends on the data |
| Out (4) | `StringConcat`, `StringNormalizer`, `StringSplit`, `RegexFullMatch` | PyTorch has no string tensors |
| Out (1) | `ImageDecoder` | Images are decoded before the model |

Anything unsupported stops the build with an error that names the operator and
the reason. It never produces a workbook with wrong values.

## 2. Values

- Supported types are float32, float64, int32, int64 and bool.
- Spreadsheets calculate in float64. Float32 rounding is not imitated.
- Bools are stored as 1 and 0, because `SUMPRODUCT` ignores `TRUE` in a range.
- Integers must stay within ±2^53, the largest range float64 holds exactly.
- Spreadsheets have no NaN or infinity. Results are only defined where ONNX
  gives a finite value.

## 3. Formulas

One cell holds one value, from one plain formula. There are no array formulas,
spilling, macros or circular references.

| Group | Allowed |
|---|---|
| Arithmetic | `+ - * / ^`, `SUM`, `SUMPRODUCT`, `ABS`, `SIGN`, `SQRT`, `MOD`, `INT`, `ROUND`, `FLOOR.MATH`, `CEILING.MATH` |
| Curves | `EXP`, `LN`, `TANH`, `ERF.PRECISE`, trigonometric and hyperbolic functions |
| Branching | `MAX`, `MIN`, `IF`, `AND`, `OR`, `NOT`, comparisons |
| Lookup | `INDEX`, `MATCH`, `LARGE`, `SMALL` |
| Random operators only | `RAND`, `NORM.INV` |

- A new function joins the list only after it works in both Excel and
  LibreOffice.
- Operators that only move values, such as `Reshape`, use plain references like
  `=B3`.
- Negated values are wrapped in brackets, because spreadsheets read `-2^2` as 4.
- A formula may have at most 8,192 characters, and a function at most 255
  arguments. Beyond that, the operator uses working cells.

## 4. Working cells

An operator uses working cells for intermediate values when:

- several outputs share a step, such as the sum in `Softmax`
- a single formula would be over the limits above
- it is unrolled over steps, as in `LSTM`

## 5. What "implemented" means

An operator is implemented when it passes all four kinds of test.

1. **ONNX's cases.** Every single-operator case shipped with ONNX 1.15.0 that
   uses supported types. 163 of the 178 operators have at least one.
2. **Fuzzing.** Random shapes, values and attributes, compared with ONNX's
   reference evaluator. A failure reports the seed that reproduces it.
3. **Formula rules.** Only allowed functions, and one value per cell.
4. **Refusals.** Unsupported types, attributes and shapes give a clear error.

The tests run in LibreOffice on GitHub. An operator is also checked in Excel
before it is called done.

### Tolerance

The reference runs in float64 where the operator allows it, to match the
spreadsheet.

| Level | Meaning | Examples |
|---|---|---|
| Exact | Equal once both are rounded to the tensor's type | `Relu`, `MaxPool`, `Reshape` |
| Close | Within 1e-9, relative or absolute | `Gemm`, `Conv`, `Softmax` |
| Distribution | Shape, mean and spread match | `RandomNormal`, `Bernoulli` |

An operator may use a looser tolerance if its spec says why.
