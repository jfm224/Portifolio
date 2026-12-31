---
name: panel-schematic
description: Layout grid and conventions for electrical panel/MCC schematics drawn with a DXF MCP.
metadata:
  hermes:
    tags: [cad, dxf, electrical, panel]
---

# Electrical panel / MCC schematics

Companion to `cad-drawing` when the drawing is a panel or motor-control
schematic rather than a single part. Same renderer and preview check apply.

## Sheet and units

- A3 landscape, border 10 mm: usable area 380 × 260 mm.
- With `aiblueprint-mcp` coordinates are metres (see the SKILL.md units rule),
  so 10 mm = 0.010 and 400 mm = 0.400. Keep one scale for the whole sheet.
- Text heights: 2.2 mm for labels and notes, 3 mm for device tags, 2.5 mm for
  titles. Anything below 2 mm is unreadable at A3.

## Layout grid (x, y in metres, origin bottom-left)

| Zone | Box | Contents |
|---|---|---|
| Power chain (top-left) | y 0.240–0.262 | Incoming rail at y 0.272, then devices in series with 0.025–0.030 gaps |
| Phase-failure relay | y 0.200–0.225 | Feed from the rail, contact symbol in the control chain |
| Control supply (lower-left) | y 0.120–0.155 | Fuse/circuit-breaker → 24 V supply → output bus |
| CLP + field device (top-right) | y 0.215–0.275 | Side by side, ~0.075 wide each, 0.008 gap; power and the one field interface only |
| Selector, safety chain, coil (middle-right) | y 0.115–0.195 | Selector box with position labels, safety chain, coil fed from the chain |
| State table (bottom-left) | x 0.020–0.220, y 0.015–0.060 | One row per selector position: what is energized / de-energized |
| Title block (bottom-right) | x 0.240–0.400, y 0.012–0.052 | Title, supply/controller, file name, scale, date |
| Notes (above the table) | y 0.075–0.115 | What was intentionally omitted, and why |

## Wiring conventions

- One rung per operating mode. AUTO branch comes from the controller output;
  EMERG branch comes from the standalone temperature controller's relay output.
  Both branches feed the same safety chain (phase-failure NC in series with
  emergency-stop NC) and then the contactor coil — that is what makes the
  positions mutually exclusive and the safety function common.
- The stopped position must open every branch, leaving only the controller and
  the control supply energized. Say so in the table, not only in the sketch.
- Tag every device (`Q1`, `K1`, `FR`, `F2`, `PS1`, `S1`) and give it a function
  line; a box with only a tag is not readable on a shop drawing.
- Draw the 0 V / neutral return as its own bus, never as a dangling line.
- If the controller's internal sensors and parameters are out of scope, state
  that explicitly in a note and label the field interface only (e.g. RS485 A/B).

## Text placement

- Keep labels inside their box or in the clear gap between boxes; a label whose
  baseline sits on a line reads as part of the line.
- Multi-line device labels go top-to-bottom in descending height (tag, function,
  rating).
- Notes run left-aligned in a column with consistent leading (≈0.006–0.008 m).

## Verification

- After `drawing save`, parse the DXF and list every rectangle's bbox. Overlaps
  between device boxes are defects; an L-shaped wire's bbox may overlap a box
  while its ink does not, so confirm with segment endpoints before "fixing" it.
- Check text inside/below the boxes it describes, and that no text crosses the
  border or another block.
- Render and confirm the labels are visible in the PNG (the renderer must parse
  TEXT), not only that the ink exists.