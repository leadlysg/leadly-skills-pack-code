#!/usr/bin/env python3
"""Crop one image to 1:1, 4:5, 9:16 and 1.91:1, never upscaling, with a safe-zone preview.

Usage: python3 crop_all.py photo.jpg [--focus 0.5,0.4] [--out ad-sizes]

--focus is the point to keep in the middle, as fractions of width and height from the top left
(0.5,0.5 is the centre, the default). Writes <out>/<name>-<ratio>.jpg (or .png when the image has
transparency), <out>/preview.png, and <out>/report.txt. Needs Pillow (pip install Pillow). No network.
"""
import argparse
import os
import sys

try:
    from PIL import Image, ImageDraw, ImageOps
except ImportError:
    sys.exit('Pillow is not installed. Install it with:  pip install Pillow')

# ratio label, (w, h) ratio, recommended size, minimum width, minimum height, where the numbers come from
SIZES = [
    ("1x1", (1, 1), (1080, 1080), 600, 600, "Feed square; 1080 x 1080 from Meta's right column guide"),
    ("4x5", (4, 5), (1440, 1800), 600, 750, "Facebook Feed: 1440 x 1800, minimum width 600, minimum height 750"),
    ("9x16", (9, 16), (1440, 2560), 500, 0, "Stories and Reels: 1440 x 2560, minimum width 500"),
    ("1.91x1", (191, 100), (1200, 628), 600, 0, "Landscape link ad; 1200 x 628 is our choice, not Meta's"),
]
# Stories safe zone from Meta's ads guide: keep text and logos out of the top 14%, bottom 35% and 6% each side.
SAFE = {"top": 0.14, "bottom": 0.35, "side": 0.06}


def crop_box(w, h, rw, rh, fx, fy):
    if w * rh >= h * rw:          # source is wider than the target ratio: keep full height
        ch, cw = h, round(h * rw / rh)
    else:                          # source is taller: keep full width
        cw, ch = w, round(w * rh / rw)
    left = min(max(round(fx * w - cw / 2), 0), w - cw)
    top = min(max(round(fy * h - ch / 2), 0), h - ch)
    return left, top, left + cw, top + ch


def safe_zone(img):
    over = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    w, h = img.size
    red = (220, 30, 30, 110)
    d.rectangle([0, 0, w, round(h * SAFE["top"])], fill=red)
    d.rectangle([0, h - round(h * SAFE["bottom"]), w, h], fill=red)
    d.rectangle([0, 0, round(w * SAFE["side"]), h], fill=red)
    d.rectangle([w - round(w * SAFE["side"]), 0, w, h], fill=red)
    return Image.alpha_composite(img.convert("RGBA"), over)


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("image")
    p.add_argument("--focus", default="0.5,0.5")
    p.add_argument("--out", default="ad-sizes")
    a = p.parse_args()

    try:
        fx, fy = (float(v) for v in a.focus.split(","))
        assert 0 <= fx <= 1 and 0 <= fy <= 1
    except (ValueError, AssertionError):
        sys.exit("STOP  --focus must be two numbers from 0 to 1, such as 0.5,0.4")

    try:
        src = ImageOps.exif_transpose(Image.open(a.image))
    except Exception as e:  # not an image, or a format Pillow cannot read
        sys.exit(f"STOP  cannot open '{a.image}' as an image ({e.__class__.__name__}). Send a JPG or PNG.")
    alpha = src.mode in ("RGBA", "LA") or (src.mode == "P" and "transparency" in src.info)
    src = src.convert("RGBA" if alpha else "RGB")
    w, h = src.size
    base = os.path.splitext(os.path.basename(a.image))[0]
    os.makedirs(a.out, exist_ok=True)

    lines = [f"Source: {base}, {w} x {h} pixels. Focus point: {fx:g}, {fy:g}.", ""]
    thumbs, warn_count = [], 0
    for label, (rw, rh), (tw, th), minw, minh, note in SIZES:
        box = crop_box(w, h, rw, rh, fx, fy)
        crop = src.crop(box)
        cw, ch = crop.size
        kept = round(100 * cw * ch / (w * h))
        status = []
        if cw >= tw:
            crop = crop.resize((tw, th), Image.LANCZOS)
        else:
            status.append(f"WARN  smaller than the recommended {tw} x {th}; kept at {cw} x {ch}, not enlarged")
        if cw < minw or (minh and ch < minh):
            status.append(f"TOO SMALL  below Meta's minimum ({minw} wide{f', {minh} high' if minh else ''}); "
                          f"Meta may refuse it or show it blurred. A bigger photo is needed for this size")
        if kept < 50:
            status.append(f"CHECK  this crop keeps only {kept}% of the photo; look at it before using it")
        ext = "png" if alpha else "jpg"
        path = os.path.join(a.out, f"{base}-{label}.{ext}")
        if alpha:
            crop.save(path)
        else:
            crop.save(path, quality=90, optimize=True)
        fw, fh = crop.size
        lines.append(f"{label:7} {fw} x {fh}  ({note})  crop from source at {box}, keeps {kept}% of it")
        for s in status:
            lines.append("        " + s)
            warn_count += 1
        thumbs.append((label, safe_zone(crop) if label == "9x16" else crop.convert("RGBA")))

    # One preview sheet: all four crops at the same height, the 9:16 one with the safe zone shaded red.
    H = 480
    scaled = [(lab, im.resize((max(1, round(im.width * H / im.height)), H), Image.LANCZOS)) for lab, im in thumbs]
    pad = 24
    sheet = Image.new("RGB", (sum(im.width for _, im in scaled) + pad * (len(scaled) + 1), H + 2 * pad + 20), "white")
    d = ImageDraw.Draw(sheet)
    x = pad
    for lab, im in scaled:
        sheet.paste(im, (x, pad), im)
        d.text((x, pad + H + 6), lab + (" (red = keep text out)" if lab == "9x16" else ""), fill="black")
        x += im.width + pad
    sheet.save(os.path.join(a.out, "preview.png"))

    lines += ["", "preview.png: all four sizes side by side; on 9x16 the red bands are where Stories and Reels",
              "cover the picture (top 14%, bottom 35%, 6% each side). Keep text and logos out of them."]
    report = "\n".join(lines)
    open(os.path.join(a.out, "report.txt"), "w", encoding="utf-8").write(report + "\n")
    print(report)
    print(f"\n{warn_count} warning(s). Files in {a.out}/")


if __name__ == "__main__":
    main()
