const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync(__dirname+'/fortune-chess.html','utf8').split('<script>')[1].split('</script>')[0];
const elements={};
const el=()=>({children:[],hidden:false,add(){},setAttribute(){},remove(){},
 append(...items){this.children.push(...items)},replaceChildren(){this.children=[]},
 showModal(){this.open=true},close(){this.open=false}});
const context=vm.createContext({document:{getElementById:id=>elements[id]??=el(),createElement:el},
 location:{protocol:'http:'},Option:class{},structuredClone,setTimeout(){},confirm:()=>true,
 crypto:require('node:crypto').webcrypto,assert,console});
vm.runInContext(source+`
const armies=()=>Object.fromEntries(['w','b'].map(c=>[c,Object.fromEntries(Object.keys(TYPES).map(t=>[t,'brave']))]));
const piece=(type,color,home,skill='brave')=>({id:color+type+home,type,color,home,skill,moved:false,brutalUntil:-1});
function fresh(){
 const g=new Engine(()=>.99);
 g.start(armies());return g;
}
function bare(){
 const g=fresh();
 g.board.fill(null);g.board[4]=piece('k','b',4);g.board[60]=piece('k','w',60);
 return g;
}
function play(g,pairs){for(const [a,b] of pairs)assert(g.command(a,b),square(a)+'-'+square(b))}
const route=[[62,45],[6,21],[45,62],[21,6]];
const flank=[[57,42],[1,18],[42,57],[18,1]];
{
 const g=fresh(),start=repetitionKey(g);
 assert(!g.command(12,28));
 play(g,route);assert.equal(repetitionKey(g),start);assert.equal(g.winner,null);
 play(g,flank);assert.equal(g.winner,'draw');assert.equal(g.events.at(-1),REPETITION_EVENT);
 assert(!g.command(52,36));assert.equal(g.ply,8);
}
{
 const g=fresh(),k=repetitionKey(g);
 g.board[63].moved=true;assert.notEqual(repetitionKey(g),k); // blocked castling right
 g.board[63].moved=false;g.turn='b';assert.notEqual(repetitionKey(g),k);
 g.turn='w';g.board[52].moved=true;assert.notEqual(repetitionKey(g),k);
 g.board[52].moved=false;g.board[62].skill='prophet';assert.notEqual(repetitionKey(g),k);
 const prophetic=repetitionKey(g);g.board[62].home=57;assert.notEqual(repetitionKey(g),prophetic);
 g.board[62].skill='brave';g.board[62].id='other';assert.equal(repetitionKey(g),k);
 g.board[62].brutalUntil=g.ply;assert.notEqual(repetitionKey(g),k);
 g.ply+=2;assert.equal(repetitionKey(g),k);
}
{
 const g=bare();g.board[63]=piece('r','w',63);g.board[6]=piece('n','b',6);
 const cycle=[[63,55],[6,21],[55,63],[21,6]];
 play(g,cycle);play(g,cycle);assert.equal(g.winner,null); // first position had castling rights
 assert(g.command(63,55));assert.equal(g.winner,'draw');
}
{
 const g=fresh();play(g,[[52,36]]);
 assert.equal(enPassantRight(g),null); // no adjacent enemy pawn
 const noEp=repetitionKey(g);
 g.ep=null;assert.equal(repetitionKey(g),noEp);
 const h=fresh();play(h,[[52,36],[8,16],[36,28],[11,27]]);
 const epKey=repetitionKey(h);
 assert.equal(enPassantRight(h),19);
 play(h,route);assert(!h.moves(28).includes(19));assert.notEqual(repetitionKey(h),epKey);
 play(h,route);assert.equal(h.winner,null);
 const b=fresh();play(b,[[48,40],[12,28],[40,32],[28,36],[51,35],[36,43]]);
 assert(!b.board[35]);assert.equal(b.board[43].color,'b');
}
{
 const g=bare();g.rng=()=>0;
 g.board[56]=piece('r','w',56,'eloquent');g.board[0]=piece('r','b',0,'eloquent');
 play(g,[[56,48],[0,8],[56,48],[0,8]]);
 assert.equal(g.lastMove,null);assert.equal(g.winner,'draw'); // four refusals, same side on turns 0,2,4
}
for(const skip of [false,true]){
 const g=bare();g.rng=()=>0;
 g.board[56]=piece('r','w',56,'brutal');g.board[48]=piece('r','b',48,'swift');
 play(g,[[56,48]]);assert(g.pending);assert.equal(g.positions.size,1);
 if(skip)g.skipSwift();else play(g,[[48,49]]);
 assert.equal(g.ply,1);assert.equal(g.positions.size,2);
}
for(const promo of 'qrbn'){
 const g=bare();g.board[8]=piece('p','w',48);assert(g.command(8,0,promo));
 assert.equal(g.board[0].type,promo);assert.equal(g.winner,null);
}
{
 const g=bare();g.board[56]=piece('r','w',56);assert(g.command(60,58));
 assert.equal(g.board[59].type,'r');assert.equal(g.board[58].type,'k');
 const h=bare();h.ply=149;assert(h.command(60,61));
 assert.equal(h.winner,null); // bare kings may still capture each other
 const stalemate=bare();stalemate.board.fill(null);stalemate.turn='b';
 stalemate.board[0]=piece('k','b',0);stalemate.board[18]=piece('k','w',18);stalemate.board[17]=piece('q','w',17);
 assert(!stalemate.controllers(0,'w').length);
 assert(stalemate.moves(0).every(i=>stalemate.controllers(i,'w').length));
 assert(stalemate.command(0,1));assert.equal(stalemate.winner,null);
}
{
 const g=fresh(),history=[snapshot(g)];
 for(const move of [[52,36],[8,16],[36,28],[11,27]]){
  play(g,[move]);history.push(snapshot(g));
 }
 const finalKey=repetitionKey(g);
 assert.equal(history.at(-1).ep.target,19);
 const old=structuredClone(history);
 for(const f of old)delete f.ep;
 const reopened=new Engine();
 reopened.restorePositions(old);
 assert.equal(reopened.positions.get(finalKey),1);
 assert.equal(previousEp(old.at(-1),old.at(-2)).target,19);
 assert.equal(previousEp(old.at(-1),old.at(-1)),null);
 // En passant can itself trigger Swift, so do not count that half-frame.
 g.board[27].skill='swift';g.board[28].skill='brave';g.rng=()=>0;
 play(g,[[28,19]]);assert(g.pending);history.push(snapshot(g));
 reopened.restorePositions(history);
 assert.equal([...reopened.positions.values()].reduce((a,b)=>a+b,0),5);
 g.skipSwift();assert(!g.board[27]);assert.equal(g.board[19].color,'w');
}
{
 const g=bare();g.board[12]=piece('r','w',12,'brutal');
 const end=bare();end.board[4]=piece('r','w',12,'brutal');
 end.turn='b';end.ply=1;end.board[4].brutalUntil=1;
 g.positions.set(repetitionKey(end),2);
 play(g,[[12,4]]);assert.equal(g.winner,'w');
}
// Keep the current cross-save identity rule, including non-Prophet pawns.
for(const fortune of [true,false])for(const prophet of [true,false]){
 const g=fresh();g.fortune=fortune;
 if(prophet)g.board[48].skill=g.board[49].skill='prophet';
 const original=repetitionKey(g);
 [g.board[48],g.board[49]]=[g.board[49],g.board[48]];
 assert.notEqual(repetitionKey(g),original);
}
// Save/load integrity, including old v4 snapshots that predate frame.ep.
{
 const g=fresh(),history=[snapshot(g)];
 function step(a,b){assert(g.command(a,b));history.push(snapshot(g))}
 function save(){
  return JSON.parse(JSON.stringify({version:4,...g,frames:history}));
 }
 function reject(change){
  const r=save();change(r);assert.throws(()=>decode(r),Error,String(change));
 }
 step(52,36);step(8,16);step(36,28);step(11,27);
 for(const change of [
  r=>r.board[0].id=r.board[1].id, r=>r.frames[1].board[0].id='',
  r=>r.frames[0].board[0].moved=0, r=>r.frames[1].board[0].brutalUntil=2,
  r=>r.frames[2].board[0].brutalUntil=0.5, r=>r.frames[0].ply=-1,
  r=>r.frames[2].ply=4, r=>r.frames[1].action.from=-1,
  r=>r.action.interrupted={from:4,to:64}, r=>r.frames[2].action.castle={rookFrom:1},
  r=>r.frames[1].lastMove.to='36', r=>r.commands[0].a='52', r=>r.commands[0].b=64,
  r=>r.commands[0].promotion='k',r=>r.commands[1].interrupt=0,r=>r.commands[0]=null,
  r=>r.turn='b', r=>r.ply++, r=>r.winner='w', r=>r.ep=null,
  r=>r.frames.at(-1).ep=null,r=>r.frames[1].ep.pawn=28,r=>r.frames[1].ep.target=45,
  r=>r.frames[1].ep.color='b',r=>r.frames[1].board[36].type='n',
  r=>r.frames[1].board[36].moved=false,r=>r.frames.at(-1).end--,
  r=>r.frames[1].fx=[{k:'swift',i:1,at:64,name:'x'}],
 ])reject(change);
 for(const change of [
  h=>h.board[27]=null,h=>h.board[27].type='n',h=>h.board[27].color='w',
  h=>h.ep.pawn=26,h=>h.ep.color='w',h=>h.ep.pawn='27',h=>h.ep.target=18,
 ]){
  const h=Object.assign(new Engine(),save());change(h);
  assert.equal(enPassantRight(h),null);
  assert(!h.moves(28).includes(19));assert(!h.command(28,19));
 }
 const wrongRank=bare();
 wrongRank.board[36]=piece('p','w',52);wrongRank.board[35]=piece('p','b',11);
 wrongRank.ep={pawn:35,target:27,color:'b'};
 assert(!wrongRank.moves(36).includes(27));assert.equal(enPassantRight(wrongRank),null);
 const old=save();for(const f of old.frames)delete f.ep;delete old.ep;
 assert.equal(decode(old).ep.pawn,27);
 g.board[27].skill='swift';g.rng=()=>0;step(28,19);
 assert(g.pending);assert.equal(decode(save()).pending.victimIndex,27);
 for(const change of [
  r=>r.pending=null,r=>r.pending.pieceId='other',r=>r.pending.attackerId='other',
  r=>r.pending.a=27,r=>r.pending.b=20,r=>r.pending.victimIndex=19,r=>r.pending.promotion='k',
  r=>r.frames.at(-1).board[27].skill='brave',r=>r.frames.at(-1).board[28].color='b',
  r=>r.frames.at(-1).pending.promotion='n',
 ])reject(change);
 const pending=save();for(const f of pending.frames)delete f.ep;
 const h=Object.assign(new Engine(),decode(pending));h.positions=new Map();h.restorePositions(h.frames);
 h.skipSwift();assert.equal(h.turn,'b');assert(!h.board[27]);assert.equal(h.board[19].id,'wp4');
}
console.log('Position rights, special moves, refusals and Swift passed');
$('confirm').onclick();$('confirm').onclick();
game.rng=()=>.99;
const act=([a,b])=>{assert(game.command(a,b));render()};
route.forEach(act);
const saved=JSON.parse(JSON.stringify(record()));
for(const f of saved.frames)delete f.ep; // old v4 format
openSaved(decode(saved));seek(0);seek(4);$('resume').onclick();
assert.equal(game.positions.get(repetitionKey(game)),2);
for(let i=0;i<3;i++)render();
flank.forEach(act);
assert.equal(game.winner,'draw');assert.equal($('score').textContent,'½ – ½');
assert.equal($('resultReason').textContent,L('repetition'));
assert($('result').open);assert(!aiTurn());
const done=JSON.parse(JSON.stringify(record()));
$('reviewGame').onclick();
openSaved(decode(done));assert($('resume').hidden);
for(lang of Object.keys(locales)){
 const log=chronicle(game.events,frames,frames.length-1).flat();
 assert.equal(log.at(-1).kind,'result',lang);
 assert(log.at(-1).text.includes(L('repetition')),lang);
 assert(!log.at(-1).text.includes('undefined'));assert(L('repeatRule'));
}
$('returnGame').onclick();resetMatch();
assert.equal(game.winner,null);assert.equal(game.positions.size,0);
console.log('Cross-save threefold repetition, review, result and 13 languages passed');
`,context);

