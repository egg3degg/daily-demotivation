import os
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
p = 'deploy/worker.js'
s = open(p).read()
a = s.index('export default {')
new = r'''const BASE = "/unwrapped";
export default {
  async fetch(request) {
    if (request.method !== "GET" && request.method !== "HEAD") return new Response("Method not allowed", { status: 405 });
    const url = new URL(request.url);
    let path = decodeURIComponent(url.pathname);
    if (path === BASE) {
      return new Response(null, { status: 301, headers: { "location": BASE + "/" + url.search, "cache-control": "public, max-age=300", ...SECURITY } });
    }
    if (path.startsWith(BASE + "/")) path = path.slice(BASE.length);
    else if (path === "/" || path === "/index.html") {
      // bare workers.dev root: send visitors to the public path on the brand domain
      return new Response(null, { status: 302, headers: { "location": BASE + "/", ...SECURITY } });
    }
    if (path.endsWith("/")) path += "index.html";
    const f = FILES[path];
    if (!f) return new Response("Not found", { status: 404, headers: { "content-type": "text/plain; charset=utf-8", ...SECURITY } });
    const cache = path.startsWith("/fonts/") ? "public, max-age=31536000, immutable" : "public, max-age=300";
    const headers = { "content-type": f.type, "cache-control": cache, ...SECURITY };
    return new Response(request.method === "HEAD" ? null : bytes(f.b64), { headers });
  }
};
'''
s = s[:a] + new
open(p, 'w').write(s)
print('patched')
