"""Local-only website preview with read-only prices and explicit, paid advisory requests."""
from http.server import ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs
import argparse, json
import serve_market_site as site
import hub_market_data as market
import hub_research as research
import hub_brokers as brokers
import hub_equity as equity
import hub_archive as archive
import hub_portfolio as portfolio_review
import hub_strategy_manager as strategies
import hub_copy_research as copy_research
import hub_options_research as options_research
import hub_felix_scanner as felix_scanner
import hub_equity_screener as equity_screener

class Handler(site.Handler):
    def safe_host(self):
        return self.headers.get('Host','') in {f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}'}
    def send_json(self,value,status=200):
        raw=json.dumps(value,allow_nan=False).encode()
        self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
    def do_GET(self):
        if not self.safe_host():self.send_error(403);return
        url=urlsplit(self.path);params=parse_qs(url.query)
        try:
            if url.path=='/api/hub/felix-scanner/universe':self.send_json(equity_screener.catalog());return
            if url.path=='/api/hub/felix-scanner/screen':self.send_json(equity_screener.status());return
            if url.path=='/api/hub/felix-scanner/news':self.send_json(felix_scanner.news_read(params.get('id',[''])[0]));return
            if url.path=='/api/hub/felix-scanner/snapshot':self.send_json(felix_scanner.read(params.get('id',[''])[0]));return
            if url.path=='/api/hub/felix-scanner/financials':
                identifier=params.get('id',[''])[0];felix_scanner.read(identifier)
                p=felix_scanner.ROOT/'financials'/(identifier+'.json')
                self.send_json(json.loads(p.read_text(encoding='utf-8')) if p.exists() else {'status':'not_requested'});return
            if url.path=='/api/hub/strategies':self.send_json(strategies.registry());return
            if url.path=='/api/hub/strategy-pnl':self.send_json(strategies.pnl());return
            if url.path=='/api/hub/copy-research':self.send_json(copy_research.status());return
            if url.path=='/api/hub/options-paper':self.send_json(options_research.status());return
            if url.path=='/api/market/news':
                value=site.cached('news')
                try:archive.ingest_news(value.get('items',[]))
                except Exception:pass
                self.send_json(value,200 if value['items'] else 503);return
            if url.path=='/api/hub/evidence':self.send_json(archive.browse(params.get('symbol',[None])[0],params.get('sentiment',[None])[0],params.get('after',[None])[0],params.get('before',[None])[0]));return
            if url.path=='/api/hub/market':self.send_json(market.basket(params.get('symbols',['LLOY.L'])[0].split(',')));return
            if url.path=='/api/hub/chart':self.send_json(market.asset(params.get('symbol',['LLOY.L'])[0],params.get('interval',['1d'])[0]));return
            if url.path=='/api/hub/search':self.send_json(equity.search(params.get('q',[''])[0]));return
            if url.path=='/api/hub/analysts':self.send_json(equity.analysts(params.get('symbol',['LLOY.L'])[0]));return
            if url.path=='/api/hub/statements':self.send_json(equity.statements(params.get('symbol',['LLOY.L'])[0],params.get('frequency',['annual'])[0]));return
            if url.path=='/api/hub/statements/download':
                raw,mime,name=equity.download(params.get('symbol',['LLOY.L'])[0],params.get('kind',['all'])[0],params.get('frequency',['annual'])[0])
                self.send_response(200);self.send_header('Content-Type',mime);self.send_header('Content-Disposition','attachment; filename="'+name+'"');self.send_header('Content-Length',str(len(raw)));self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(raw);return
            if url.path=='/api/hub/research/status':self.send_json(research.status());return
            if url.path=='/api/hub/research/latest':self.send_json(research.latest(params.get('symbol',['LLOY.L'])[0]));return
            if url.path=='/api/hub/brokers/status':self.send_json(brokers.status());return
            if url.path.startswith('/api/hub/research/jobs/'):
                self.send_json(research.read_job(url.path.rsplit('/',1)[1]));return
            if url.path.startswith('/api/hub/portfolio-review/jobs/'):
                self.send_json(portfolio_review.read(url.path.rsplit('/',1)[1]));return
        except (ValueError,KeyError):self.send_json({'error':'Invalid request'},400);return
        except FileNotFoundError:self.send_json({'error':'Requested data unavailable'},404);return
        except Exception:self.send_json({'error':'Service temporarily unavailable'},503);return
        super().do_GET()
    def do_POST(self):
        origin=self.headers.get('Origin')
        allowed={f'http://127.0.0.1:{self.server.server_port}',f'http://localhost:{self.server.server_port}'}
        if not self.safe_host() or (origin and origin not in allowed) or self.headers.get('X-Hub-Request') not in {'research','broker-read'} or self.headers.get('Content-Type')!='application/json':
            self.send_json({'error':'Same-origin research request required'},403);return
        path=urlsplit(self.path).path
        if path.startswith('/api/hub/felix-scanner/') and self.headers.get('X-Hub-Request')=='research':
            try:
                length=int(self.headers.get('Content-Length','0'))
                if not 0<length<=32768:raise ValueError('Invalid body')
                body=json.loads(self.rfile.read(length))
                if path.endswith('/screen/start'):value=equity_screener.start(body.get('symbols'))
                elif path.endswith('/screen/cancel'):value=equity_screener.cancel()
                elif path.endswith('/scan'):
                    value=felix_scanner.scan(body.get('symbol'));equity_screener.register(value)
                elif path.endswith('/label'):value=felix_scanner.label(body.get('id'),body.get('label'))
                elif path.endswith('/news'):value=felix_scanner.news_start(body.get('id'))
                elif path.endswith('/financials'):
                    value=felix_scanner.financial_filters(body.get('id'));equity_screener.financial_update(felix_scanner.read(body.get('id')),value)
                elif path.endswith('/risk'):value=felix_scanner.risk_example(felix_scanner.read(body.get('id')),body.get('capital'))
                else:raise ValueError('Unknown scanner operation')
                self.send_json(value)
            except (ValueError,TypeError) as exc:self.send_json({'error':str(exc)},400)
            except Exception:self.send_json({'error':'Scanner unavailable; no order or automatic paid retry'},503)
            return
        if path=='/api/hub/brokers/refresh' and self.headers.get('X-Hub-Request')=='broker-read':
            try:
                result=brokers.snapshot();strategies.record_snapshot(result);self.send_json(result)
            except Exception:self.send_json({'error':'Broker snapshot unavailable'},503)
            return
        if path=='/api/hub/strategies/configure' and self.headers.get('X-Hub-Request')=='research':
            try:
                length=int(self.headers.get('Content-Length','0'))
                if not 0<length<=2048:raise ValueError()
                data=json.loads(self.rfile.read(length));self.send_json(strategies.configure(data.get('id'),data.get('capitalGBP')))
            except (ValueError,TypeError):self.send_json({'error':'Allocation not changed: invalid amount or a paper book already has trades.'},400)
            return
        if path=='/api/hub/options-paper/scan' and self.headers.get('X-Hub-Request')=='research':
            self.send_json(options_research.scan());return
        if path not in ('/api/hub/research','/api/hub/portfolio-review') or self.headers.get('X-Hub-Request')!='research':self.send_error(404);return
        try:
            length=int(self.headers.get('Content-Length','0'))
            if not 0<length<=(30000 if path=='/api/hub/portfolio-review' else 4096):raise ValueError()
            data=json.loads(self.rfile.read(length));result=portfolio_review.start(data) if path=='/api/hub/portfolio-review' else research.start(data.get('symbol'),data.get('horizon'),data.get('requestId',''))
            self.send_json(result,202 if result['status'] in ('queued','running') else 200)
        except (ValueError,TypeError,json.JSONDecodeError):self.send_json({'error':'Invalid research request'},400)
        except RuntimeError as exc:self.send_json({'error':str(exc)},409)
        except Exception:self.send_json({'error':'Research unavailable; no automatic retry was made'},503)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=4399);args=parser.parse_args()
    archive.boot()
    print(f'Investment Hub: http://127.0.0.1:{args.port}/investment-hub.html',flush=True)
    ThreadingHTTPServer(('127.0.0.1',args.port),Handler).serve_forever()
