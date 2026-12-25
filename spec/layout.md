# Layout

Status: draft

How tensors become blocks of cells, and where the packer puts them. The packer
only decides positions. It does not write formulas or connect one block to the
next.

## 1. From tensor to block

A block is a rectangle of cells holding one tensor. Its size depends only on the
tensor's shape.

| Tensor | Layout | Rows × columns |
|---|---|---|
| Scalar | One cell | 1 × 1 |
| `[C]` | One row | 1 × C |
| `[R, C]` | A grid | R × C |
| `[..., R, C]` | N grids stacked downwards, one blank row between them | N(R + 1) − 1 × C |
| `Conv` weights `[O, I, H, W]` | A grid of kernels: outputs down, inputs across | O(H + 1) − 1 × I(W + 1) − 1 |

Stacked grids follow row-major order, so `[2, 3, R, C]` stacks as (0,0), (0,1),
(0,2), (1,0), (1,1), (1,2).

`Conv` weights are the exception because stacking them all downwards can fill a
sheet: `[512, 512, 3, 3]` would need 1,048,575 rows. As a grid of kernels it
needs 2,047 × 2,047.

Tensors with a zero-length dimension are refused.

## 2. The packer

**Input:** an ordered list of blocks. Each has a unique name, a number of rows
and columns, and a sheet label.

**Output:** for each block, its label, a sheet number and the position of its
first cell. The sheet number is 1 unless the label has spilled over.

Rules:

1. Blocks with the same label share a sheet, in list order from top to bottom.
2. Each block has a title row above it and one blank row below it.
3. Values start in column B. Column A is for titles and index labels, so the
   first value on every sheet is in B2.
4. A sheet has 1,048,576 rows and 16,384 columns. A block that does not fit in
   the rows left goes on a continuation sheet, and so do all later blocks with
   that label. The blank row below a block may fall off the end of the sheet.
5. A block too big for an empty sheet is an error that names the block, its size
   and the limit. The title row and column A take up space, so the limit is
   1,048,575 × 16,383.
6. The same input always gives the same output.

The packer does not know what a layer or an operator is, how blocks are
connected, or what the sheets are called.

### Example

A `Linear` layer with 3 inputs and 4 outputs, then a `Relu`:

| Rows | Contents |
|---|---|
| 1 | Title: `fc1.weight` |
| 2–5 | Weights, B2:D5 |
| 7 | Title: `fc1.bias` |
| 8 | Bias, B8:E8 |
| 10 | Title: `Gemm` output |
| 11 | Values, B11:E11 |
| 13 | Title: `Relu` output |
| 14 | Values, B14:E14 |

Once formulas are added, B11 would be `=SUMPRODUCT(Input!B2:D2,B2:D2)+B8` and
B14 would be `=MAX(0,B11)`.

## 3. Choosing the sheet

There is one sheet per layer, plus `Input` first and `Output` last. A layer is a
PyTorch module that has weights. For each ONNX node, the first rule that applies
decides its sheet:

1. It uses a weight with a PyTorch name: the layer is that name without its last
   part, so `layer1.0.conv1.weight` gives `layer1.0.conv1`.
2. Its PyTorch label names a module that has weights: that module.
3. Otherwise, it joins the sheet of the node before it.
4. If there is no sheet yet, it starts one.

The order matters. A `Conv` merged with a `BatchNorm` carries the `BatchNorm`
label, but its weight keeps the right name. An `LSTM` has the right label, but
its weights are renamed to names like `val_16`.

Within a sheet, each node adds its weights, then its working cells, then its
outputs. A weight used by several nodes is stored once.

Layer sheets are named by number, in the order they first appear: `1`, `2`, `3`.
A continuation sheet adds its sheet number, such as `2 (2)`. PyTorch names are
not used, because spreadsheets limit sheet names to 31 characters.

## 4. Tests

These need neither Excel nor LibreOffice.

**Tensor to block**

- Each row of the table in section 1 gives the stated size.
- Fuzz: every element gets its own cell, inside the block.
- A zero-length dimension is refused.

**Packer**

- One block starts at B2.
- Two blocks on one sheet have a blank row and a title row between them.
- A new label starts a new sheet. A repeated label returns to its sheet.
- After a label spills over, a later block that would fit on its first sheet
  still goes on the continuation sheet.
- A block that exactly fills the sheet fits. One more row moves it to a
  continuation sheet, or is an error if the sheet was empty.
- The widest block fits. One more column is an error.
- Duplicate names are an error. An empty list gives no sheets.
- Fuzz: blocks never overlap, never leave the sheet, and keep their order.
- Fuzz: packing the same list twice gives the same result.

**Choosing the sheet**

- Small exported models give the expected sheets: a multi-layer network, a
  ResNet block with merged `BatchNorm`, an `LSTM`, a layer that is called more
  than once, and a model with no weights.

## 5. Not yet

- A contents sheet listing each sheet's operator and PyTorch layer
- An index of links at the top of each sheet
- Placing blocks side by side
- Splitting a tensor that is wider than a sheet
