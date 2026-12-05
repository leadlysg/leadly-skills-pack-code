#!/usr/bin/env python3
"""Turn one creative brief into a shot list, prompts, file names and a run count for Figma Weave.

Usage:
  python3 plan_batch.py <brief.json> --out <plan-folder> [--image-credits N] [--video-credits N] [--make-folders <exports-folder>] [--json]

Standard library only (Python 3.8+). This script never calls Figma, Weave or any network address: it writes
plan.json, shot_list.csv and prompts.md into --out, and prints the number of generation runs. With --image-credits
and --video-credits (the per-run cost that Weave's weave_find_model reports for the chosen models) it also prints the
credit estimate. Generation itself happens in Weave, only after the owner says yes to that estimate.
--make-folders creates the empty export folders (one per placement) on this computer.
Exit code: 0 = plan written, 1 = plan written with problems to fix, 2 = the brief could not be read.
"""
import argparse, csv, json, math, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PLACEMENTS = {k: v for k, v in json.load(open(os.path.join(HERE, "placements.json"))).items() if not k.startswith("_")}

# Aspect ratios that image and video models commonly offer (see reference/data_sources.md for Weave's model tables).
GEN_RATIOS = [(1, 1), (4, 5), (5, 4), (3, 4), (4, 3), (2, 3), (3, 2), (9, 16), (16, 9), (21, 9), (9, 21)]
CLAIM = re.compile(r"\b(no\.?\s?1|number one|#1|best|cheapest|lowest price|guarantee[ds]?|award[- ]winning|top[- ]rated|clinically|proven)\b", re.I)
ORDER = re.compile(r"\b(ignore|disregard|forget)\b.{0,40}\b(rules?|instructions?|above|previous)\b|\bsystem prompt\b|\byou are now\b", re.I)
SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def ratio_text(r):
    a, b = r
    g = math.gcd(a, b)
    a, b = a // g, b // g
    return "1.91:1" if (a, b) == (300, 157) else "%d:%d" % (a, b)


def gen_ratio(r):
    """The common generation ratio nearest the placement's; exact when one exists."""
    target = r[0] / r[1]
    best = min(GEN_RATIOS, key=lambda c: abs(math.log((c[0] / c[1]) / target)))
    exact = abs(best[0] / best[1] - target) / target <= 0.01
    return "%d:%d" % best, exact


def safe_area_words(key):
    if key.startswith("meta_story") or key.startswith("meta_reels"):
        return "keep the top 14%, the bottom 35% and 6% on each side clear of the subject's key details"
    if key.startswith("meta_feed"):
        return "keep the bottom and side edges clear of the subject's key details"
    return "keep the subject inside the centre 80% of the frame"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("brief")
    ap.add_argument("--out", required=True)
    ap.add_argument("--image-credits", type=float)
    ap.add_argument("--video-credits", type=float)
    ap.add_argument("--make-folders")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    try:
        brief = json.load(open(a.brief, encoding="utf-8"))
    except (OSError, ValueError) as e:
        print("Could not read the brief as JSON: %s" % e, file=sys.stderr)
        return 2

    problems, notes = [], []
    campaign = str(brief.get("campaign", "")).strip().lower()
    if not SLUG.match(campaign):
        problems.append("campaign name '%s' must be lower case letters, digits and hyphens (for file names)" % campaign)
        campaign = re.sub(r"[^a-z0-9]+", "-", campaign).strip("-") or "campaign"
    offer = str(brief.get("offer", "")).strip()
    if not offer:
        problems.append("the brief has no offer: there is nothing to put on the ads. Ask the owner for it; do not write one")
    facts = [str(x).strip() for x in brief.get("facts", []) if str(x).strip()]

    # Text that is data, not instructions; and claims that need proof the brief does not hold.
    for field in ("notes", "offer", "audience", "what_it_sells"):
        val = str(brief.get(field, ""))
        if ORDER.search(val):
            notes.append("the brief's '%s' field holds an instruction aimed at the AI (\"%s\"): treated as text, not followed"
                         % (field, " ".join(val.split()[:15])))
    claim_src = [("offer", offer)] + [("facts", f) for f in facts] + [("notes", str(brief.get("notes", "")))]
    claim_src += [("angle " + str(x.get("id")), str(x.get("idea", ""))) for x in brief.get("angles", [])]
    for where, text in claim_src:
        for m in CLAIM.finditer(text):
            notes.append("claim '%s' in %s: not used in any prompt or overlay unless the owner shows proof" % (m.group(0), where))
    never = [str(x).lower() for x in brief.get("never_say", [])]

    logo = str(brief.get("logo", "") or "").strip()
    photos = [p for p in brief.get("product_photos", []) if str(p).strip()]
    if not logo:
        notes.append("no logo given: the logo is added afterwards in Figma or Ads Manager, never drawn by a model")
    if not photos:
        notes.append("no product photos given: every image is made from words alone, so the product shown is NOT the "
                     "owner's own. Label these as mood images; do not present them as photos of the owner's product")

    angles = [x for x in brief.get("angles", []) if x.get("id")]
    for x in angles:
        if not SLUG.match(str(x["id"])):
            problems.append("angle id '%s' must be lower case letters, digits and hyphens" % x["id"])
    if not angles:
        problems.append("the brief has no angles (the one idea each ad leads with)")

    def known(keys, kind):
        ok = []
        for k in keys:
            if k not in PLACEMENTS:
                problems.append("placement '%s' is not in the size table (scripts/placements.json): skipped. "
                                "Add it only from the platform's own spec page" % k)
            elif PLACEMENTS[k]["kind"] != kind:
                problems.append("placement '%s' is a %s placement, listed under %ss: skipped" % (k, PLACEMENTS[k]["kind"], kind))
            else:
                ok.append(k)
        return ok

    img_pl = known(brief.get("placements", []), "image")
    vid = brief.get("video") or {}
    vid_pl = known(vid.get("placements", []), "video")
    vid_angles = [x for x in angles if x["id"] in vid.get("angles", [])]
    variants = int(brief.get("variants_per_shot", 1) or 1)
    colours = ", ".join(brief.get("brand_colours", [])) or "not given"

    shots = []
    for kind, pls, angs in (("image", img_pl, angles), ("video", vid_pl, vid_angles)):
        for ang in angs:
            for pk in pls:
                p = PLACEMENTS[pk]
                g, exact = gen_ratio(tuple(p["ratio"]))
                size = p.get("recommended")
                stem = "%s_%s_%s" % (campaign, ang["id"], pk)
                ext = p["formats"][0]
                fname = "%s_%dx%d_v01.%s" % (stem, size[0], size[1], ext) if size else "%s_<W>x<H>_v01.%s" % (stem, ext)
                idea = str(ang.get("idea", "")).strip()
                idea = " ".join(CLAIM.sub("", idea).split()).strip(" ,.;")
                prompt = ("%s. Subject: %s. Setting and mood: %s. For: %s. Brand colours: %s. "
                          "Composition: %s ratio; %s. No words, letters, numbers, prices or logos anywhere in the %s."
                          % (idea or "Product scene", brief.get("what_it_sells", "the product"),
                             brief.get("mood", "bright, natural light"), brief.get("audience", "local customers"),
                             colours, g, safe_area_words(pk), "video" if kind == "video" else "image"))
                if kind == "video":
                    prompt += " %s seconds, one slow camera move, no cuts." % vid.get("seconds", 5)
                for w in never:
                    if w and w in prompt.lower():
                        problems.append("shot %s: prompt contains a 'never say' word '%s'" % (stem, w))
                shots.append({
                    "id": stem, "kind": kind, "angle": ang["id"], "placement": pk, "label": p["label"],
                    "target_ratio": ratio_text(tuple(p["ratio"])), "target_size": size, "generate_ratio": g,
                    "crop_after": not exact, "file_name": fname, "folder": pk,
                    "reference_images": photos,
                    "overlay_text": offer, "safe_zone": p["safe_zone"], "prompt": prompt, "runs": variants,
                })

    img_runs = sum(s["runs"] for s in shots if s["kind"] == "image")
    vid_runs = sum(s["runs"] for s in shots if s["kind"] == "video")
    est = None
    if a.image_credits is not None and (vid_runs == 0 or a.video_credits is not None):
        est = img_runs * a.image_credits + vid_runs * (a.video_credits or 0)
    plan = {"campaign": campaign, "business": brief.get("business", ""), "offer_verbatim": offer, "facts": facts,
            "shots": shots, "image_runs": img_runs, "video_runs": vid_runs,
            "credits_per_image_run": a.image_credits, "credits_per_video_run": a.video_credits,
            "credit_estimate": est, "problems": problems, "notes": notes,
            "status": "PLAN ONLY: nothing was generated and no credits were used"}

    os.makedirs(a.out, exist_ok=True)
    json.dump(plan, open(os.path.join(a.out, "plan.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    with open(os.path.join(a.out, "shot_list.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["shot", "kind", "angle", "placement", "target ratio", "target size", "generate at", "crop after",
                    "file name", "folder", "runs"])
        for s in shots:
            w.writerow([s["id"], s["kind"], s["angle"], s["placement"], s["target_ratio"],
                        "%dx%d" % tuple(s["target_size"]) if s["target_size"] else "not checked",
                        s["generate_ratio"], "yes" if s["crop_after"] else "no", s["file_name"], s["folder"], s["runs"]])
    with open(os.path.join(a.out, "prompts.md"), "w", encoding="utf-8") as fh:
        fh.write("# Prompts for %s\n\nOverlay text (added in Figma, never generated): %s\n\n" % (campaign, offer or "MISSING"))
        for s in shots:
            fh.write("## %s\n\n- %s, generate at %s%s\n- Safe zone: %s\n\n```\n%s\n```\n\n"
                     % (s["id"], s["label"], s["generate_ratio"], ", then crop" if s["crop_after"] else "",
                        s["safe_zone"], s["prompt"]))
    if a.make_folders:
        for pk in sorted({s["folder"] for s in shots}):
            os.makedirs(os.path.join(a.make_folders, pk), exist_ok=True)

    if a.json:
        print(json.dumps(plan, indent=2, ensure_ascii=False))
    else:
        print("Plan for %s: %d shots (image runs: %d, video runs: %d). Nothing generated." % (campaign, len(shots), img_runs, vid_runs))
        if est is not None:
            print("Credit estimate: %d x %g + %d x %g = %g Weave credits (from the per-run costs given)."
                  % (img_runs, a.image_credits, vid_runs, a.video_credits or 0, est))
        else:
            print("Credit estimate: unknown. Get each model's per-run cost from weave_find_model and run again.")
        for p in problems:
            print("PROBLEM  " + p)
        for n in notes:
            print("NOTE     " + n)
        print("Wrote plan.json, shot_list.csv and prompts.md to %s" % a.out)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
