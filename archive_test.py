import server as s,tempfile,threading,json,subprocess
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError
with tempfile.TemporaryDirectory() as tmp:
 s.SAVES=Path(tmp)/'saved_games'
 s.PROGRESS=Path(tmp)/'fortune-stars.json'
 h=s.ThreadingHTTPServer(('127.0.0.1',0),s.Handler)
 threading.Thread(target=h.serve_forever,daemon=True).start()
 url='http://127.0.0.1:'+str(h.server_port)
 try:
  def star(key):
   r=Request(url+'/progress',json.dumps(key).encode(),{'Content-Type':'application/json','Origin':url})
   with urlopen(r) as resp:return json.load(resp)
  assert star('600:b')==['600:b']
  assert star('600:b')==['600:b']
  assert star('warlord:w')==['600:b','warlord:w']
  assert star('600:w')==['600:b','600:w','warlord:w']
  with urlopen(url+'/progress') as resp:assert json.load(resp)==['600:b','600:w','warlord:w']
  subprocess.run(['node',str(s.root/'archive.cjs'),url],check=True)
  assert len(list(s.SAVES.glob('*.json')))==2
  for path in ['/games/..%2Fserver.py','/games/%2E%2E%2Fbad.json']:
   try:urlopen(url+path);raise AssertionError()
   except HTTPError as e:assert e.code==404
 finally:h.shutdown();h.server_close()
