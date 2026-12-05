#!/usr/bin/env python3
"""Check exported ad files against the plan: every shot present, the right size and ratio, the right name.

Usage:
  python3 check_exports.py <plan.json> <exports-folder> [--json]

Standard library only. Reads each file's real pixel size from its header (PNG, JPEG, and the track header of MP4
or MOV), so a file renamed to look right is still caught. Reads files on this computer only; sends nothing.
Safe zones are about where things sit inside the picture: this script cannot see them. Look by eye.
Exit code: 0 = every shot passes, 1 = something is missing or wrong, 2 = the plan or folder could not be read.
"""
import json, os, re, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PLACEMENTS = {k: v for k, v in json.load(open(os.path.join(HERE, "placements.json"))).items() if not k.startswith("_")}
RATIO_TOLERANCE = 0.01  # Meta publishes 1% for Stories; used for every placement (Google's tolerance not published)
NAME = re.compile(r"^(?P<stem>[a-z0-9-]+_[a-z0-9-]+_[a-z0-9_]+?)_(?P<w>\d+)x(?P<h>\d+)_v(?P<v>\d{2})\.(?P<ext>[a-z0-9]+)$")


def png_size(b):
    if b[:8] == b"\x89PNG\r\n\x1a\n" and b[12:16] == b"IHDR":
        return struct.unpack(">II", b[16:24])
    return None


def jpeg_size(path):
    with open(path, "rb") as f:
        if f.read(2) != b"\xff\xd8":
            return None
        while True:
            m = f.read(2)
            if len(m) < 2 or m[0] != 0xFF:
                return None
            if m[1] in (0xD8, 0x01) or 0xD0 <= m[1] <= 0xD7:
                continue
            ln = struct.unpack(">H", f.read(2))[0]
            if m[1] in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                f.read(1)
                h, w = struct.unpack(">HH", f.read(4))
                return w, h
            f.seek(ln - 2, 1)


def mp4_size(path):
    """Width and height from the first video track header (tkhd) with a non-zero size."""
    data = open(path, "rb").read()

    def boxes(start, end):
        i = start
        while i + 8 <= end:
            size, typ = struct.unpack(">I4s", data[i:i + 8])
            hdr = 8
            if size == 1:
                size, hdr = struct.unpack(">Q", data[i + 8:i + 16])[0], 16
            elif size == 0:
                size = end - i
            if size < hdr:
                return
            yield typ, i + hdr, i + size
            i += size

    def walk(start, end):
        for typ, s, e in boxes(start, end):
            if typ in (b"moov", b"trak"):
                r = walk(s, e)
                if r:
                    return r
            elif typ == b"tkhd":
                ver = data[s]
                off = s + (96 if ver == 1 else 84)  # width and height are the last 8 bytes (16.16 fixed point)
                w, h = struct.unpack(">II", data[off - 8:off])
                if w and h:
                    return w >> 16, h >> 16
        return None

    return walk(0, len(data))


def real_size(path, ext):
    try:
        if ext == "png":
            return png_size(open(path, "rb").read(32))
        if ext in ("jpg", "jpeg"):
            return jpeg_size(path)
        if ext in ("mp4", "mov"):
            return mp4_size(path)
    except (OSError, struct.error, IndexError):
        return None
    return None


def main():
    args = [x for x in sys.argv[1:] if not x.startswith("--")]
    as_json = "--json" in sys.argv
    if len(args) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        plan = json.load(open(args[0], encoding="utf-8"))
    except (OSError, ValueError) as e:
        print("Could not read the plan: %s" % e, file=sys.stderr)
        return 2
    root = args[1]
    if not os.path.isdir(root):
        print("No such folder: %s" % root, file=sys.stderr)
        return 2

    shots = {s["id"]: s for s in plan["shots"]}
    seen = {}
    lines = []  # (status, file or shot, message)

    for dirpath, _, files in os.walk(root):
        for fn in sorted(files):
            if fn.startswith("."):
                continue
            path = os.path.join(dirpath, fn)
            rel = os.path.relpath(path, root)
            m = NAME.match(fn)
            if not m:
                lines.append(("FAIL", rel, "name does not follow <campaign>_<angle>_<placement>_<W>x<H>_v<NN>.<ext>"))
                continue
            stem, ext = m.group("stem"), m.group("ext")
            shot = shots.get(stem)
            if not shot:
                lines.append(("FAIL", rel, "not in the plan (no shot called %s)" % stem))
                continue
            seen.setdefault(stem, []).append(rel)
            p = PLACEMENTS[shot["placement"]]
            if ext == "jpeg":
                ext = "jpg"
            if ext not in p["formats"]:
                lines.append(("FAIL", rel, "%s is not accepted for this placement (use %s)" % (ext, " or ".join(p["formats"]))))
                continue
            size = real_size(path, ext)
            if not size:
                lines.append(("WARN", rel, "could not read the pixel size from the file; open it and check by eye"))
                continue
            w, h = size
            named = (int(m.group("w")), int(m.group("h")))
            msgs, status = [], "PASS"
            if named != (w, h):
                status = "FAIL"
                msgs.append("name says %dx%d but the file is %dx%d" % (named + (w, h)))
            target = p["ratio"][0] / p["ratio"][1]
            if abs((w / h) - target) / target > RATIO_TOLERANCE:
                status = "FAIL"
                msgs.append("%dx%d is the wrong shape for %s (needs %s)" % (w, h, shot["placement"], shot["target_ratio"]))
            else:
                rec, mn = p.get("recommended"), p.get("minimum")
                if mn and ((mn[0] and w < mn[0]) or (mn[1] and h < mn[1])):
                    status = "FAIL"
                    msgs.append("%dx%d is below the minimum %sx%s" % (w, h, mn[0] or "-", mn[1] or "-"))
                elif rec and (w < rec[0] or h < rec[1]):
                    status = "WARN" if status == "PASS" else status
                    msgs.append("%dx%d is the right shape but smaller than the recommended %dx%d" % (w, h, rec[0], rec[1]))
                elif not rec:
                    msgs.append("shape is right; the platform's pixel size for this placement is not checked")
            kb = os.path.getsize(path) / 1024
            if p.get("max_kb") and kb > p["max_kb"]:
                status = "FAIL"
                msgs.append("%.0f KB is over the %d KB limit" % (kb, p["max_kb"]))
            if os.path.basename(dirpath) != shot["folder"]:
                status = "WARN" if status == "PASS" else status
                msgs.append("sits in '%s', not in the '%s' folder" % (os.path.basename(dirpath) or ".", shot["folder"]))
            lines.append((status, rel, "; ".join(msgs) or "%dx%d, right shape and size" % (w, h)))

    for sid, s in shots.items():
        if sid not in seen:
            lines.append(("MISSING", sid, "no file for this shot (%s)" % s["label"]))

    counts = {k: sum(1 for x in lines if x[0] == k) for k in ("PASS", "WARN", "FAIL", "MISSING")}
    verdict = "FAIL" if counts["FAIL"] or counts["MISSING"] else "PASS"
    result = {"verdict": verdict, "counts": counts, "planned_shots": len(shots),
              "lines": [{"status": a, "item": b, "detail": c} for a, b, c in lines],
              "not_checked": "safe zones, spelling of any text, and whether the picture matches the brief: look by eye"}
    if as_json:
        print(json.dumps(result, indent=2))
    else:
        for a, b, c in lines:
            print("%-8s %s: %s" % (a, b, c))
        print("\n%s. %d planned shots: %d pass, %d warn, %d fail, %d missing." % (
            verdict, len(shots), counts["PASS"], counts["WARN"], counts["FAIL"], counts["MISSING"]))
        print("Not checked by this script: " + result["not_checked"] + ".")
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
