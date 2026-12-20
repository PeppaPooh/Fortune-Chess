// Exercise the actual scripts served to each seat against one HTTP room.
// Step the polling loop explicitly so no real-time sleeps are required.
const vm = require('node:vm');
const assert = require('node:assert/strict');
const {webcrypto} = require('node:crypto');
const room = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));

async function client(origin, guest) {
  const html = await (await fetch(origin)).text();
  const script = html.split('<script>')[1].split('</script>')[0];
  const elements = {};
  const element = () => ({
    children: [], hidden: false, setAttribute(){}, add(){}, remove(){},
    append(...nodes){this.children.push(...nodes)},
    replaceChildren(...nodes){this.children=nodes},
    showModal(){this.open=true}, close(){this.open=false}
  });
  // Mirror the initially hidden elements from each served page.
  for (const id of ['bonk', 'lanActions', 'acceptDraw']) {
    elements[id] = element();
    elements[id].hidden = html.match(new RegExp('<[^>]+id="'+id+'"[^>]*>'))[0].includes('hidden');
  }
  const ctx = vm.createContext({
    document: {
      documentElement:{toggleAttribute(){}},
      getElementById:id=>elements[id]??=element(), createElement:element
    },
    location:new URL(origin), Option:class{}, crypto:webcrypto, structuredClone,
    setTimeout(){}, clearTimeout(){}, confirm:()=>true, AbortSignal,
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
  white("lan=lanSession('host',"+JSON.stringify({token:room.host,invites:[]})+");configure()");
  black("lan=lanSession('guest',"+JSON.stringify({token:'b'.repeat(64),invite:room.invite,joining:true})+")");
  async function poll(player){
    await player('lanPoll(lan)');
    assert(player('lan.connected'),player('lan.error')||'poll failed');
  }
  await poll(black);
  await poll(white);
  assert.equal(black('setupSide'),'b');
  assert.equal(white('setupSide'),'w');
  await black("draft.b.q='terrifying';$('confirm').onclick()");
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
  await move(white,52,36);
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
    assert.equal(seat('game.events.at(-1)'),'BONK:w');
  }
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
  assert.equal(white('JSON.stringify(game.board)'),black('JSON.stringify(game.board)'));
})().catch(error=>{ console.error(error);process.exitCode=1 });
