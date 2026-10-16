"""Local web interface. Run python web_app.py, then visit localhost:8765."""
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import secrets
import base64
import tempfile
from src.explainable_bass.midi_export import export_bass_line_to_midi
from src.explainable_bass.chords import parse_progression
from src.explainable_bass import generator as g
from src.explainable_bass.pitch import midi_to_note_name

class Handler(BaseHTTPRequestHandler):
    def reply(self, status, body, content_type):
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == '/explanation.js':
            self.reply(200, Path(__file__).with_name('explanation.js').read_bytes(), 'text/javascript; charset=utf-8')
            return
        if self.path.startswith('/assets/upright-bass/'):
            name = self.path.removeprefix('/assets/upright-bass/')
            root = Path(__file__).parent / 'assets' / 'upright-bass'
            if name in {'manifest.json', 'LICENSE.txt', 'CC-BY-3.0.txt'} or (name.endswith('.mp3') and name[:-4].isdigit()):
                asset = root / name
                if asset.is_file():
                    kind = 'audio/mpeg' if name.endswith('.mp3') else 'application/json' if name.endswith('.json') else 'text/plain'
                    self.reply(200, asset.read_bytes(), kind)
                    return
            self.reply(404, b'Not found', 'text/plain')
            return
        if self.path != '/':
            self.reply(404, b'Not found', 'text/plain')
            return
        self.reply(200, Path(__file__).with_name('web.html').read_bytes(), 'text/html; charset=utf-8')

    def do_POST(self):
        if self.path != '/api/generate':
            self.reply(404, b'Not found', 'text/plain')
            return
        try:
            size = int(self.headers.get('Content-Length', 0))
            if not 0 < size <= 8192:
                raise ValueError('Request too large or empty')
            data = json.loads(self.rfile.read(size))
            chords = parse_progression(data['progression'])
            if not 1 <= len(chords) <= 64:
                raise ValueError('Please enter 1–64 bars')
            functions = {'v0': g.generate_uniform_random_bass_line, 'v1': g.generate_probability_based_bass_line, 'v20': g.generate_rule_scored_bass_line, 'v21': g.generate_approach_and_resolution_bass_line}
            seed = secrets.randbits(32) if data.get('seed') in (None, '') else int(data['seed'])
            bpm = int(data.get('bpm', 120))
            if not 40 <= bpm <= 240:
                raise ValueError('BPM must be between 40 and 240')
            result = functions[data['version']](chords, seed=seed)
            notes, trace = result if isinstance(result, tuple) else (result, [])
            with tempfile.TemporaryDirectory() as folder:
                path = export_bass_line_to_midi(notes, Path(folder) / 'bass.mid', bpm=bpm)
                midi = base64.b64encode(path.read_bytes()).decode('ascii')
            payload = {'seed': seed, 'bpm': bpm, 'version': data['version'], 'midi': midi, 'notes': [dict(asdict(n), name=midi_to_note_name(n.midi_note)) for n in notes], 'trace': [d.to_dict() for d in trace]}
            self.reply(200, json.dumps(payload).encode(), 'application/json')
        except (ValueError, KeyError, TypeError) as error:
            self.reply(400, json.dumps({'error': str(error)}).encode(), 'application/json')

if __name__ == '__main__':
    print('Walking Bass Studio: http://localhost:8765')
    ThreadingHTTPServer(('127.0.0.1', 8765), Handler).serve_forever()
