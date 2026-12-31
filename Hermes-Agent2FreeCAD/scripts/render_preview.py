#!/usr/bin/env python3
"""Render a DXF (LWPOLYLINE / LINE / CIRCLE / TEXT) to a PNG preview and check the render.

Usage: python render_preview.py <drawing.dxf> <out.png> [--width 1600]
Exit 0 when the image contains the drawing, 1 when it looks empty or frame-only.
"""
import argparse
import pathlib
import sys

from PIL import Image, ImageDraw, ImageFont

INSUNITS = {1: "in", 2: "ft", 4: "mm", 5: "cm", 6: "m"}
GRID_STEPS = [1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000]


def read_pairs(path):
    lines = path.read_text(errors="ignore").splitlines()
    return [(lines[i].strip(), lines[i + 1].strip())
            for i in range(0, len(lines) - 1, 2)]


def parse(path):
    pairs = read_pairs(path)
    units = "unidades"
    for i, (code, val) in enumerate(pairs):
        if val == "$INSUNITS" and i + 1 < len(pairs) and pairs[i + 1][0] == "70":
            try:
                units = INSUNITS.get(int(float(pairs[i + 1][1])), "unidades")
            except ValueError:
                pass

    entities, current = [], None
    for code, val in pairs:
        if code == "0":
            if current:
                entities.append(current)
            current = {"type": val, "body": []}
        elif current is not None:
            current["body"].append((code, val))
    if current:
        entities.append(current)

    shapes, texts = [], []
    for entity in entities:
        body, kind = entity["body"], entity["type"]
        if kind == "CIRCLE":
            xs = [float(v) for c, v in body if c == "10"]
            ys = [float(v) for c, v in body if c == "20"]
            rs = [float(v) for c, v in body if c == "40"]
            if xs and ys and rs:
                shapes.append(("circle", (xs[0], ys[0], rs[0])))
        elif kind in ("LWPOLYLINE", "LINE"):
            pts = list(zip((float(v) for c, v in body if c == "10"),
                           (float(v) for c, v in body if c == "20")))
            if kind == "LWPOLYLINE" and pts and any(
                    int(float(v)) & 1 for c, v in body if c == "70"):
                pts = pts + [pts[0]]
            if len(pts) >= 2:
                shapes.append(("poly", pts))
        elif kind == "TEXT":
            d = dict(body)
            if "1" in d and "10" in d and "20" in d:
                texts.append((float(d["10"]), float(d["20"]),
                              float(d.get("40", 2.5)), d["1"]))
    return shapes, texts, units


def bounds(shapes):
    xs, ys = [], []
    for kind, value in shapes:
        if kind == "circle":
            cx, cy, r = value
            xs += [cx - r, cx + r]
            ys += [cy - r, cy + r]
        else:
            xs.extend(x for x, _ in value)
            ys.extend(y for _, y in value)
    return min(xs), min(ys), max(xs), max(ys)


def render(shapes, texts, units, width, out_path):
    minx, miny, maxx, maxy = bounds(shapes)
    gw, gh = maxx - minx, maxy - miny
    if gw <= 0 or gh <= 0:
        print("FAIL: geometry has zero extent")
        return 1

    height = int(width * 0.75)
    pad = int(width * 0.05)
    caption_h = int(height * 0.10)
    plot_h = height - 2 * pad - caption_h
    scale = min((width - 2 * pad) / gw, plot_h / gh)

    def px(x, y):
        return (pad + (x - minx) * scale, pad + (maxy - y) * scale)

    img = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(img)
    line_w = max(2, int(round(width * 0.0018)))

    step = next((s for s in GRID_STEPS if gw / s <= 12), GRID_STEPS[-1])
    for gx in range(int(minx // step) * step, int(maxx) + step, step):
        draw.line([px(gx, miny), px(gx, maxy)], fill=(232, 232, 232), width=1)
    for gy in range(int(miny // step) * step, int(maxy) + step, step):
        draw.line([px(minx, gy), px(maxx, gy)], fill=(232, 232, 232), width=1)

    for kind, value in shapes:
        if kind == "circle":
            cx, cy, r = value
            draw.ellipse([px(cx - r, cy + r), px(cx + r, cy - r)],
                         outline="black", width=line_w)
        else:
            draw.line([px(x, y) for x, y in value], fill="black",
                      width=line_w, joint="curve")

    for x, y, h, s in texts:
        size = max(6, int(round(h * scale)))
        try:
            font = ImageFont.truetype("arial.ttf", size)
        except OSError:
            font = ImageFont.load_default()
        tx, ty = px(x, y)
        draw.text((tx, ty - size * 0.85), s, fill="black", font=font)

    try:
        cap = ImageFont.truetype("arial.ttf", max(16, int(width * 0.016)))
    except OSError:
        cap = ImageFont.load_default()
    draw.text((pad, pad + plot_h + 12),
              f"{gw*1000:.6g} x {gh*1000:.6g} mm (file units: {units})   |   "
              f"{len(shapes)} line/polyline   |   {len(texts)} text",
              fill="black", font=cap)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)
    return check(out_path, gw / gh, width, pad, plot_h)


def check(path, expected_aspect, width, pad, plot_h):
    im = Image.open(path).convert("L")
    box = (pad, pad, width - pad, pad + plot_h)
    mask = im.point(lambda v: 255 if v < 128 else 0)
    ink = mask.crop(box).histogram()[255]
    bbox = mask.crop(box).getbbox()
    if bbox is None or ink <= 200:
        print(f"ink pixels: {ink}")
        print("FAIL: preview is blank")
        return 1
    bx0, by0, bx1, by1 = bbox
    aspect = (bx1 - bx0) / max(1, by1 - by0)
    framed = (bx0 > 1 and bx1 < box[2] - box[0] - 2
              and by0 > 1 and by1 < box[3] - box[1] - 2)
    print(f"ink pixels: {ink}")
    print(f"ink bbox: ({bx0},{by0})-({bx1},{by1}) inside plot {box}")
    print(f"aspect: ink {aspect:.3f} vs geometry {expected_aspect:.3f}")
    ok = framed and abs(aspect - expected_aspect) <= 0.10 * expected_aspect
    print("PASS: preview contains the drawing" if ok else "FAIL: preview is blank or frame-only")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dxf")
    ap.add_argument("out")
    ap.add_argument("--width", type=int, default=1600)
    args = ap.parse_args()
    dxf, out = pathlib.Path(args.dxf), pathlib.Path(args.out)
    if not dxf.is_file():
        print(f"FAIL: {dxf} not found")
        return 1
    shapes, texts, units = parse(dxf)
    if not shapes:
        print("FAIL: no drawable entities in the DXF")
        return 1
    minx, miny, maxx, maxy = bounds(shapes)
    print(f"entities: {len(shapes)} shapes + {len(texts)} text   extent:"
          f" {maxx-minx:.6g} x {maxy-miny:.6g} {units}")
    return render(shapes, texts, units, args.width, out)


if __name__ == "__main__":
    sys.exit(main())
