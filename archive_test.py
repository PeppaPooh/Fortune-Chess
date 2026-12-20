import server as s,tempfile,threading,json,subprocess
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError
with tempfile.TemporaryDirectory() as tmp:
 s.SAVES=Path(tmp)/'saved_games'
 s.PROGRESS=Path(tmp)/s.PROGRESS.name
 wins=Path(tmp)/'fortune-wins.json'
 wins.write_text('["1200:w","1800:b"]')
 old=Path(tmp)/'fortune-stars.json'
 old.write_text('["600:b","1000:w","1500:b","2000:w"]')
 for rating,bot,winner in [(600,'w','b'),(1000,'b','draw'),(1500,'w','w'),(2000,'w','b')]:
  s.save_game(dict(version=4,board=[None]*64,events=[],loadouts={},rating=rating,bot=bot,winner=winner))
 for index in [0,959]:
  s.save_game(dict(version=4,board=[None]*64,events=[],loadouts={},rating=1200,bot='b',winner='w',chess960=index,fortune=True))
 h=s.ThreadingHTTPServer(('127.0.0.1',0),s.Handler)
 threading.Thread(target=h.serve_forever,daemon=True).start()
 url='http://127.0.0.1:'+str(h.server_port)
 try:
  def star(result):
   r=Request(url+'/progress',json.dumps(result).encode(),{'Content-Type':'application/json','Origin':url})
   with urlopen(r) as resp:return json.load(resp)
  earned=['1200:w:chess960:fortune','600:b:standard:classic']
  with urlopen(url+'/progress') as resp:assert json.load(resp)==earned
  assert len(json.loads(old.read_text()))==4 and json.loads(wins.read_text())==['1200:w','1800:b']
  for saved in s.SAVES.glob('*.json'):saved.unlink()
  win=dict(rating=600,bot='b',winner='w',chess960=None,fortune=False)
  assert star('1000:b')==earned
  assert star(dict(rating=600,bot='b',winner='w'))==earned
  for bad in [dict(winner='draw'),dict(winner='b'),dict(winner=None),dict(fortune=1),
              dict(chess960=False),dict(chess960=960),dict(chess960=-1),dict(rating=999)]:
   assert star({**win,**bad})==earned
  for bot,color in [('b','w'),('w','b')]:
   for index,layout in [(None,'standard'),(0,'chess960'),(518,'chess960'),(959,'chess960')]:
    for fortune,skills in [(False,'classic'),(True,'fortune')]:
     earned=sorted(set(earned)|{f'600:{color}:{layout}:{skills}'})
     assert star(dict(win,bot=bot,winner=color,chess960=index,fortune=fortune))==earned
  earned.append('warlord:w:standard:classic')
  assert star(dict(win,rating='warlord'))==earned
  with urlopen(url+'/progress') as resp:assert json.load(resp)==earned
  subprocess.run(['node',str(s.root/'archive.cjs'),url],check=True)
  assert len(list(s.SAVES.glob('*.json')))==2
  for path in ['/games/..%2Fserver.py','/games/%2E%2E%2Fbad.json']:
   try:urlopen(url+path);raise AssertionError()
   except HTTPError as e:assert e.code==404
 finally:h.shutdown();h.server_close()
