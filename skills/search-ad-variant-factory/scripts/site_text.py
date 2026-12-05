#!/usr/bin/env python3
"""Read the visible text of the owner's own pages, so ad text is written only from what the site says.

Usage:
  python3 site_text.py <page-url> [<page-url> ...] --out site-text.md

Needs Playwright for Python:  pip install playwright && python3 -m playwright install chromium
Only reads. Fills no form, clicks nothing, sends nothing. Pages the owner names only; at most 10 pages.
The output is raw page text. Turn it into a facts file (one fact per line, "- ...") and show it to the owner
before any ad is written: the facts file is what check_ads.py checks against.
Exit code: 0 = text read from every page, 1 = some pages gave no text, 2 = nothing could be read.
"""
import argparse, re, sys

try:
    from playwright.sync_api import sync_playwright, Error as PWError
except ImportError:
    sys.exit("This step needs Playwright for Python. Install it with:\n"
             "  pip install playwright\n  python3 -m playwright install chromium\n"
             "Or skip it: paste the page text or a product list into a file instead.")

MAX_PAGES = 10


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("urls", nargs="+")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    urls = a.urls[:MAX_PAGES]
    got, empty = [], []
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page()
        for u in urls:
            try:
                page.goto(u, wait_until="load", timeout=30000)
                page.wait_for_timeout(800)
                text = page.inner_text("body")
            except PWError as e:
                empty.append("%s (could not load: %s)" % (u, str(e).splitlines()[0][:120]))
                continue
            lines = [re.sub(r"\s+", " ", l).strip() for l in text.splitlines()]
            lines = [l for l in lines if l]
            if sum(len(l.split()) for l in lines) < 20:
                empty.append("%s (fewer than 20 words of visible text: built with images or loaded later?)" % u)
            got.append((u, page.title(), lines))
        b.close()
    with open(a.out, "w", encoding="utf-8") as fh:
        for u, title, lines in got:
            fh.write("# %s\n\nTitle: %s\n\n" % (u, title))
            fh.write("\n".join(lines) + "\n\n")
    words = sum(len(l.split()) for _, _, ls in got for l in ls)
    print("Read %d page(s), %d words, into %s" % (len(got), words, a.out))
    for e in empty:
        print("NOTE  " + e)
    if len(a.urls) > MAX_PAGES:
        print("NOTE  only the first %d pages were read" % MAX_PAGES)
    sys.exit(0 if got and not empty else (1 if got else 2))


if __name__ == "__main__":
    main()
