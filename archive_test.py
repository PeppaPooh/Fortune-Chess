import server as s,tempfile,threading,json,subprocess
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError
with tempfile.TemporaryDirectory() as tmp:
 s.SAVES=Path(tmp)/'saved_games'
 h=s.ThreadingHTTPServer(('127.0.0.1',0),s.Handler)
 threading.Thread(target=h.serve_forever,daemon=True).start()
 url='http://127.0.0.1:'+str(h.server_port)
 try:
  subprocess.run(['node',str(s.root/'archive.cjs'),url],check=True)
  assert len(list(s.SAVES.glob('*.json')))==2
  for path in ['/games/..%2Fserver.py','/games/%2E%2E%2Fbad.json']:
   try:urlopen(url+path);raise AssertionError()
   except HTTPError as e:assert e.code==404
 finally:h.shutdown();h.server_close()
