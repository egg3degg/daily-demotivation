// ddd-signup: free email signup for the Permission Slip to Quit PDF.
// Storage: one Cloudflare KV namespace (SIGNUPS). No third-party service, no cost.
//   e:<sha256(email)>  -> {email, ts, token, source}
//   t:<token>          -> sha256(email)   (for one-click unsubscribe)
// Routes: POST /subscribe, GET /unsubscribe?t=..., GET /admin/export (Bearer ADMIN_TOKEN), GET /health
const EMAIL_RE = /^[^\s@<>()",;:\\]{1,64}@[A-Za-z0-9.-]{1,190}\.[A-Za-z]{2,24}$/;
const DAILY_CAP = 300;
const IP_HOURLY_CAP = 8;

const sha = async (s) =>
  [...new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s)))]
    .map((b) => b.toString(16).padStart(2, "0")).join("");

function cors(env, req) {
  const origin = req.headers.get("Origin") || "";
  const ok = origin === env.SITE;
  return {
    "Access-Control-Allow-Origin": ok ? origin : env.SITE,
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
    "Vary": "Origin",
  };
}
const json = (o, status, h) =>
  new Response(JSON.stringify(o), { status, headers: { "Content-Type": "application/json", ...h } });

async function readBody(req) {
  const ct = req.headers.get("Content-Type") || "";
  if (ct.includes("application/json")) return await req.json();
  const fd = await req.formData();
  return Object.fromEntries(fd.entries());
}

async function subscribe(req, env) {
  const h = cors(env, req);
  const wantsJson = (req.headers.get("Accept") || "").includes("application/json");
  const done = (ok, msg, status = 200) =>
    wantsJson
      ? json({ ok, message: msg, download: env.PDF_URL }, status, h)
      : Response.redirect(`${env.SITE}/free/thanks/${ok ? "" : "?error=1"}`, 303);

  let body;
  try { body = await readBody(req); } catch { return done(false, "Could not read that.", 400); }
  if (body.company) return done(true, "Thanks."); // honeypot: pretend success, store nothing
  const email = String(body.email || "").trim().toLowerCase();
  if (!EMAIL_RE.test(email) || email.length > 254) return done(false, "That doesn't look like an email address.", 400);

  const ip = req.headers.get("CF-Connecting-IP") || "unknown";
  const hour = new Date().toISOString().slice(0, 13);
  const ipKey = `r:${await sha(ip + hour)}`;
  const n = parseInt((await env.SIGNUPS.get(ipKey)) || "0", 10);
  if (n >= IP_HOURLY_CAP) return done(false, "Too many attempts. Try again later.", 429);
  await env.SIGNUPS.put(ipKey, String(n + 1), { expirationTtl: 3700 });

  const key = `e:${await sha(email)}`;
  if (!(await env.SIGNUPS.get(key))) {
    const dayKey = `d:${new Date().toISOString().slice(0, 10)}`;
    const day = parseInt((await env.SIGNUPS.get(dayKey)) || "0", 10);
    if (day >= DAILY_CAP) return done(false, "Signups are paused for today. The PDF is still free to download.", 503);
    const token = crypto.randomUUID().replace(/-/g, "");
    await env.SIGNUPS.put(key, JSON.stringify({ email, ts: new Date().toISOString(), token, source: String(body.source || "free").slice(0, 40) }));
    await env.SIGNUPS.put(`t:${token}`, key.slice(2));
    await env.SIGNUPS.put(dayKey, String(day + 1), { expirationTtl: 172800 });
  }
  return done(true, "You're on the list.");
}

async function unsubscribe(url, env) {
  const t = (url.searchParams.get("t") || "").replace(/[^a-f0-9]/g, "");
  let msg = "That link has already been used, or it never worked. Either way, you're not on the list.";
  if (t) {
    const h = await env.SIGNUPS.get(`t:${t}`);
    if (h) {
      await env.SIGNUPS.delete(`e:${h}`);
      await env.SIGNUPS.delete(`t:${t}`);
      msg = "Done. Your email has been deleted. No hard feelings. Mild ones, perhaps.";
    }
  }
  return new Response(
    `<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Unsubscribed</title><body style="font-family:Georgia,serif;background:#161815;color:#eee;display:grid;place-items:center;min-height:100vh;margin:0;text-align:center;padding:24px"><div><h1>Daily Dose of Demotivation</h1><p>${msg}</p><p><a style="color:#d9e84a" href="${env.SITE}/">Back to the site</a></p></div>`,
    { headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store" } });
}

async function exportAll(req, env) {
  const auth = req.headers.get("Authorization") || "";
  if (!env.ADMIN_TOKEN || auth !== `Bearer ${env.ADMIN_TOKEN}`) return new Response("Not found", { status: 404 });
  const out = [];
  let cursor;
  do {
    const l = await env.SIGNUPS.list({ prefix: "e:", cursor });
    for (const k of l.keys) { const v = await env.SIGNUPS.get(k.name); if (v) out.push(JSON.parse(v)); }
    cursor = l.list_complete ? undefined : l.cursor;
  } while (cursor);
  return json({ count: out.length, subscribers: out }, 200, { "Cache-Control": "no-store" });
}

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: cors(env, req) });
    if (url.pathname === "/subscribe" && req.method === "POST") return subscribe(req, env);
    if (url.pathname === "/unsubscribe") return unsubscribe(url, env);
    if (url.pathname === "/admin/export") return exportAll(req, env);
    if (url.pathname === "/health") return new Response("ok");
    return new Response("Not found", { status: 404 });
  },
};
