"""Verify the dist runs on a plain static HTTP server and check constraints."""
import http.server, threading, urllib.request, mimetypes, os, re

DIST = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "work", "dist")

print("=== mimetypes (Python's guess) ===")
for f in ["renpy.wasm", "renpy.data", "game.zip", "index.html"]:
    print(f"  {f:14s} -> {mimetypes.guess_type(f)[0]}")

print("\n=== index.html path references ===")
html = open(os.path.join(DIST, "index.html"), encoding="utf-8").read()
for pat in [r'src=["\']([^"\']+)', r'href=["\']([^"\']+)',
            r'fetch\(["\']([^"\']+)', r'"([^"]+\.(?:wasm|data|zip|js))"']:
    refs = re.findall(pat, html)
    if refs:
        print(f"  {pat[:20]:22s} -> {refs[:12]}")

print("\n=== service worker registration ===")
for m in re.finditer(r'service_worker|register\(', html, re.I):
    print("  ", html[max(0, m.start()-80):m.start()+120].replace("\n", " "))

print("\n=== live plain http.server test ===")
os.chdir(DIST)
handler = lambda *a, **k: http.server.SimpleHTTPRequestHandler(*a, **k)
srv = http.server.HTTPServer(("127.0.0.1", 0), handler)
port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
for path in ["/index.html", "/renpy.wasm", "/renpy.js", "/game.zip"]:
    try:
        r = urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=5)
        print(f"  GET {path:14s} -> {r.status}  Content-Type={r.headers.get('Content-Type')}")
    except Exception as e:
        print(f"  GET {path:14s} -> ERR {e}")
srv.shutdown()
