#!/usr/bin/env python3
"""Minimal static file server for previewing the site (no getcwd dependency)."""
import http.server, socketserver, os, functools

SITE = "/Users/felix/Desktop/Performance Culture/site"
PORT = 4533
os.chdir(SITE)
Handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=SITE)

class ThreadingServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True

with ThreadingServer(("127.0.0.1", PORT), Handler) as httpd:
    print(f"serving {SITE} at http://127.0.0.1:{PORT} (threaded)")
    httpd.serve_forever()
