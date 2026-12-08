from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import mimetypes
import webbrowser
import threading

ROOT = Path(__file__).parent
APP = ROOT / 'app'
DATA = ROOT / 'dados'
CONFIG = ROOT / 'config.json'

def read_json(path, default):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (FileNotFoundError, json.JSONDecodeError):
        return default

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/api/estado':
            payload = {
                'config': read_json(CONFIG, {}),
                'funcionarios': read_json(ROOT / 'funcionarios' / 'catalogo.json', []),
                'canais': read_json(DATA / 'canais.json', []),
                'energia': read_json(DATA / 'energia.json', {'uso_semana_percentual': 0, 'limite_diario_percentual': 14, 'reserva_percentual': 2}),
                'mensagens': read_json(DATA / 'mensagens.json', []),
            }
            self.send_json(payload)
            return
        path = APP / (self.path.lstrip('/') or 'index.html')
        if path.exists() and path.is_file():
            body = path.read_bytes()
            self.send_response(200)
            self.send_header('Content-Type', mimetypes.guess_type(path.name)[0] or 'application/octet-stream')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_error(404)

    def send_json(self, payload):
        body = json.dumps(payload, ensure_ascii=False).encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_):
        pass

def main():
    port = read_json(CONFIG, {}).get('porta', 4790)
    server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    threading.Timer(0.5, lambda: webbrowser.open(f'http://127.0.0.1:{port}')).start()
    print(f'Cidade Entretenimento em http://127.0.0.1:{port}')
    server.serve_forever()

if __name__ == '__main__':
    main()
