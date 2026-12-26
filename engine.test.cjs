const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync(__dirname+'/fortune-chess.html','utf8');
const source=html.split('<script>')[1].split('let game=new Engine()')[0];
const {Engine}=vm.runInNewContext(source+';({Engine})',{structuredClone,crypto:require('node:crypto').webcrypto});
const skills=(s='brave')=>Object.fromEntries(['w','b'].map(c=>[c,Object.fromEntries('kqrbnp'.split('').map(t=>[t,s]))]));
function empty(rng=()=>.9){const g=new Engine(rng);g.loadouts=skills();g.board[60]=piece('k','w',60);g.board[4]=piece('k','b',4);return g;}
function piece(type,color,home,skill='brave'){return {id:color+type+home,type,color,home,skill,moved:false,brutalUntil:-1};}
let count=0;function test(name,fn){fn();console.log('PASS',name);count++;}
test('opening gives 20 moves and correct turn progression',()=>{let g=new Engine();g.start(skills());assert.equal(g.board.reduce((n,p,i)=>n+(p?.color==='w'?g.moves(i).length:0),0),20);assert(g.command(52,36));assert.equal(g.turn,'b');assert.equal(g.ep.target,44);assert(!g.command(51,35));});
test('pawn attacks diagonally, not forwards',()=>{let g=empty();g.board[36]=piece('p','w',36);assert(g.attacks(36,27));assert(!g.attacks(36,28));});
test('fear refusal consumes turn',()=>{let g=empty(()=>0);g.board[56]=piece('r','w',56,'prophet');g.board[0]=piece('r','b',0);g.command(56,48);assert(g.board[56]);assert(!g.board[48]);assert.equal(g.turn,'b');});
test('bravery ignores fear and terrifying',()=>{let g=empty(()=>0);g.board[56]=piece('r','w',56);g.board[48]=piece('r','b',48,'terrifying');g.command(56,48);assert.equal(g.board[48].color,'w');});
test('surrender leaves attacker in place and changes defender',()=>{let g=empty(()=>0);g.board[56]=piece('r','w',56);g.board[48]=piece('r','b',48,'prophet');g.command(56,48);assert.equal(g.board[48].color,'w');assert(g.board[56]);});
test('double terror removes attacker',()=>{let g=empty(()=>0);g.board[56]=piece('r','w',56,'prophet');g.board[48]=piece('r','b',48,'terrifying');g.board[0]=piece('r','b',0);g.command(56,48);assert(!g.board[56]);assert.equal(g.board[48].color,'b');});
test('prophet succeeds on face 2 and blocked home removes it',()=>{for(let blocked of [false,true]){let g=empty(()=>1/6);g.board[56]=piece('r','w',56,'brutal');g.board[48]=piece('r','b',8,'prophet');if(blocked)g.board[8]=piece('p','b',8);g.command(56,48);assert.equal(g.board[8]?.type,blocked?'p':'r');}});
test('swift can escape and cancels original capture',()=>{let g=empty(()=>0);g.board[56]=piece('r','w',56,'brutal');g.board[48]=piece('r','b',48,'swift');g.command(56,48);assert(g.pending);assert.equal(g.turn,'b');assert(g.command(48,49));assert.equal(g.board[49].color,'b');assert.equal(g.board[56].color,'w');assert.equal(g.turn,'b');assert.equal(g.ply,1);});
test('swift skip continues capture',()=>{let g=empty(()=>0);g.board[56]=piece('r','w',56,'brutal');g.board[48]=piece('r','b',48,'swift');g.command(56,48);g.skipSwift();assert.equal(g.board[48].color,'w');assert.equal(g.turn,'b');});
test('castling prohibited through attacked transit square',()=>{let g=empty();g.board[63]=piece('r','w',63);assert(g.moves(60).includes(62));g.board[5]=piece('r','b',5);assert(!g.moves(60).includes(62));});
test('castling moves rook and king',()=>{let g=empty();g.board[63]=piece('r','w',63);g.command(60,62);assert.equal(g.board[61].type,'r');assert.equal(g.board[62].type,'k');assert(!g.board[63]);});
test('king may enter attacked square',()=>{let g=empty();g.board[5]=piece('r','b',5);assert(g.moves(60).includes(61));});
test('en passant removes correct pawn',()=>{let g=empty();g.board[28]=piece('p','w',52);g.board[11]=piece('p','b',11);g.turn='b';g.command(11,27);assert(g.moves(28).includes(19));g.command(28,19);assert(!g.board[27]);assert.equal(g.board[19].color,'w');});
test('promotion uses chosen type and its configured skill',()=>{let g=empty();g.loadouts.w.n='swift';g.board[8]=piece('p','w',48);g.command(8,0,'n');assert.equal(g.board[0].type,'n');assert.equal(g.board[0].skill,'swift');});
test('king capture decides victory after defenses',()=>{let g=empty();g.board[12]=piece('r','w',12,'brutal');g.command(12,4);assert.equal(g.winner,'w');});
test('inspiration suppresses fear',()=>{let g=empty(()=>0);g.board[56]=piece('r','w',56,'prophet');g.board[57]=piece('b','w',57,'inspire');g.board[0]=piece('r','b',0);g.command(56,48);assert.equal(g.board[48]?.color,'w');});
test('brutal threat forces fear even when die misses',()=>{let g=empty(()=>.9);g.board[56]=piece('r','w',56,'brutal');g.board[48]=piece('p','b',48);g.board[9]=piece('r','b',9,'prophet');g.command(56,48);g.command(9,8);assert(g.board[9]);assert(!g.board[8]);});
test('eloquent rolls twice per controller',()=>{let seq=[.9,0],g=empty(()=>seq.shift()??.9);g.board[56]=piece('r','w',56,'eloquent');g.board[48]=piece('p','b',48,'swift');g.command(56,48);assert.equal(g.board[48].color,'w');assert.equal(g.events.filter(s=>s.startsWith('劝降')).length,3);});
test('all 960 arrays have mirrored armies and both castling sides work for both colors',()=>{
 const seen=new Set();
 const kit=skills();
 for(let index=0;index<960;index++){
  const game=new Engine();
  game.start(kit,index);
  const row=game.board.slice(0,8).map(p=>p.type).join('');
  assert.equal(game.board.slice(56).map(p=>p.type).join(''),row);
  assert.equal(row.split('').sort().join(''),'bbknnqrr');
  assert.notEqual(row.indexOf('b')%2,row.lastIndexOf('b')%2);
  assert(row.indexOf('r')<row.indexOf('k')&&row.indexOf('k')<row.lastIndexOf('r'));
  if(index===518)assert.equal(row,'rnbqkbnr');
  if(index===0)assert.equal(row,'bbqnnrkr');
  seen.add(row);
  for(const color of ['w','b'])for(const short of [true,false]){
   const base=color==='w'?56:0;
   const k=base+row.indexOf('k'),r=base+(short?row.lastIndexOf('r'):row.indexOf('r'));
   const g=new Engine(()=>{throw Error('unexpected roll during castle')});
   g.start(kit,index);
   g.turn=color;
   const king=g.board[k],rook=g.board[r];
   g.board=g.board.map((piece,i)=>i===k||i===r||piece?.type==='k'?piece:null);
   assert(g.command(k,r),index+' '+color+' '+short);
   assert.equal(g.board[base+(short?6:2)],king);
   assert.equal(g.board[base+(short?5:3)],rook);
   assert.equal(g.board.filter(Boolean).length,3);
   assert(king.moved&&rook.moved);
   assert.equal(g.ply,1);
  }
 }
 assert.equal(seen.size,960);
});
test('Chess960 excludes blocked landings, attacked paths and a discovered attack on a stationary king',()=>{
 const g=new Engine();
 g.start(skills(),0);
 assert(!g.moves(62).includes(63)); // f1 occupied by the other rook
 g.board[61]=null;
 assert(g.moves(62).includes(63));
 g.board[63].moved=true;
 assert(!g.moves(62).includes(63));
 g.start(skills(),518);
 g.board[61]=g.board[62]=g.board[53]=null;
 g.board[45]=piece('r','b',45);
 assert(!g.moves(60).includes(63));
 let index=0;
 do{g.start(skills(),index++)}while(!['r','k'].every((type,i)=>g.board[i+57].type===type));
 g.board[56]=piece('r','b',56);
 g.board[59]=null;
 assert(!g.moves(58).includes(57));
});
test('converted Prophet keeps its identity, home and current army through promotion and two returns',()=>{
 for(const fortune of [false,true]){
  const g=empty(()=>0);g.fortune=fortune;
  g.loadouts.b.n='prophet';g.loadouts.w.n='brave';
  const pawn=g.board[49]=piece('p','w',50,'prophet');
  g.board[48]=piece('r','b',48);g.turn='b';
  assert(g.command(48,49));assert.equal(pawn.color,'b');assert(pawn.moved);
  assert.equal(g.board[49],pawn);assert.equal(pawn.skill,'prophet');
  assert(g.command(60,61));assert(g.command(49,57,'n'));
  assert.equal(pawn.type,'n');assert.equal(pawn.skill,'prophet');
  g.board[58]=piece('r','w',58,'brutal');
  assert(g.command(58,57));assert.equal(g.board[50],pawn);
  assert.equal(pawn.id,'wp50');assert.equal(pawn.color,'b');assert.equal(pawn.type,'n');
  g.rng=()=>.99;assert(g.command(50,35));
  g.board[34]=piece('r','w',34,'brutal');g.rng=()=>0;
  assert(g.command(34,35));assert.equal(g.board[50],pawn);
  assert.equal(g.board.filter(p=>p?.id===pawn.id).length,1);
 }
});
test('a Prophet king survives capture only if its return square is free',()=>{
 for(const blocked of [true,false]){
  const g=empty(()=>0),king=g.board[4];king.skill='prophet';
  g.board[5]=king;g.board[4]=blocked?piece('n','b',4):null;
  g.board[13]=piece('r','w',13,'brutal');
  assert(g.command(13,5));assert.equal(g.winner,blocked?'w':null);
  assert.equal(g.board[4]===king,!blocked);
 }
});
test('castling stays lost after conversion, promotion or resurrection on the rook square',()=>{
 for(const index of [null,0]){
  const g=new Engine(()=>0);g.start(skills(),index);
  const k=index===null?60:62,to=index===null?62:63;
  g.board=g.board.map((p,i)=>i===63||p?.type==='k'?p:null);
  assert(g.castle(k,to));
  const rook=g.board[63];rook.color='b';rook.skill='prophet';
  g.board[55]=piece('r','w',55);
  assert(g.persuade(55,63));assert(!g.castle(k,to));
  g.board[63]=null;g.action={};g.reborn(rook);assert(!g.castle(k,to));
  g.board[63]=null;g.board[55]=piece('p','b',15);
  g.move(55,63,'r');assert.equal(g.board[63].type,'r');assert(g.board[63].moved);
  assert(!g.castle(k,to));
 }
});
test('fear checks each controller, inspire follows allegiance, terror can remove a king',()=>{
 const g=empty(()=>0);g.board[60].skill='prophet';
 g.board[52]=piece('p','b',52,'terrifying');
 for(const i of [48,55])g.board[i]=piece('r','b',i);
 assert(g.command(60,52));assert.equal(g.winner,'b');assert(!g.board[60]);
 assert.equal(g.events.filter(e=>e.startsWith('怕死 ·')).length,2);
 const h=empty(()=>0);
 for(const i of [48,55])h.board[i]=piece('r','w',i,'inspire');
 assert(h.inspired(52,'w'));h.board[48].color='b';assert(h.inspired(52,'w'));
 h.board[55].color='b';assert(!h.inspired(52,'w'));assert(h.inspired(52,'b'));
});
test('Eloquent rolls twice for each controller even after the first success',()=>{
 const g=empty(()=>0);
 g.board[48]=piece('r','w',48,'eloquent');g.board[55]=piece('r','w',55);
 g.board[50]=piece('p','b',50,'prophet');
 assert(g.command(48,50));assert.equal(g.board[50].color,'w');
 assert.equal(g.events.filter(e=>e.startsWith('劝降 ·')).length,4);
});
test('en passant uses the victim square for persuasion and Prophet resurrection',()=>{
 for(const skill of ['brave','brutal']){
  const g=empty(()=>0);g.turn='b';g.board[28]=piece('p','w',52,skill);
  const pawn=g.board[11]=piece('p','b',11,'prophet');
  assert(g.command(11,27));g.board[26]=piece('r','w',26);
  assert(g.command(28,19));assert.equal(g.ep,null);assert.equal(g.action.victim,27);
  if(skill==='brave'){
   assert.equal(g.board[27],pawn);assert.equal(pawn.color,'w');assert(g.board[28]);
  }else{
   assert.equal(g.board[11],pawn);assert.equal(pawn.color,'b');assert(g.board[19]);
  }
 }
});
test('Brutal uses the capturing skill before promotion and expires after the opposing turn',()=>{
 for(const brutal of [true,false]){
  const g=empty();g.loadouts.w.q=brutal?'brave':'brutal';
  const pawn=g.board[9]=piece('p','w',49,brutal?'brutal':'brave');
  g.board[0]=piece('r','b',0);assert(g.command(9,0,'q'));
  assert.equal(pawn.brutalUntil,brutal?g.ply:-1);
  assert(g.command(4,5));assert(pawn.brutalUntil<g.ply);
 }
});
test('Swift countercapture, conversion and promotion settle only once',()=>{
 for(const convert of [true,false]){
  const dice=[.99,0,convert?0:.99],g=empty(()=>dice.shift()??.99);
  g.board[56]=piece('r','w',56,'prophet');g.board[48]=piece('r','b',48,'swift');
  assert(g.command(56,48));assert(g.pending);
  assert(g.command(48,56));assert(!g.pending);assert.equal(g.ply,1);assert.equal(g.turn,'b');
  assert.equal(g.board[56].color,'b');assert.equal(!!g.board[48],convert);
  assert(!g.events.some(e=>e.includes('继续结算')));
 }
 const h=empty(()=>0);h.board[40]=piece('r','w',40,'brutal');
 h.board[48]=piece('p','b',48,'swift');h.loadouts.b.n='brutal';
 assert(h.command(40,48));assert(h.pending);assert(h.command(48,56,'n'));
 assert.equal(h.board[56].type,'n');assert.equal(h.board[56].brutalUntil,-1);
 assert.equal(h.ply,1);assert.equal(h.turn,'b');
});
test('restarting an engine clears match state while preserving mode, layout and dice',()=>{
 const rng=()=>0,g=new Engine(rng);g.fortune=true;g.start(skills(),0);
 assert(g.command(52,36));g.winner='b';g.pending={};g.fx.push({});g.resigned='w';
 g.start(skills());
 assert.equal(g.rng,rng);assert.equal(g.chess960,0);assert(g.fortune);
 assert.equal(g.board.filter(Boolean).length,32);assert(!g.board[36]);
 assert.equal(g.ply,0);assert.equal(g.turn,'w');assert.equal(g.positions.size,0);
 for(const key of ['events','commands','fx'])assert.equal(g[key].length,0);
 for(const key of ['action','lastMove','ep','pending','winner','resigned'])assert(!g[key]);
});
console.log(count+' engine tests passed');
