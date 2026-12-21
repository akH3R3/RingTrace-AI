"""Loopback-only UI. Invoke the frozen Phase 5C entry in a temporary workspace."""
import argparse
import csv
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import BoundedSemaphore

from src.ringtrace.applications import read_applications, IST

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT/'dashboard'/'static'
LIMIT = 8*1024*1024
SLOTS = BoundedSemaphore(2)
SOURCES = {'cases':ROOT/'testcases/applications.csv'}


def analyze(payload):
    with TemporaryDirectory(prefix='ringtrace-') as tmp:
        source, out, log = [Path(tmp)/f for f in ('input.csv','scores.csv','evidence.jsonl')]
        source.write_bytes(payload)
        apps = read_applications(source)
        if not 1 <= len(apps) <= 5000:
            raise ValueError('Select a CSV containing 1 to 5,000 applications.')
        subprocess.run([sys.executable,'-B',ROOT/'run.py','--input',source,'--output',out,
                        '--evidence',log],check=True,cwd=tmp,timeout=90,capture_output=True)
        records = [json.loads(row) for row in log.read_text(encoding='utf-8').splitlines()]
        lookup = {a.application_id:a for a in apps}
        with source.open(encoding='utf-8-sig',newline='') as f:
            reader=csv.reader(f)
            next(reader)
            names={r[0].strip():r[2].strip() for r in reader if r}
        for r in records:
            i=r['application_id']
            a=lookup[i]
            r.update(name=names[i],time=a.ts.astimezone(IST).isoformat(),amount=a.amount,
                     channel=a.channel,pin=a.pin_code,dob=str(a.dob),**dict(a.entities))
        return dict(rows=records,engine='5C')


@lru_cache(maxsize=2)
def demo(key):
    return json.dumps(analyze(SOURCES[key].read_bytes())).encode()


def performance():
    with (ROOT/'report/phase5/final-comparison.csv').open(encoding='utf-8') as f:
        return [r for r in csv.DictReader(f) if r['seed'].isdigit()]


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def reply(self,status,data,mime='application/json'):
        if not isinstance(data,bytes):
            data=json.dumps(data).encode()
        self.send_response(status)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; style-src 'self' 'unsafe-inline'")
        self.end_headers()
        self.wfile.write(data)

    def allowed(self):
        port=self.server.server_port
        hosts=(f'localhost:{port}',f'127.0.0.1:{port}')
        host=self.headers.get('Host')
        return host in hosts and self.headers.get('Origin','http://'+host)=='http://'+host

    def do_GET(self):
        if not self.allowed():
            return self.reply(403,{'error':'Local requests only.'})
        path=self.path.split('?')[0]
        files={'/':('index.html','text/html'),'/app.js':('app.js','text/javascript'),
               '/style.css':('style.css','text/css')}
        if path in files:
            name,mime=files[path]
            return self.reply(200,(STATIC/name).read_bytes(),mime)
        if path=='/api/performance':
            return self.reply(200,performance())
        if path == '/api/cases':
            try:
                return self.reply(200,demo(path.split('/')[-1]))
            except (OSError,ValueError,subprocess.SubprocessError):
                return self.reply(500,{'error':'Could not run the built-in dataset. Check the project files.'})
        self.reply(404,{'error':'Unknown route.'})

    def do_POST(self):
        if not self.allowed() or self.headers.get('X-RingTrace')!='analyze':
            return self.reply(403,{'error':'Local dashboard requests only.'})
        if self.path!='/api/analyze':
            return self.reply(404,{'error':'Unknown route.'})
        try:
            size=int(self.headers.get('Content-Length','0'))
        except ValueError:
            size=0
        if not 0<size<=LIMIT:
            return self.reply(413,{'error':'Choose a non-empty CSV up to 8 MiB.'})
        if not SLOTS.acquire(False):
            return self.reply(503,{'error':'Two analyses are running. Try again shortly.'})
        try:
            self.connection.settimeout(30)
            data=analyze(self.rfile.read(size))
        except (UnicodeError,csv.Error,OverflowError):
            return self.reply(400,{'error':'Check UTF-8 encoding, field lengths and dates.'})
        except ValueError as exc:
            return self.reply(400,{'error':str(exc)[:160]})
        except (OSError,subprocess.SubprocessError):
            return self.reply(500,{'error':'Analysis failed or timed out. Check your CSV and try again.'})
        finally:
            SLOTS.release()
        self.reply(200,data)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--port',type=int,default=8765)
    args=parser.parse_args()
    with ThreadingHTTPServer(('127.0.0.1',args.port),Handler) as server:
        print(f'RingTrace AI • http://127.0.0.1:{server.server_port}',flush=True)
        server.serve_forever()


if __name__=='__main__':
    main()
