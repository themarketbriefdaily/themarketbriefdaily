"""Windows-user encrypted credential storage; stdin only, no values in logs."""
import ctypes, json, os, sys
from ctypes import wintypes
from pathlib import Path

class Blob(ctypes.Structure):
    _fields_=[('cbData',wintypes.DWORD),('pbData',ctypes.POINTER(ctypes.c_ubyte))]

def protect(data, decrypt=False):
    if os.name!='nt':raise RuntimeError('Windows credential storage required')
    buf=(ctypes.c_ubyte*len(data)).from_buffer_copy(data);source=Blob(len(data),buf);output=Blob()
    crypt=ctypes.windll.crypt32
    if decrypt:ok=crypt.CryptUnprotectData(ctypes.byref(source),None,None,None,None,1,ctypes.byref(output))
    else:ok=crypt.CryptProtectData(ctypes.byref(source),'Market Brief Daily Investment Hub',None,None,None,1,ctypes.byref(output))
    if not ok:raise RuntimeError('Windows credential protection failed')
    try:return ctypes.string_at(output.pbData,output.cbData)
    finally:ctypes.windll.kernel32.LocalFree(output.pbData)

def path():return Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'MarketBriefDaily/InvestmentHub/credentials.dpapi'
def load():
    p=path()
    return json.loads(protect(p.read_bytes(),decrypt=True)) if p.exists() else {}

if __name__=='__main__':
    try:
        if sys.stdin.isatty():
            import getpass
            line=getpass.getpass('Broker credential input (hidden): ')
        else:line=sys.stdin.readline(8193)
        if len(line)>8192:raise ValueError()
        data=json.loads(line)
        if set(data)!={'TRADING212_API_KEY','TRADING212_API_SECRET'} or not all(isinstance(v,str) and 8<=len(v)<=300 for v in data.values()):raise ValueError()
        p=path();p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(protect(json.dumps(data).encode()))
        check=load();assert check==data
        print('Trading212 credentials stored with Windows-user encryption. Round-trip verified. No secret values logged.',flush=True)
    except Exception:
        print('Credential storage failed; no values logged.',flush=True);sys.exit(1)
