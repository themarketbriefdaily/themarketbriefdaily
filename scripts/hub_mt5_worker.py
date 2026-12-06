"""Read the existing MT5 session only. No login, order, symbol-selection or setting calls."""
import json, os, subprocess
from datetime import datetime,timezone

def read():
    if os.name!='nt':return {'broker':'MT5','connected':False,'reason':'MT5 desktop bridge requires Windows'}
    process=subprocess.run(['tasklist','/FI','IMAGENAME eq terminal64.exe','/FO','CSV','/NH'],capture_output=True,text=True,timeout=6,creationflags=subprocess.CREATE_NO_WINDOW)
    if 'terminal64.exe' not in process.stdout.lower():return {'broker':'MT5','connected':False,'reason':'MT5 is closed. The hub does not launch it.'}
    try:import MetaTrader5 as mt5
    except ImportError:return {'broker':'MT5','connected':False,'reason':'MetaTrader5 Python bridge unavailable in selected environment'}
    path=os.environ.get('HUB_MT5_TERMINAL_PATH',r'C:\Program Files\MetaTrader 5\terminal64.exe')
    if not mt5.initialize(path,timeout=6000):return {'broker':'MT5','connected':False,'reason':'Could not attach to the existing terminal'}
    try:
        account=mt5.account_info();terminal=mt5.terminal_info();positions=mt5.positions_get()
        if account is None or terminal is None or not terminal.connected or positions is None:return {'broker':'MT5','connected':False,'reason':'Existing MT5 session is not connected'}
        rows=[]
        for p in positions:
            rows.append({'symbol':p.symbol,'side':'long' if p.type==mt5.POSITION_TYPE_BUY else 'short','quantity':p.volume,'quantityUnit':'lots',
                         'averagePrice':p.price_open,'currentPrice':p.price_current,'unrealizedPnl':p.profit,'currency':account.currency,
                         'swap':p.swap,'marketValue':None})
        return {'broker':'MT5','connected':True,'accountLabel':'MT5 · •••'+str(account.login)[-3:],'demo':account.trade_mode!=mt5.ACCOUNT_TRADE_MODE_REAL,
                'currency':account.currency,'balance':account.balance,'equity':account.equity,'unrealizedPnl':account.profit,
                'marginUsed':account.margin,'freeMargin':account.margin_free,'positions':rows,'asOf':datetime.now(timezone.utc).isoformat(),
                'note':'CFD quantities are lots. Equity is account NAV, not position notional. No orders or terminal settings are changed.'}
    finally:mt5.shutdown()

if __name__=='__main__':
    try:result=read()
    except Exception:result={'broker':'MT5','connected':False,'reason':'MT5 read-only snapshot failed'}
    print(json.dumps(result,allow_nan=False))
