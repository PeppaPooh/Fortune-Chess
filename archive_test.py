import server as s,tempfile,threading,json,subprocess
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError
with tempfile.TemporaryDirectory() as tmp:
 s.SAVES=Path(tmp)/'saved_games'
 s.PROGRESS=Path(tmp)/'fortune-wins.json'
 old=Path(tmp)/'fortune-stars.json'
 old.write_text('["600:b","1000:w","1500:b","2000:w"]')
 for rating,bot,winner in [(600,'w','b'),(1000,'b','draw'),(1500,'w','w'),(2000,'w','b')]:
  s.save_game(dict(version=4,board=[None]*64,events=[],loadouts={},rating=rating,bot=bot,winner=winner))
 h=s.ThreadingHTTPServer(('127.0.0.1',0),s.Handler)
 threading.Thread(target=h.serve_forever,daemon=True).start()
 url='http://127.0.0.1:'+str(h.server_port)
 try:
  def star(result):
   r=Request(url+'/progress',json.dumps(result).encode(),{'Content-Type':'application/json','Origin':url})
   with urlopen(r) as resp:return json.load(resp)
  with urlopen(url+'/progress') as resp:assert json.load(resp)==['600:b']
  assert len(json.loads(old.read_text()))==4
  for saved in s.SAVES.glob('*.json'):saved.unlink()
  assert star('1000:b')==['600:b']
  assert star(dict(rating=600,bot='b',winner='draw'))==['600:b']
  assert star(dict(rating=600,bot='b',winner='b'))==['600:b']
  assert star(dict(rating='warlord',bot='b',winner='w'))==['600:b','warlord:w']
  for _ in range(2):
   assert star(dict(rating=600,bot='b',winner='w'))==['600:b','600:w','warlord:w']
  with urlopen(url+'/progress') as resp:assert json.load(resp)==['600:b','600:w','warlord:w']
  subprocess.run(['node',str(s.root/'archive.cjs'),url],check=True)
  assert len(list(s.SAVES.glob('*.json')))==2
  for path in ['/games/..%2Fserver.py','/games/%2E%2E%2Fbad.json']:
   try:urlopen(url+path);raise AssertionError()
   except HTTPError as e:assert e.code==404
 finally:h.shutdown();h.server_close()
