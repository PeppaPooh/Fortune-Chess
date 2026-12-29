const {runGame}=require('./game-test.cjs');
runGame(`
(async()=>{
 const timers=[],requests=[],random=Math.random;
 setTimeout=(fn,ms)=>timers.push({fn,ms});
 fetch=async(path,opts)=>{
  requests.push(JSON.parse(opts.body));
  return {ok:true,json:async()=>({move:'e2e4',source:'book'})};
 };
 Math.random=()=>0;
 configure('w');$('confirm').onclick();
 assert.equal(game.bookUntil,3);
 assert.equal(openingLimit({...game,ply:5}),3);
 assert.equal(openingLimit({...game,ply:6}),0);
 assert.equal(openingLimit({...game,pending:{}}),0);
 const stale=timers.at(-1);
 assert.equal(stale.ms,650);
 resetMatch();
 Math.random=()=>0.99999;
 configure('w');$('confirm').onclick();
 assert.equal(game.bookUntil,7);
 const scheduled=timers.at(-1);
 assert.equal(scheduled.ms,2350);
 Math.random=random;
 render();render();
 assert.equal(timers.at(-1),scheduled);
 await stale.fn();
 assert.equal(requests.length,0);
 const savedStart=decode(structuredClone(record()));
 for(const level of [1200,1500,1800]){
  const classic=structuredClone(savedStart);
  delete classic.fortune;
  classic.gameVersion='1.3.0';
  classic.rating=level;
  openSaved(decode(classic));
  assert.equal(game.fortune,false);
  assert.equal(rating,level);
  assert.equal(game.bookUntil,7);
  $('returnGame').onclick();
 }
 openSaved(savedStart);
 assert.equal(game.bookUntil,7);
 $('returnGame').onclick();
 assert.equal(Object.keys(game.loadouts.w).length,6);
 game.board[52].skill='swift'; game.board[19]=game.board[11];game.board[11]=null;
 game.board[27]=game.board[19];game.board[19]=null;
 game.rng=()=>0;
 let before=position(game);
 await scheduled.fn();
 assert.equal(requests.length,1);
 assert.equal(requests[0].bookUntil,7);
 assert(game.events.some(e=>e.type==='bot'&&e.source==='book'&&e.uci==='e2e4'));
 assert.equal(game.turn,'b');assert(game.board[52]);assert(!game.board[36]);assert.equal(position(game).split(' ')[0],before.split(' ')[0]);
 assert(game.events.some(x=>x.type==='refusal'));
 resetMatch();
 wireModes();
 labelModes();
 assert(!$('modeScreen').hidden&&$('match').hidden);
 $('randomChoice').checked=true;
 $('botChoice').checked=true;
 await $('modeNext').onclick();
 assert(choosingBot&&!$('botGrid').hidden&&$('gameGrid').hidden);
 $('modePrev').onclick();
 assert(!choosingBot&&$('botGrid').hidden);
 await $('modeNext').onclick();
 $('level2000').checked=true;
 await $('modeNext').onclick();
 assert.equal(bot,'b');
 assert.equal(rating,2000);
 assert($('modeScreen').hidden);
 assert(Number.isInteger(game.chess960));
 const preview=game.chess960;
 $('confirm').onclick();
 assert.equal(game.board.slice(0,8).map(p=>p.type).join(''),backRank(preview));
 assert.equal(game.chess960,preview);
 assert.equal(game.bookUntil,0);
 resetMatch();
 $('botChoice').checked=false;
 $('randomChoice').checked=false;
 await $('modeNext').onclick();
 assert.equal(game.chess960,null);
 assert.equal(bot,'');
 $('backModes').onclick();
 assert(!$('modeScreen').hidden);
 $('randomChoice').checked=true;
 await $('modeNext').onclick();
 game.chess960=0;
 $('confirm').onclick();$('confirm').onclick();
 assert.equal(position(game).split(' ')[2],'HFhf');
 game.board[61]=null;beginHistory();render();
 const saved=JSON.parse(JSON.stringify(lanRecord()));
 assert.throws(()=>decode({...saved,chess960:960}));
 loadLanState(saved,{role:'host',loaded:false});
 assert.equal(game.chess960,0);
 assert(candidates(game).some(m=>m.uci==='g1h1'));
 click(62);click(63);
 assert.equal(game.board[62].type,'k');
 assert.equal(game.board[61].type,'r');
 assert.equal(soundCues(frames[0],frames[1]).join(),'castle');
 const log=chronicle(game.events,frames,1).flat().map(row=>row.text).join(' ');
 assert(log.includes('O-O')&&log.includes('h1 → f1'));
 assert.equal(position(game).split(' ')[2],'hf');
 resetMatch();
 $('fortuneChoice').checked=true;
 $('botChoice').checked=true;
 $('playBlack').checked=true;
 $('level2000').checked=false;
 $('levelwarlord').checked=true;
 await $('modeNext').onclick();
 let draws=0;
 game.rng=()=>((draws++)%7)/7;
 await $('modeNext').onclick();
 assert.equal(bot,'w');
 assert.equal(rating,'warlord');
 assert.equal(game.bookUntil,0);
 assert.equal(draws,32);
 assert($('setup').hidden&&game.fortune);
 for(const c of ['w','b']){
  const pawns=game.board.filter(p=>p?.color===c&&p.type==='p');
  assert.equal(new Set(pawns.map(p=>p.skill)).size,7);
 }
 const dealt=structuredClone(record());
 assert.equal(dealt.gameVersion,GAME_VERSION);
 assert.throws(()=>decode({...dealt,fortune:'false'}));
 assert.equal(dealt.rating,'warlord');
 openSaved(decode({...structuredClone(dealt),rating:'lc0'}));
 assert.equal(rating,'warlord');
 assert(game.fortune);
 assert.equal(JSON.stringify(game.board),JSON.stringify(dealt.board));
 $('returnGame').onclick();
 const skill=game.board[48].skill;
 game.move(48,0,'q');
 assert.equal(game.board[0].skill,skill);
 loadLanState({...dealt,bot:''},{role:'guest',loaded:false});
 assert(game.fortune);
 assert.equal(JSON.stringify(game.board),JSON.stringify(dealt.board));
 resetMatch();
 $('botChoice').checked=false;
 $('randomChoice').checked=false;
 await $('modeNext').onclick();
 assert.equal(game.chess960,null);
 assert(game.fortune&&$('setup').hidden);
 assert.equal(frames.length,1);
 for(const language of Object.keys(locales)){
  lang=language;
  labelModes();
  assert.equal(new Set(opponents.map(id=>botName(id))).size,8);
  assert($('fortuneHint').textContent);
 }
 lang='zh';labelModes();
 assert.equal(L('hint'),'吃王获胜 · 无将军限制');
 assert.equal($('standardLabel').textContent,'标准');
 assert.equal($('classicLabel').textContent,'经典模式');
 assert.equal(botName(2000),'勇士');
 resetMatch();
 game.fortune=true;
 game.chess960=518;
 let deals=0;
 game.rng=()=>{deals++;return 0.4};
 $('lanInvites').children=[];
 const host=lan=lanSession('host',{invites:[]});
 lanRequest=async(role,action,payload)=>{
  if(action==='commit'){
   assert(payload.state.fortune);
   assert.equal(payload.state.chess960,518);
   assert.equal(payload.state.frames[0].board.filter(Boolean).length,32);
   return {revision:1};
  }
  return {revision:Math.max(host.revision,0),joined:true,setup:{fortune:true,chess960:518}};
 };
 await lanPoll(host);
 assert(host.outgoing);
 await lanPoll(host);
 assert.equal(deals,32);
 assert.equal(host.revision,1);
 assert.equal(frames.length,1);
 // A guest's form only submits the six Black choices. A reconnect
 // restores its locked choices without sending the host's private set.
 lan=null;resetMatch();
 let payload;
 const guest=lan=lanSession('guest',{token:'test'});
 const setupState={own:null,chess960:518,fortune:false};
 lanRequest=async(role,action,data)=>{
  if(action==='skills'){payload=data;return {ready:true}}
  return {revision:0,joined:true,setup:structuredClone(setupState)};
 };
 await lanPoll(guest);
 assert.equal(setupSide,'b');
 assert.equal(game.chess960,518);
 draft.b.r='swift';
 await $('confirm').onclick();
 assert.equal(payload.skills.r,'swift');
 assert.equal(Object.keys(payload.skills).length,6);
 assert($('confirm').disabled);
 setupState.own=structuredClone(payload.skills);
 const again=lan=lanSession('guest',{});
 draft.b={};
 await lanPoll(again);
 assert.equal(draft.b.r,'swift');
 assert($('confirm').disabled);
 lan=null;resetMatch();configure();$('confirm').onclick();$('confirm').onclick();
 game.ep={};applyLanCommand({type:'timeout'});render();
 assert.equal(game.turn,'b');
 assert.equal(game.ply,1);
 assert.equal(game.ep,null);
 assert(game.events.some(e=>e.type==='timeout'&&e.color==='w'));
 const restored=decode(structuredClone(record()));
 assert.equal(restored.frames.length,2);
 assert.equal(restored.turn,'b');
 // Multiple transitions before a paint must remain individually resumable.
 resetMatch();configure();$('confirm').onclick();$('confirm').onclick();
 game.rng=()=>.99;
 for(const [a,b] of [[52,36],[11,27],[36,27]])assert(game.command(a,b));
 const unpainted=decode(structuredClone(record()));
 assert.equal(unpainted.frames.length,4);assert.equal(unpainted.frames[2].ep.target,19);
 render();render();assert.equal(frames.length,4);
 const previous=game;
 resetMatch();configure();$('confirm').onclick();$('confirm').onclick();
 assert.notEqual(game,previous);assert.equal(frames.length,1);
 assert.equal(game.ply,0);assert.equal(game.positions.size,0);assert(!game.ep);
 assert.equal(game.board.filter(Boolean).length,32);
 // A timed-out Swift response continues the capture. Restore its active Brutal effect.
 game.board[52].skill='brutal';game.board[11].skill='swift';game.rng=()=>.99;
 beginHistory();
 assert(game.command(52,36));assert(game.command(11,27));
 let dice=[.99,0];game.rng=()=>dice.shift()??.99; // Pass fear, trigger Swift.
 assert(game.command(36,27));assert(game.pending);
 assert.equal(decode(structuredClone(record())).frames.length,4);
 assert(applyLanCommand({type:'timeout'}));
 const captured=decode(structuredClone(lanRecord()));
 assert.equal(captured.frames.length,5);assert.equal(captured.ply,3);
 assert.equal(captured.board[27].brutalUntil,3);assert(!captured.pending);
 loadLanState(captured,{role:'guest',loaded:false});
 assert.equal(game.positions.get(repetitionKey(game)),1);
 assert(game.board[27].brutalUntil===game.ply);
 // A late promotion click cannot submit the expired move.
 game.board[48]=game.board[8];game.board[8]=null;game.board[56]=null;
 choosePromotion(48,56);
 const late=$('promoChoices').children[0].onclick;
 showBonk({role:'guest'},{id:7,color:'b'});
 assert(!queued);assert(!$('promotion').open);
 assert(applyLanCommand({type:'timeout'}));late();
 assert(!game.board[56]);assert.equal(game.ply,4);
 // Distinguish a genuinely blocked position from an engine outage. No automatic result.
 for(const opponent of ['','w']){
  resetMatch();configure(opponent);$('confirm').onclick();if(!opponent)$('confirm').onclick();
  game.board.fill(null);
  for(const i of [0,1,8,9,63]){
   const color=i===63?'b':'w',type=i===0||i===63?'k':'p';
   game.board[i]={id:color+type+i,color,type,skill:'brave',moved:true,home:i,brutalUntil:-1};
  }
  game.events.push('PRIVATE EVENT');game.editions={0:'PRIVATE DIALOGUE'};
  beginHistory();render();
  const sent=requests.length;
  assert.equal(candidates(game).length,0);
  await playBot();assert.equal(requests.length,sent);assert(!failure);assert(!game.winner);
  assert.equal(game.ply,0);assert($('retry').hidden);
  for(lang of Object.keys(locales)){
   render();assert(L('noMoves'));assert(!$('moveError').hidden);
   assert.equal($('moveProblem').textContent,L('noMoves'));
   assert(L('reportError'));assert.equal($('reportError').textContent,L('reportError'));
   const url=decodeURIComponent($('reportError').href);
   assert(url.startsWith('mailto:tfan0715@gmail.com?subject='));
   assert(url.includes(GAME_VERSION)&&url.includes(position(game))&&!url.includes('PRIVATE'));
  }
  lang='zh';
 }
 // An immobilized Swift target can still pass.
 game.board[0].type='r';game.board[0].color='b';
 game.board[1].skill='swift';
 game.pending={a:0,b:1,pieceId:game.board[1].id,victimIndex:1,attackerId:game.board[0].id,promotion:'q'};
 assert.equal(candidates(game).length,0);await playBot();assert(!game.pending);assert.equal(game.ply,1);assert($('moveError').hidden);
 // A paused turn can start at most one search and consume its reply once.
 for(const id of ['rules','library','editor','settingsDialog','replay']){
  resetMatch();configure('b');$('confirm').onclick();
  game.rng=()=>.99;
  assert(game.command(52,36));render();
  let calls=0,resolve;
  fetch=()=>{calls++;return new Promise(done=>resolve=done)};
  const pause=()=>id==='replay'?seek(0):$(id).showModal();
  const resume=()=>{
   if(id==='replay')seek(frames.length-1);
   else{$(id).close();$(id).onclose()}
  };
  pause();await timers.at(-1).fn();assert.equal(calls,0);
  resume();const search=timers.at(-1).fn();
  pause();render();assert.equal(calls,1);
  const before=JSON.stringify([game,frames]);
  resolve({ok:true,json:async()=>({move:'e7e5'})});
  await search;
  assert.equal(JSON.stringify([game,frames]),before);
  resume();render();render();
  assert.equal(game.ply,2);assert.equal(game.commands.length,2);
  assert(!busy&&!failure);assert.equal(calls,1);
 }
 resetMatch();configure('w');$('confirm').onclick();
 let rejectOld;
 fetch=()=>new Promise((_,reject)=>rejectOld=reject);
 const oldSearch=playBot();
 resetMatch();configure('w');$('confirm').onclick();
 rejectOld(Error('stale'));await oldSearch;
 assert(!busy&&!failure);assert.equal(game.ply,0);
 // A search already in progress must not change the board after resignation.
 resetMatch();configure('w');$('confirm').onclick();
 let resolveMove;
 fetch=()=>new Promise(resolve=>{resolveMove=resolve});
 const thinking=playBot();
 assert(busy);
 globalThis.confirm=()=>true;
 $('resign').onclick();
 resolveMove({ok:true,json:async()=>({move:'e2e4'})});
 await thinking;
 assert.equal(game.winner,'w');
 assert.equal(game.ply,0);
 assert.equal(game.commands.length,0);
 assert.equal(failure,'');
})()`).then(()=>console.log('AI loadout and fear refusal passed')).catch(e=>{console.error(e);process.exitCode=1});

runGame(`
$('confirm').onclick();$('confirm').onclick();
const original=game.board[57],otherKnight=game.board[62];
function frame(piece,i,lastMove){
 const board=Array(64).fill(null);board[i]=piece;
 return {board,lastMove};
}
const step={from:57,to:42};
const start=frame(original,57),end=frame(original,42,step);
assert.equal(recentMoves([start,end])[0].id,original.id);
for(const change of [{color:'b'},{type:'q'}]){
 const moved=frame({...original,...change},42,step);
 assert.equal(recentMoves([start,moved])[0].id,original.id);
 assert.equal(recentMoves([end,moved]).length,0); // Retained coordinates.
}
assert.equal(recentMoves([frame(otherKnight,57),end]).length,0);
assert.equal(recentMoves([start,frame(original,57,step)]).length,0); // Returned home.
const old=Array(10000).fill(null);
assert.equal(recentMoves([...old,start,end,...Array(8).fill(end)]).length,1);
assert.equal(recentMoves([start,...Array(10).fill(end)]).length,0);
// Two equally central knight moves. Only a reversal by this knight breaks the tie.
game.board=end.board;
const choices=[57,48].map(b=>({a:42,b,promo:''}));
Math.random=()=>0;
frames=[start,frame(otherKnight,57),frame(otherKnight,42,step),end];
assert.equal(emergencyMove(game,choices).b,57);
frames=[start,end];assert.equal(emergencyMove(game,choices).b,48);
function simulate(uci){
 const before=JSON.stringify(game);
 const option=candidates(game).find(m=>m.uci===uci);assert(option,uci);
 const result=simulateSuccess(game,option);
 assert.equal(JSON.stringify(game),before);
 return result;
}
game.start(draft,0);game.board[61]=null;
const castle=simulate('g1h1');
assert(!castle.taken);assert.equal(castle.sim.board[61].type,'r');
assert.equal(castle.sim.board[62].type,'k');
game.start(draft,null);
for(const [a,b] of [[52,36],[8,16],[36,28],[11,27]])game.move(a,b,'q');
const ep=simulate('e5d6');
assert.equal(ep.taken.id,game.board[27].id);assert(!ep.sim.board[27]);
assert.equal(ep.sim.board[19].id,game.board[28].id);
game.board[9]=game.board[48];game.board[48]=null;
const promotion=simulate('b7a8n');
assert.equal(promotion.taken.type,'r');assert.equal(promotion.sim.board[0].type,'n');
assert.equal(promotion.sim.board[0].id,game.board[9].id);
`);

runGame(`
(async()=>{
 const originalRequest=lanRequest;
 // Guard command entry even when no browser has disabled a button.
 const attempt=()=>{
  const old=JSON.stringify([game.board,game.commands,frames]);
  click(52);click(36);
  playLanCommand({type:'move',from:52,to:36,promotion:'q'});
  assert.equal(JSON.stringify([game.board,game.commands,frames]),old);
 };
 attempt();
 configure('w');$('confirm').onclick();attempt();
 resetMatch();configure();$('confirm').onclick();$('confirm').onclick();
 queued={};attempt();queued=null;
 game.winner='b';attempt();game.winner=null;
 $('rules').showModal();attempt();$('rules').close();
 assert(game.command(52,36));seek(0);attempt();seek(1);
 const id=game.board[12].id;
 game.board[48]=game.board[12];game.board[12]=game.board[56]=null;
 const guest=lan=lanSession('guest',{token:'test'});
 Object.assign(guest,{joined:true,connected:true,loaded:true,revision:1});
 choosePromotion(48,56);
 const promote=$('promoChoices').children[0].onclick;
 guest.revision++;promote();promote();
 assert(!queued&&!$('promotion').open&&game.board[48].id===id&&!guest.sending);
 // A stale timer or a failed close while a poll is in flight never creates a second loop.
 lan=null;resetMatch();
 const timers=new Map();let handle=0;
 setTimeout=(fn,ms)=>{timers.set(++handle,fn);return handle};
 clearTimeout=id=>timers.delete(id);
 const session=lan=lanSession('host',{token:'test',invites:[]});
 let calls=0,done;
 lanRequest=async(role,action)=>{
  if(action==='close')throw Error('transport');
  calls++;
  return new Promise(resolve=>done=resolve);
 };
 scheduleLan(session,1);
 const stale=timers.get(session.timer);
 const pending=lanPoll(session);
 await lanPoll(session);await leaveLan();await leaveLan();
 assert.equal(calls,1);
 done({revision:9});await pending;await stale();
 assert.equal(session.revision,-1);assert.equal(calls,1);
 assert.equal(timers.size,1);
 // Interpolate a delayed clock sample without resolving an action in the browser.
 let now=2000;
 globalThis.performance={now:()=>now};
 Object.assign(session,{connected:true,loaded:true,seconds:60,remaining:17,sampled:0});
 const ply=game.ply;
 tickClock(session);
 assert($('clock').textContent.includes('0:15')&&$('clock').className==='urgent');
 now=18000;tickClock(session);
 assert($('clock').textContent.includes('0:00')&&$('clock').textContent.includes(L('lanStale')));
 assert.equal(game.ply,ply);
 // Distinguish transport failures from a rejected move.
 lan=null;
 for(const [status,code] of [[403,'seat'],[413,'size'],[500,'transport'],[200,'transport']]){
  fetch=async()=>({status,json:async()=>{throw Error('html')}});
  await assert.rejects(originalRequest('host','sync'),e=>e.message===code);
 }
})()`).catch(e=>{console.error(e);process.exitCode=1});

runGame(`
 // A guest catching up in live play presents only the newest frame.
 $('confirm').onclick();$('confirm').onclick();
 game.rng=()=>.99;
 const first=structuredClone(lanRecord());
 assert(game.command(52,36)&&game.command(12,28));
 const second=structuredClone(lanRecord());
 assert(game.command(62,45));
 const third=structuredClone(lanRecord());
 let flashes=0,audio=0;
 flash=fx=>{assert.equal(fx,frames.at(-1).fx);flashes++};
 sounds.play=()=>audio++;
 const guest=lan=lanSession('guest',{connected:true,joined:true});
 loadLanState(first,guest);
 assert.equal(audio+flashes,0);
 loadLanState(second,guest);
 assert.equal(audio,1);assert.equal(flashes,1);
 const before=JSON.stringify(lanRecord().frames);
 render();render();$('flip').onclick();
 assert.equal(JSON.stringify(frames),before);
 guest.wasConnected=false;
 loadLanState(third,guest);
 assert.equal(game.ply,3);
 assert.equal(audio,1);assert.equal(flashes,1);
`);
