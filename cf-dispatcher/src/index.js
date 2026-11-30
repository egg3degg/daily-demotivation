// Dispatches the Daily Dose of Demotivation posting workflows.
// Cron: 09:05/09:35, 14:05/14:35, 20:05/20:35 IST.
// Secret GH_DISPATCH_TOKEN must be a fine-grained GitHub PAT with Actions:write
// on egg3degg/daily-demotivation only. Never a full-repo token.
const REPO = "egg3degg/daily-demotivation";
const WORKFLOWS = [
  { file: "meta-post.yml", inputs: { dry_run: "false" } },
  { file: "post.yml", inputs: { live: "true" } },
];

async function dispatchAll(env, reason) {
  if (!env.GH_DISPATCH_TOKEN) {
    return { ok: false, reason, error: "GH_DISPATCH_TOKEN is not set" };
  }
  const results = [];
  for (const wf of WORKFLOWS) {
    const res = await fetch(
      `https://api.github.com/repos/${REPO}/actions/workflows/${wf.file}/dispatches`,
      {
        method: "POST",
        headers: {
          Authorization: `Bearer ${env.GH_DISPATCH_TOKEN}`,
          Accept: "application/vnd.github+json",
          "X-GitHub-Api-Version": "2022-11-28",
          "User-Agent": "ddd-post-dispatcher",
        },
        body: JSON.stringify({ ref: "main", inputs: wf.inputs }),
      },
    );
    const body = await res.text();
    results.push({ workflow: wf.file, status: res.status, ok: res.status === 204, body: body.slice(0, 200) });
  }
  return { ok: results.every((r) => r.ok), reason, results };
}

export default {
  async scheduled(event, env) {
    const result = await dispatchAll(env, `cron:${event.cron}`);
    if (result.ok) console.log(JSON.stringify(result));
    else console.error(JSON.stringify(result));
  },
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname === "/health" && request.method === "GET") {
      return Response.json({ ok: true, has_token: Boolean(env.GH_DISPATCH_TOKEN) });
    }
    if (url.pathname === "/run" && request.method === "POST") {
      const auth = request.headers.get("authorization") || "";
      if (!env.DISPATCH_KEY || auth !== `Bearer ${env.DISPATCH_KEY}`) {
        return new Response("unauthorized", { status: 401 });
      }
      const result = await dispatchAll(env, "manual");
      return Response.json(result, { status: result.ok ? 200 : 502 });
    }
    return new Response("not found", { status: 404 });
  },
};
