"""Local web server. Python 3.10+ only; no pip, API keys, or network dependencies."""
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse,unquote
import argparse,json,copy
from solver import solve,simulate
ROOT=Path(__file__).resolve().parent
CASES=ROOT/'benchmarks_v2'/'cases'
class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kw):super().__init__(*args,directory=str(ROOT/'web'),**kw)
    def send_json(self,obj,status=200):
        data=json.dumps(obj,ensure_ascii=False,allow_nan=False).encode(); self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
    def do_GET(self):
        path=urlparse(self.path).path
        if path=='/api/cases':return self.send_json([p.stem for p in sorted(CASES.glob('*.json'))])
        if path.startswith('/api/case/'):
            name=unquote(path.rsplit('/',1)[1]); p=CASES/(name+'.json')
            if p.parent!=CASES or not p.is_file():return self.send_json({'error':'Unknown case'},404)
            return self.send_json(json.loads(p.read_text()))
        return super().do_GET()
    def do_POST(self):
        try:
            if int(self.headers.get('Content-Length','0'))>15_000_000:raise ValueError('Request too large')
            payload=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            path=urlparse(self.path).path
            if path=='/api/solve':
                result=solve(payload['case'],int(payload.get('seed',42)),max(4,min(128,int(payload.get('population',32)))),max(1,min(500,int(payload.get('generations',80)))))
            elif path=='/api/replay':
                # Replay the same committed plan with a newly revealed event. No future information enters A*.
                case=payload['case']; solution,metrics,trace=simulate(case,payload['plan']); bsol,bmet,_=simulate(case,payload['baseline_plan']); result={'solution':solution,'metrics':metrics,'trace':trace,'baseline':bmet,'baseline_solution':bsol}
            else:return self.send_json({'error':'Unknown endpoint'},404)
            return self.send_json(result)
        except (ValueError,KeyError,TypeError,AssertionError,OverflowError) as e:return self.send_json({'error':str(e) or type(e).__name__},400)

def main():
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8000);a=p.parse_args(); print(f'Krokant: http://127.0.0.1:{a.port}',flush=True); ThreadingHTTPServer(('127.0.0.1',a.port),Handler).serve_forever()
if __name__=='__main__':main()
