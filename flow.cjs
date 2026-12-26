const vm=require('vm'),fs=require('fs'),assert=require('assert/strict');
const src=fs.readFileSync(__dirname+'/fortune-chess.html','utf8').split('<script>')[1].split('</script>')[0];
const els={},el=()=>({hidden:false,children:[],showModal(){this.open=true},close(){this.open=false},remove(){},append(...nodes){this.children.push(...nodes)},add(){},replaceChildren(){},setAttribute(){}});
const ctx=vm.createContext({document:{getElementById:id=>els[id]??=el(),createElement:el},Option:class{},location:{protocol:'http:'},setTimeout(){},clearTimeout(){},structuredClone,crypto:require('crypto').webcrypto,AbortSignal,assert,fetch:async()=>({ok:true,json:async()=>({move:'e2e4'})})});
vm.runInContext(src+ `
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
 assert(game.events.includes('Opening book · e2e4'));
 assert.equal(game.turn,'b');assert(game.board[52]);assert(!game.board[36]);assert.equal(position(game).split(' ')[0],before.split(' ')[0]);
 assert(game.events.some(x=>x.includes('拒绝')));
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
 assert.equal(game.events.at(-1),'BONK:w');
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
})()`,ctx).then(()=>console.log('AI loadout and fear refusal passed')).catch(e=>{console.error(e);process.exitCode=1});
