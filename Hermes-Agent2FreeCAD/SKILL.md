---
name: cad-drawing
description: "Create DXF drawings and verify their PNG previews"
version: 0.1.0
metadata:
  hermes:
    tags: [cad, dxf, drawing, mcp, preview, mechanical]
---

# 2D drawings with a drawing MCP server

## When to Use

Use when the user asks for a DXF/DWG drawing, a rectangle/block/pattern, an electrical panel schematic, or a PNG preview of a drawing, and a drawing MCP server (e.g. `aiblueprint-mcp`) is connected. Coordinates are absolute in drawing units — read `$INSUNITS` from the saved file before placing anything. With `aiblueprint-mcp` the file is written in metres (`$INSUNITS` 6) and `drawing create` rejects a `units` argument, so design in metres (mm ÷ 1000); mm numbers produce geometry 1000× too large while every label still says mm.

## Procedure

1. `drawing list` — note the current handle and whether the target file already exists.
2. `drawing create` with `data: {name: "teste"}` → returns a handle and `save_path`; check the path ends in `.dxf`.
3. One entity per call with `entity create_rectangle` (or `create_line` / `create_circle` / `create_polyline`). `create_rectangle` stores a closed rectangle as one LWPOLYLINE with the 70=1 flag; `create_polyline` closes only when you repeat the first vertex and may still carry 70=0 — verifiers must treat a repeated first point as closed.
4. Verify before saving: `entity list` for count/type, `entity measure` on the new id for area/perimeter. Area 5000 and perimeter 300 means 100×50 is correct — the create response only returns a handle. For a multi-entity drawing, also parse the saved DXF and compare the bounding boxes of the rectangles: any overlap that is not a deliberate junction is a layout bug, and text/box collisions only show up this way. Beware L-shaped polylines — their bbox can overlap a neighbour while the ink does not, so re-check segment endpoints when a bbox hit looks like a false positive.
5. `drawing save` to the target path, then re-read the DXF and confirm the vertices and the closed flag. Edits and moves need an explicit save; the file on disk lags the session until you save.
6. Preview with `view preview` (DXF + PNG via LibreCAD) or `view export {format: png}`, then check the PNG with the rule below — a returned path is not a preview.

## Check the preview, not the path

A PNG that exists but holds only a page/frame border is a failed preview. `python scripts/render_preview.py <drawing.dxf> <out.png>` renders lines, polylines, circles and TEXT from the saved DXF and prints a check: ink pixel count, ink bounding box, and the ink aspect against the geometry aspect. A parser that drops TEXT gives a plausible-looking preview with every label missing — confirm the labels appear, not just that lines do. Accept only when ink is present, the ink box stays clear of the image edges (a frame touches them), and the ink aspect matches the geometry within a few percent. If the server's preview fails that check, render with the script and keep the script's file as the deliverable — not the blank one.

Replace, don't duplicate: once you have one good preview, remove stray tool-generated copies (`aiblueprint_preview.*`, `*_preview.png`) so the user opens a single file.

## Things to avoid

- Do not report dimensions you did not read back from the file (measure, or parsed vertices).
- Do not hand-roll a renderer by eye each time — use the script so the check is repeatable.
- Do not claim the drawing is correct from `ok: true` or from a non-zero file size.
- Do not design a multi-block layout by eye and skip the bbox pass: device-box and label collisions are the usual defect in a panel schematic, and `entity list` does not report them.

## Response style

The user writes in Portuguese; answer in Portuguese with a short verified report: file path, entity count, measured dimensions/area, preview path, and any caveat. Don't replay tool calls or paste DXF dumps.

## See also

`scripts/render_preview.py` — DXF→PNG renderer (lines, polylines, circles, TEXT) with a content check (needs Pillow).
`references/panel-schematic.md` — layout grid and conventions for electrical panel schematics.