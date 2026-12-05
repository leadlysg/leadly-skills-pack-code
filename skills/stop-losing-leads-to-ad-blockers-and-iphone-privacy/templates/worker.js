// Cloudflare Worker template: receive one enquiry from the owner's own page and send it, hashed, to
// Meta (Conversions API) and Google (Data Manager API), with the same event ID the browser pixel used.
//
// Beta: not yet run on a live account. Written from Meta's, Google's and Cloudflare's documentation
// (see reference/data_sources.md). Parts marked NOT CHECKED were not confirmed there.
//
// Secrets (set with `npx wrangler secret put <NAME>`; never put them in this file or in wrangler.toml):
//   META_PIXEL_ID, META_CAPI_TOKEN, (optional) META_TEST_EVENT_CODE
//   GOOGLE_ADS_CUSTOMER_ID, GOOGLE_CONVERSION_ACTION_ID, (optional) GOOGLE_ADS_LOGIN_CUSTOMER_ID,
//   GOOGLE_OAUTH_CLIENT_ID, GOOGLE_OAUTH_CLIENT_SECRET, GOOGLE_OAUTH_REFRESH_TOKEN
// Plain variables (wrangler.toml [vars]): ALLOWED_ORIGIN, SEND ("false" until the owner says yes), META_API_VERSION
//
// While SEND is not exactly "true", the Worker sends nothing: it answers with the payloads it would have sent
// (hashed), so the owner can check them in the browser's network panel.

const SG_FIRST = "3689";
const EMAIL_SHAPE = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

export async function sha256Hex(text) {
  const d = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return [...new Uint8Array(d)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

// Meta: trim, lower case.
export function normEmailMeta(raw) {
  if (!raw || !raw.trim()) return null;
  const e = raw.trim().toLowerCase();
  return EMAIL_SHAPE.test(e) ? e : null;
}

// Google: remove whitespace, lower case; gmail.com / googlemail.com lose dots and any +suffix before the @.
export function normEmailGoogle(raw) {
  if (!raw || !raw.trim()) return null;
  const e = raw.replace(/\s+/g, "").toLowerCase();
  if (!EMAIL_SHAPE.test(e)) return null;
  let [user, domain] = e.split("@");
  if (domain === "gmail.com" || domain === "googlemail.com") {
    user = user.replace(/\./g, "").split("+")[0];
  }
  return user + "@" + domain;
}

// Digits with country code, no "+". Meta hashes this; Google hashes "+" + this (E.164).
export function normPhone(raw) {
  if (!raw || !raw.trim()) return null;
  const s = raw.trim();
  const digits = s.replace(/\D/g, "");
  if (s.startsWith("+")) {
    if (digits.startsWith("65")) {
      const local = digits.slice(2);
      return local.length === 8 && SG_FIRST.includes(local[0]) ? digits : null;
    }
    return digits.length >= 8 && digits.length <= 15 && digits[0] !== "0" ? digits : null;
  }
  if (digits.length === 8 && SG_FIRST.includes(digits[0])) return "65" + digits;
  if (digits.length === 10 && digits.startsWith("65") && SG_FIRST.includes(digits[2])) return digits;
  return null;
}

function consent(v) {
  v = String(v || "").trim().toLowerCase();
  if (["granted", "yes", "true"].includes(v)) return "granted";
  if (["denied", "no", "false"].includes(v)) return "denied";
  return null;
}

export async function buildPayloads(q, ip, userAgent, env, now = new Date()) {
  const eventId = String(q.event_id || "").trim();
  if (!eventId) return { held: "no event ID from the page" };
  const adUser = consent(q.consent_ad_user_data);
  if (adUser !== "granted") return { held: adUser === "denied" ? "consent denied" : "no consent recorded" };
  const t = now; // the time the server received it: a time sent by the page is not trusted
  const emM = normEmailMeta(q.email), emG = normEmailGoogle(q.email), ph = normPhone(q.phone);

  const userData = { client_user_agent: userAgent };
  if (emM) userData.em = [await sha256Hex(emM)];
  if (ph) userData.ph = [await sha256Hex(ph)];
  if (ip) userData.client_ip_address = ip;
  if (q.fbp) userData.fbp = String(q.fbp);
  if (q.fbc) userData.fbc = String(q.fbc);
  const meta = {
    data: [{
      event_name: "Lead",
      event_time: Math.floor(t.getTime() / 1000),
      action_source: "website",
      event_source_url: String(q.page_url || ""),
      event_id: eventId,
      user_data: userData,
    }],
  };
  if (env.META_TEST_EVENT_CODE) meta.test_event_code = env.META_TEST_EVENT_CODE;

  const ids = [];
  if (emG) ids.push({ emailAddress: await sha256Hex(emG) });
  if (ph) ids.push({ phoneNumber: await sha256Hex("+" + ph) });
  const pers = consent(q.consent_ad_personalization);
  const ev = {
    transactionId: eventId,
    eventTimestamp: t.toISOString(),
    eventSource: "WEB",
    consent: {
      adUserData: "CONSENT_GRANTED",
      adPersonalization: pers === "granted" ? "CONSENT_GRANTED" : pers === "denied" ? "CONSENT_DENIED" : "CONSENT_STATUS_UNSPECIFIED",
    },
  };
  if (q.gclid) ev.adIdentifiers = { gclid: String(q.gclid) };
  if (ids.length) ev.userData = { userIdentifiers: ids };
  const login = env.GOOGLE_ADS_LOGIN_CUSTOMER_ID || env.GOOGLE_ADS_CUSTOMER_ID;
  const google = (ids.length || q.gclid) ? {
    destinations: [{
      operatingAccount: { accountType: "GOOGLE_ADS", accountId: env.GOOGLE_ADS_CUSTOMER_ID },
      loginAccount: { accountType: "GOOGLE_ADS", accountId: login },
      productDestinationId: env.GOOGLE_CONVERSION_ACTION_ID,
    }],
    encoding: "HEX",
    events: [ev],
  } : null;
  return { meta, google };
}

let googleToken = null; // { value, expiresAt }

async function googleAccessToken(env) {
  if (googleToken && googleToken.expiresAt > Date.now() + 60000) return googleToken.value;
  const body = new URLSearchParams({
    client_id: env.GOOGLE_OAUTH_CLIENT_ID,
    client_secret: env.GOOGLE_OAUTH_CLIENT_SECRET,
    refresh_token: env.GOOGLE_OAUTH_REFRESH_TOKEN,
    grant_type: "refresh_token",
  });
  const r = await fetch("https://oauth2.googleapis.com/token", { method: "POST", body });
  const j = await r.json();
  googleToken = { value: j.access_token, expiresAt: Date.now() + (j.expires_in || 0) * 1000 };
  return googleToken.value;
}

async function sendAll(p, env) {
  const results = [];
  if (env.META_PIXEL_ID && env.META_CAPI_TOKEN) {
    const v = env.META_API_VERSION || "v27.0";
    const url = `https://graph.facebook.com/${v}/${env.META_PIXEL_ID}/events?access_token=${encodeURIComponent(env.META_CAPI_TOKEN)}`;
    const r = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(p.meta) });
    results.push("meta " + r.status);
  }
  if (p.google && env.GOOGLE_OAUTH_REFRESH_TOKEN && env.GOOGLE_ADS_CUSTOMER_ID && env.GOOGLE_CONVERSION_ACTION_ID) {
    const token = await googleAccessToken(env);
    const r = await fetch("https://datamanager.googleapis.com/v1/events:ingest", {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: "Bearer " + token },
      body: JSON.stringify(p.google),
    });
    results.push("google " + r.status);
  }
  console.log("sent:", results.join(", ")); // status codes only: never log the payload or a key
}

export default {
  async fetch(request, env, ctx) {
    const origin = request.headers.get("Origin") || "";
    const cors = { "Access-Control-Allow-Origin": env.ALLOWED_ORIGIN || "", "Vary": "Origin" };
    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: { ...cors, "Access-Control-Allow-Methods": "POST", "Access-Control-Allow-Headers": "Content-Type" } });
    }
    if (request.method !== "POST") return new Response("POST only", { status: 405 });
    if (!env.ALLOWED_ORIGIN || origin !== env.ALLOWED_ORIGIN) return new Response("Not allowed", { status: 403 });
    let q;
    try { q = await request.json(); } catch { return new Response("Bad JSON", { status: 400, headers: cors }); }
    // The message box and the name are never read: they are not sent anywhere.
    const ip = request.headers.get("CF-Connecting-IP") || ""; // NOT CHECKED: presence on requests reaching a Worker
    const ua = request.headers.get("User-Agent") || "";
    const p = await buildPayloads(q, ip, ua, env);
    if (p.held) return new Response(JSON.stringify({ sent: false, reason: p.held }), { headers: { ...cors, "Content-Type": "application/json" } });
    if (env.SEND !== "true") {
      return new Response(JSON.stringify({ sent: false, reason: "dry run (SEND is not true)", payloads: p }), { headers: { ...cors, "Content-Type": "application/json" } });
    }
    ctx.waitUntil(sendAll(p, env)); // NOT CHECKED on a live Worker: answer the page at once, send in the background
    return new Response(JSON.stringify({ sent: true }), { headers: { ...cors, "Content-Type": "application/json" } });
  },
};
