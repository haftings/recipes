#!/usr/bin/env python3

'''Local preview server for the recipes site.

Usage: python3 serve.py [port]    (default port 8000)

Serves the working tree as static files, plus /__tree: a stand-in for the
GitHub tree API that index.html uses in production, so the recipe list
reflects the files on disk (including uncommitted ones).
'''

import json
import os
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.abspath(__file__))


class Handler(SimpleHTTPRequestHandler):
    extensions_map = {
        **SimpleHTTPRequestHandler.extensions_map,
        '.md': 'text/markdown; charset=utf-8',
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def do_GET(self):
        if self.path.split('?')[0] != '/__tree':
            return super().do_GET()
        paths = sorted(p for p in os.listdir(ROOT) if not p.startswith('.'))
        body = json.dumps({'tree': [{'path': p} for p in paths]}).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def end_headers(self):
        # never cache, so a refresh always shows the latest edit
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()


if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    print(f'Serving {ROOT} at http://localhost:{port}/ (Ctrl-C to stop)')
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
