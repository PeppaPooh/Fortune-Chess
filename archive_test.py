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
  s.DIALOGUE_FILE=Path(tmp)/'dialogue.json'
  def submit_book(data,status=200):
   req=Request(url+'/dialogue',json.dumps(data).encode(),{'Content-Type':'application/json','Origin':url})
   try:
    with urlopen(req) as resp:assert status==resp.status and json.load(resp)['saved']
   except HTTPError as err:
    assert err.code==status,err
  old_book=dict(format='fortune-dialogue',version=1,scenes={'en':{'royal':[
   dict(first='Sire',second='Aye',narration='',weight=1)]}})
  submit_book(old_book)
  assert json.loads(s.DIALOGUE_FILE.read_text())==old_book
  submit_book(s.narrative_defaults())
  row=dict(id='test',narration='{{{actor}}} </script><b>',weight=1)
  pack=dict(format='fortune-narrative',version=2,scenes={'en':{'story.march':[row]}})
  submit_book(pack)
  with urlopen(url) as resp:
   html=resp.read()
   assert b'</script><b>' not in html and br'\u003c/script>\u003cb>' in html
  for bad in [dict(row,narration='{king}'),dict(row,narration='{unknown}'),dict(row,weight=True),dict(row,id='')]:
   submit_book(dict(pack,scenes={'en':{'story.march':[bad]}}),503)
  assert json.loads(s.DIALOGUE_FILE.read_text())==pack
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
  # The first read migrates the old star set without fabricating W/L/D totals.
  def profile(update=None, status=200, origin=url):
   body=None if update is None else json.dumps(update).encode()
   req=Request(url+'/career',body,{'Content-Type':'application/json','Origin':origin})
   try:
    with urlopen(req) as response:
     assert response.status==status
     return json.load(response)
   except HTTPError as e:
    assert e.code==status,e
    return json.load(e) if status==409 else None
  start=profile()
  assert start['stars']==dict.fromkeys(earned,1) and not start['stats']
  key='600:w:standard:classic'
  uid='f'*32
  award=dict(id=uid,key=key,ply=7,time=1,event='capture')
  next_profile=dict(start,revision=1,stars={**start['stars'],key:2},stats={key:[1,0,0]},
                    awards={'FC-A001':award},skills=['brutal'])
  update=dict(match=uid,finished=True,profile=next_profile)
  profile(update,403,origin='http://invalid.example')
  for invalid in [dict(stars={key:4}),dict(stats={key:[True,0,0]}),dict(streak=-1),
                  dict(awards={'FC-A123':award}),dict(awards={'FC-A001':dict(award,event='other')}),
                  dict(wins=['missing']),dict(skills=['unknown'])]:
   profile(dict(update,profile=dict(next_profile,**invalid)),400)
  assert profile()==start
  assert profile(update)==next_profile
  # Duplicate, stale and concurrent tab submissions cannot clobber an accepted result.
  assert profile(update)==next_profile
  assert profile(dict(update,match='e'*32),409)==next_profile
  cleared=dict(next_profile,revision=2,stars={})
  assert profile(dict(match=None,finished=False,profile=cleared))==cleared
  assert profile(update)==cleared
  reset=dict(cleared,revision=3,awards={},wins=[],skills=[])
  assert profile(dict(match=None,finished=False,profile=reset))==reset
  assert profile()==reset and reset['stats'][key]==[1,0,0]
  assert not list(Path(tmp).glob('*.tmp'))
  subprocess.run(['node',str(s.root/'archive.cjs'),url],check=True)
  assert len(list(s.SAVES.glob('*.json')))==1
  assert len(s.list_games(recent=True))==2
  pinned, = s.list_games()
  prior = s.read_game(pinned['name'])
  folder = s.recent_directory()
  pointer = folder / (prior['matchId'] + '.json')
  assert json.loads(pointer.read_text()) == {'manual': pinned['name']}
  for i in range(31):
   current = dict(prior, matchId=f'{i:032x}', bot='b' if i%2 else '', network=i%3==0)
   s.checkpoint(current)
   s.checkpoint(current)
  recent = s.list_games(recent=True)
  assert len(recent)==30 and {g['recent'] for g in recent}=={f'{i:032x}' for i in range(1,31)}
  assert not pointer.exists() and s.read_game(pinned['name'])==prior
  final = dict(prior, winner='w')
  s.checkpoint(final)
  s.checkpoint(prior)
  assert s.read_recent(prior['matchId']) == (final,pinned['name'])
  assert len(s.list_games())==1 and len(s.list_games(recent=True))==30
  assert json.loads(pointer.read_text()) == {'manual': pinned['name']}
  for invalid in ('../other', '', 'x'*32):
   try:s.checkpoint(dict(prior, matchId=invalid));raise AssertionError()
   except ValueError:pass
  for path in ['/games/recent/..%2Fserver.py','/games/..%2Fserver.py','/games/%2E%2E%2Fbad.json']:
   try:urlopen(url+path);raise AssertionError()
   except HTTPError as e:assert e.code==404
 finally:h.shutdown();h.server_close()
