import os, base64, json, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
root = 'public'
types = {'.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.woff2': 'font/woff2', '.txt': 'text/plain; charset=utf-8'}
files = {}
for dp, dn, fn in os.walk(root):
    for f in fn:
        p = os.path.join(dp, f); rel = '/' + os.path.relpath(p, root)
        if rel == '/_headers': continue
        files[rel] = {'type': types.get(os.path.splitext(f)[1], 'application/octet-stream'), 'b64': base64.b64encode(open(p, 'rb').read()).decode()}
src = open('deploy/worker.js').read()
s = src.index('const FILES = ') + len('const FILES = '); e = src.index(';\nconst SECURITY')
src = src[:s] + json.dumps(files) + src[e:]
open('deploy/worker.js', 'w').write(src)
print('built', len(files), 'files')
