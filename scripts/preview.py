"""Local read-only preview. Keep the web root independent of the shell's cwd."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import os
import sys
import webbrowser

SITE = Path(__file__).resolve().parents[1]
PRIVATE = {'scripts', 'audits', 'reports', 'checkpoints', 'test', '_layouts', '_data'}
PUBLIC = {'.html','.css','.js','.json','.jsonl','.xml','.svg','.png','.webp','.jpg',
          '.jpeg','.gif','.txt','.ico','.pdf','.webm','.mp4','.docx','.avif','.wav','.mp3'}


class Reader(SimpleHTTPRequestHandler):
    extensions_map = dict(SimpleHTTPRequestHandler.extensions_map, **{
        '.webp':'image/webp','.js':'text/javascript','.jsonl':'application/x-ndjson',
        '.svg':'image/svg+xml'})

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(SITE), **kwargs)

    def log_message(self, *args):
        pass

    def list_directory(self, path):
        self.send_error(404)

    def send_head(self):
        # Do not expose source-control files or directory listings on localhost.
        if self.headers.get('Host') != '127.0.0.1:' + str(self.server.server_port):
            self.send_error(403)
            return
        path = Path(self.translate_path(self.path)).resolve()
        try:
            parts = path.relative_to(SITE).parts
        except ValueError:
            self.send_error(404)
            return
        if (any(part.startswith('.') or ':' in part for part in parts)
                or (parts and parts[0] in PRIVATE)
                or (not path.is_dir() and path.suffix.lower() not in PUBLIC)):
            self.send_error(404)
            return
        return super().send_head()


if __name__ == '__main__':
    with ThreadingHTTPServer(('127.0.0.1', 0), Reader) as http:
        address = 'http://127.0.0.1:%d/' % http.server_port
        print('Arthratan Mythology', address, flush=True)
        print('Leave this window open while reading. Press Ctrl+C to stop the preview.',flush=True)
        if '--no-open' not in sys.argv:
            if os.name == 'nt':
                os.startfile(address)
            else:
                webbrowser.open(address)
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass
