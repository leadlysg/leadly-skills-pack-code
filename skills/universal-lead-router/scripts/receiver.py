#!/usr/bin/env python3
"""A small webhook receiver template: takes leads from a web form, Meta lead ads and WhatsApp, and writes each raw
payload as one line to a local inbox file. It does nothing else: no scoring, no CRM, no reply to anyone.

Usage: python3 receiver.py --inbox inbox.jsonl [--port 8080] [--host 127.0.0.1]

Standard library only. Reads these environment variables by name and never prints them:
  LEAD_VERIFY_TOKEN   the Verify Token you typed in the Meta App Dashboard (for Meta's GET check)
  META_APP_SECRET     your Meta app's App Secret (to check the X-Hub-Signature-256 header on POSTs)
  FORM_SHARED_SECRET  a secret your own web form sends in the X-Form-Secret header

Paths:  /meta  (Meta lead ads, field "leadgen")   /whatsapp  (WhatsApp Cloud API messages)   /form  (your form)

By default it listens on 127.0.0.1 only, so nothing outside this computer can reach it. Meta needs a public HTTPS
address with a valid certificate (self-signed is refused). Putting this on such an address is going live: the
skill waits for the owner's yes, and the owner (or their developer) chooses the host.
"""
import argparse, hashlib, hmac, json, os, sys
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

CHANNELS = {"/meta": "meta", "/whatsapp": "whatsapp", "/form": "form"}
MAX_BODY = 1_000_000  # bytes; a lead is a few kilobytes


def check_signature(body, header, secret):
    """Meta signs each POST: header 'sha256=<hex>'. We compute HMAC-SHA256 of the raw body with the App Secret and
    compare in constant time. (Meta's page calls it a SHA256 signature made with the App Secret; the exact HMAC
    construction is **not checked** against a live payload.)"""
    if not secret or not header or not header.startswith("sha256="):
        return False
    expected = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, header[len("sha256="):].strip().lower())


def handle(method, path, query, headers, body, env, inbox):
    """Pure request logic, so it can be tested without opening a port. Returns (status, response_text)."""
    channel = CHANNELS.get(path.rstrip("/") or "/")
    if channel is None:
        return 404, "not found"
    if method == "GET":
        # Meta's setup check: hub.mode=subscribe, hub.verify_token must match, reply with hub.challenge.
        if channel == "form":
            return 405, "use POST"
        token = env.get("LEAD_VERIFY_TOKEN", "")
        if query.get("hub.mode") == "subscribe" and token and hmac.compare_digest(query.get("hub.verify_token", ""), token):
            return 200, query.get("hub.challenge", "")
        return 403, "verify token does not match"
    if method != "POST":
        return 405, "method not allowed"
    if len(body) > MAX_BODY:
        return 413, "too large"
    if channel in ("meta", "whatsapp"):
        if not check_signature(body, headers.get("x-hub-signature-256", ""), env.get("META_APP_SECRET", "")):
            return 403, "signature does not match"
    else:
        secret = env.get("FORM_SHARED_SECRET", "")
        if not secret or not hmac.compare_digest(headers.get("x-form-secret", ""), secret):
            return 403, "form secret missing or wrong"
    try:
        payload = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return 400, "body is not JSON"
    line = {"received_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "channel": channel, "payload": payload}
    with open(inbox, "a", encoding="utf-8") as f:
        f.write(json.dumps(line, ensure_ascii=False) + "\n")
    return 200, "ok"  # Meta asks for 200 OK on every event notification


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--inbox", required=True)
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--host", default="127.0.0.1")
    a = ap.parse_args()
    missing = [k for k in ("LEAD_VERIFY_TOKEN", "META_APP_SECRET", "FORM_SHARED_SECRET") if not os.environ.get(k)]
    if missing:
        print("Not set (by name only): " + ", ".join(missing) + ". Requests on those paths will be refused.", file=sys.stderr)

    class H(BaseHTTPRequestHandler):
        def _go(self, method):
            u = urlparse(self.path)
            q = {k: v[0] for k, v in parse_qs(u.query).items()}
            n = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(min(n, MAX_BODY + 1)) if n else b""
            hdrs = {k.lower(): v for k, v in self.headers.items()}
            status, text = handle(method, u.path, q, hdrs, body, os.environ, a.inbox)
            self.send_response(status)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(text.encode())

        def do_GET(self):
            self._go("GET")

        def do_POST(self):
            self._go("POST")

        def log_message(self, fmt, *args):  # log the path and status only, never the body
            sys.stderr.write("%s %s\n" % (self.command, self.path.split("?")[0]))

    print("Listening on http://%s:%d (local only unless you chose otherwise). Inbox: %s" % (a.host, a.port, a.inbox))
    HTTPServer((a.host, a.port), H).serve_forever()


if __name__ == "__main__":
    main()
