#!/usr/bin/env python3

'''Local preview server for the recipes site.

Usage: python3 serve.py [--lan] [port]    (default port 8000)

Serves the working tree as static files, plus /__tree: a stand-in for the
GitHub tree API that index.html uses in production, so the recipe list
reflects the files on disk in recipes/ (including uncommitted ones).

By default only this computer can connect. With --lan, other devices on the
same network (e.g. a phone on the same Wi-Fi) can too, for as long as the
server runs. Hidden files (.git etc.) are never served, as in production.
'''

import argparse
import json
import os
import socket
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote

ROOT = os.path.dirname(os.path.abspath(__file__))


class Handler(SimpleHTTPRequestHandler):
    extensions_map = {
        **SimpleHTTPRequestHandler.extensions_map,
        '.md': 'text/markdown; charset=utf-8',
        '.webmanifest': 'application/manifest+json',
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def do_GET(self):
        path = unquote(self.path.split('?')[0].split('#')[0])
        if any(part.startswith('.') for part in path.split('/')):
            return self.send_error(404)
        if path != '/__tree':
            return super().do_GET()
        paths = sorted(
            'recipes/' + p for p in os.listdir(os.path.join(ROOT, 'recipes')) if not p.startswith('.'))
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


def lan_address():
    '''This computer's address on the local network, or None if it has none.'''
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.connect(('10.255.255.255', 1))  # picks the outgoing interface; sends nothing
        return probe.getsockname()[0]
    except OSError:
        return None
    finally:
        probe.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Local preview server for the recipes site.')
    parser.add_argument('port', nargs='?', type=int, default=8000)
    parser.add_argument('--lan', action='store_true',
                        help='also accept connections from other devices on the local network')
    args = parser.parse_args()
    server = ThreadingHTTPServer(('0.0.0.0' if args.lan else '127.0.0.1', args.port), Handler)
    print(f'Serving {ROOT} (Ctrl-C to stop)')
    print(f'  on this computer:  http://localhost:{args.port}/')
    if args.lan:
        address = lan_address()
        if address:
            print(f'  on other devices:  http://{address}:{args.port}/')
        else:
            print('  on other devices:  no local network address found')
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
