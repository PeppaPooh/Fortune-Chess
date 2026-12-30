// Exercise the actual scripts served to each seat against one HTTP room.
// Step the polling loop explicitly so no real-time sleeps are required.
const vm = require('node:vm');
const assert = require('node:assert/strict');
const {gameScript, context, element} = require('./game-test.cjs');
const room = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));

async function client(origin, guest) {
  const html = await (await fetch(origin)).text();
  const script = gameScript(html);
  const elements = {};
  // Mirror the initially hidden elements from each served page.
  for (const id of ['bonk', 'lanActions', 'acceptDraw', 'statistics']) {
    elements[id] = element();
    elements[id].hidden = html.match(new RegExp('<[^>]+id="'+id+'"[^>]*>'))[0].includes('hidden');
  }
  const ctx = context({
    document: {
      documentElement:{toggleAttribute(){}},
      getElementById:id=>elements[id]??=element(), createElement:element
    },
    sessionStorage:{
      data:new Map(),
      setItem(k,v){this.data.set(k,v)},getItem(k){return this.data.get(k)},removeItem(k){this.data.delete(k)}
    },
    location:new URL(origin),
    fetch:(url,options)=>fetch(origin+url,{
      ...options, headers:{...options.headers,Origin:origin}
    })
  });
  const run = code=>vm.runInContext(code,ctx);
  const start = script.lastIndexOf('if(document.documentElement){loadBook();');
  assert(start>0);
  run(script.slice(0,start));
  assert.equal(run('LAN_GUEST'),guest);
  run("lang='en';setupLabels();render()");
  return run;
}

(async()=>{
  const white = await client(room.local,false);
  const black = await client(room.remote,true);
  // Retry a lost start response from the key persisted before the request.
  white(`const requestStart=lanRequest;
    lanRequest=async(...args)=>{await requestStart(...args);throw Error('transport')}`);
  await white("hostLan({key:'a'.repeat(64),seconds:60})");
  assert(white("lan.start&&!lan.connected&&!!lanLoad('fortuneLanStart')"));
  white('lan=null;lanRequest=requestStart');
  await white("hostLan(lanLoad('fortuneLanStart'))");
  assert.equal(white("lanLoad('fortuneLanHost').token"),room.host);
  assert(!white("lanLoad('fortuneLanStart')"));
  black("lan=lanSession('guest',"+JSON.stringify({token:'b'.repeat(64),invite:room.invite,joining:true})+")");
  async function poll(player){
    await player('lanPoll(lan)');
    assert(player('lan.connected'),player('lan.error')||'poll failed');
  }
  // Accept the first join and discard its response. Retrying must retain the seat.
  black(`const send=lanRequest;
    lanRequest=async(...args)=>{await send(...args);throw Error('transport')};
    lanStore('fortuneLanGuest',{invite:lan.invite,token:lan.token})`);
  await black('lanPoll(lan)');
  assert(black('lan.joining&&!lan.connected'));
  black('lanRequest=send');
  await poll(black);
  await poll(white);
  assert.equal(black('setupSide'),'b');
  assert.equal(white('setupSide'),'w');
  async function returnGuest(){
    await black('leaveLan()');
    assert(black("!lan&&lanLoad('fortuneLanGuest').token&&!$('lanReturn').hidden"));
    black("lan=lanSession('guest',{...lanLoad('fortuneLanGuest'),joining:true})");
    await poll(black);
  }
  await returnGuest();
  assert(black("!lan.setup.own"));
  await black("draft.b.q='terrifying';$('confirm').onclick()");
  await returnGuest();
  assert(black("lan.setup.own.q==='terrifying'&&$('confirm').disabled"));
  await poll(white);
  assert.equal(white('draft.b.q'),undefined);
  await white("draft.w.q='swift';$('confirm').onclick()");
  await poll(white);
  await poll(white);
  await poll(black);
  for(const seat of [white,black]){
    assert(seat("game.board[3].skill==='terrifying'&&game.board[59].skill==='swift'"));
    assert(seat("!$('clock').hidden && $('clock').textContent.includes('1:00')"));
  }
  assert.equal(white('game.matchId'),black('game.matchId'));
  assert.equal(white('game.tracker.me'),'w');
  assert.equal(black('game.tracker.me'),'b');
  if(room.resign){
    // Black can resign on White's turn.
    assert(black("!$('resign').hidden && !$('resign').disabled"));
    await black("$('resign').onclick()");
    for(const seat of [white,black]){
      await poll(seat);
      assert.equal(seat('game.winner'),'w');
      assert.equal(seat('endReason(game)'),'Black resigned');
      assert.equal(seat('decode(structuredClone(record())).resigned'),'b');
      assert(seat("$('resign').hidden && $('clock').hidden && !stars.size"));
    }
    await white('flushGameSaves()');
    const saved=await white("gamesApi('/recent/'+game.matchId)");
    assert(saved.network&&saved.winner==='w'&&saved.resigned==='b');
    assert.equal(saved.awardNotes[white('medalId(2)')],saved.frames.length-1);
    assert(black('!Object.hasOwn(game.awardNotes,medalId(2))'));
    assert(white("profile.wins.includes('lan:w:standard:classic')&&!Object.keys(profile.stats).length"));
    assert(black("!profile.wins.length&&!Object.keys(profile.stats).length"));
    assert(white("$('resultTitle').textContent===L('victory')"));
    assert(black("$('resultTitle').textContent===L('loss')"));
    return;
  }
  async function move(player,from,to){
    assert(player('lanCanAct()'));
    await player("playLanCommand({type:'move',promotion:'q',from:"+from+",to:"+to+"})");
    await poll(white);
    await poll(white);
    await poll(black);
  }
  assert(white("$('bonk').hidden") && black("$('bonk').hidden"));
  // Lose the action reply, then fail before and after accepting its commit.
  white(`const send=lanRequest;
    lanRequest=async(...args)=>{await send(...args);throw Error('transport')}`);
  await white("playLanCommand({type:'move',promotion:'q',from:52,to:36})");
  white('lanRequest=send');
  await poll(white);
  const resolved=white('JSON.stringify([game.commands,game.events,frames])');
  assert(white('lan.append&&lan.outgoing.frames.length===1'));
  white("lanRequest=async()=>{throw Error('transport')}");
  await white('lanPoll(lan)');
  assert(white('!lan.connected&&lan.outgoing'));
  white("lanRequest=async(...a)=>{await send(...a);throw Error('transport')}");
  await white('lanPoll(lan)');
  assert(white('!lan.connected&&lan.outgoing'));
  white('lanRequest=send');
  await poll(white);
  assert.equal(white('JSON.stringify([game.commands,game.events,frames])'),resolved);
  // Inject a bad delta, then a failed restore and a failed render on full resync.
  black(`const previous=game,restore=Engine.prototype.restorePositions,paint=render;
    lanRequest=async(...a)=>{const r=await send(...a);r.delta.board=[];return r}`);
  await black('lanPoll(lan)');
  assert(black("lan.revision===-1&&game===previous&&lan.error==='snapshot'"));
  black("lanRequest=send;Engine.prototype.restorePositions=()=>{throw Error('test')}");
  await black('lanPoll(lan)');
  assert(black('lan.revision===-1&&game===previous'));
  black("Engine.prototype.restorePositions=restore;render=restoring=>{if(restoring)throw Error('test');paint()}");
  await black('lanPoll(lan)');
  assert(black("lan.retryable&&lan.stopped&&game===previous&&lan.revision===-1"));
  black("render=paint;lan.stopped=lan.retryable=false");
  await poll(black);
  assert(black('game.ply===1&&lan.revision===2&&lanCanAct()'));
  await returnGuest();
  assert(black("game.ply===1&&lanCanAct()"));
  await move(black,12,28);
  // The test clock crosses White's deadline after the second ply.
  assert(white("!$('bonk').hidden"));
  assert.equal(white("$('bonkMessage').textContent"),"you're too slow you've been bonked");
  assert(black("$('bonk').hidden"));
  await poll(white);
  await poll(black);
  for(const seat of [white,black]){
    assert.equal(seat('game.ply'),3);
    assert.equal(seat('game.turn'),'b');
    assert(seat("game.events.some(e=>e.type==='timeout'&&e.color==='w')"));
  }
  // Each seat earns its own captures. The host receives no credit for
  // Black's moves, and the guest never writes to the host's profile.
  white('game.rng=()=>.99');
  await move(black,11,27);
  await move(white,36,27);
  assert.equal(white('profile.awards[medalId(1)].key'),'lan:w:standard:classic');
  assert(black('!profile.awards[medalId(1)]'));
  assert(white('game.awardNotes[medalId(1)]===frames.length-1'));
  assert(black('!Object.hasOwn(game.awardNotes,medalId(1))'));
  await move(black,3,27);
  assert.equal(black('profile.awards[medalId(1)].key'),'lan:b:standard:classic');
  const capturedAt=black('frames.length-1');
  await returnGuest();
  assert.equal(black('game.awardNotes[medalId(1)]'),capturedAt);
  assert.equal(white('game.awardNotes[medalId(1)]'),capturedAt-1);
  for(const seat of [white,black])assert(seat('!stars.size&&!Object.keys(profile.stats).length'));
  await black("submitLan('draw',{decision:'offer'})");
  await poll(white);
  assert(white("!$('acceptDraw').hidden"));
  await white("submitLan('draw',{decision:'accept'})");
  for(const seat of [white,black]){
    await poll(seat);
    assert.equal(seat('game.winner'),'draw');
    assert.equal(seat("endReason(game)"),'Draw by agreement');
    assert(seat("decode(structuredClone(record())).agreed"));
  }
  await white('flushGameSaves()');
  const entries=await white("gamesApi('/recent')");
  assert.equal(entries.length,1);
  assert(entries[0].network&&entries[0].winner==='draw');
  assert.equal(white('JSON.stringify(game.board)'),black('JSON.stringify(game.board)'));
})().catch(error=>{ console.error(error);process.exitCode=1 });
