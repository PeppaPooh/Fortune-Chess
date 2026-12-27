// Optional, run with node --expose-gc profile.cjs. Timings are diagnostic only.
const {runGame}=require('./game-test.cjs');
runGame(`
$('confirm').onclick();$('confirm').onclick();
let count=0,create=document.createElement;
document.createElement=t=>{if(t==='button')count++;return create(t)};
function time(label,n,run){
 const start=performance.now();
 for(let i=0;i<n;i++)run(i);
 console.log(label,n,(performance.now()-start).toFixed(1)+' ms');
}
time('selection renders (mock DOM)',200,i=>{selected=i%2?null:52;render()});
console.log('buttons created',count);
time('starting move lists',1000,()=>candidates(game));
time('starting controller queries',10000,i=>game.controllers(i%64,'w'));
time('fallback decisions',20,()=>emergencyMove(game,candidates(game)));
const open=new Engine();
open.start(game.loadouts);
open.board=open.board.map(p=>p?.type==='k'?p:null);
for(const i of [9,14,19,29,33,43,54])open.board[i]={...game.board[59],id:'q'+i,moved:true};
const mobile=candidates(open);
time('fallback, '+mobile.length+' candidates',10,()=>emergencyMove(open,mobile));
// Keep 32 pieces so the long-game sample stresses full-board snapshots.
// Only make quiet moves, selecting from a reproducible stream.
let seed=17;
function pick(n){seed=(Math.imul(1664525,seed)+1013904223)>>>0;return Math.floor(n*seed/4294967296)}
game.rng=()=>.99;
const heap=()=>{gc?.();return process.memoryUsage().heapUsed};
const startHeap=heap();
let fullBytes=0,appendBytes=0;
let base=lanLengths();
for(let ply=1;ply<=1000;ply++){
 const moves=candidates(game).filter(m=>!game.board[m.b]&&enPassantVictim(game,m.a,m.b)===null);
 const m=moves[pick(moves.length)];
 assert(m&&game.command(m.a,m.b,m.promo||'q')&&!game.winner, 'ply '+ply);
 const state=lanRecord(),tail=lanTail(state,base);
 appendBytes+=Buffer.byteLength(JSON.stringify(tail));
 fullBytes+=Buffer.byteLength(JSON.stringify(state));
 assert.equal(tail.frames.length,1);
 base=lanLengths();
 if(![100,500,1000].includes(ply))continue;
 console.log('cumulative full / append bytes',fullBytes,appendBytes);
 console.log(ply+' plies, heap change',heap()-startHeap);
 const options=candidates(game);
 time('fallback at '+ply+' plies, '+options.length+' candidates',10,()=>emergencyMove(game,options));
 time('recent moves at '+ply+' plies',10000,()=>recentMoves(frames));
 let json,save;
 time('serialize',1,()=>{json=JSON.stringify(record())});
 console.log('save bytes',Buffer.byteLength(json),'LAN bytes',Buffer.byteLength(JSON.stringify(lanRecord())));
 time('parse and validate',1,()=>{save=decode(JSON.parse(json))});
 const restored=new Engine();restored.restorePositions(save.frames);
 assert.equal(JSON.stringify([...restored.positions]),JSON.stringify([...game.positions]));
 assert.equal(save.frames.length,ply+1);
 assert.equal(save.board.filter(Boolean).length,32);
 const before=JSON.stringify(game.board);
 loadLanState(JSON.parse(JSON.stringify(lanRecord())),{role:'guest',loaded:false});
 assert.equal(JSON.stringify(game.board),before);game.rng=()=>.99;
 seek(0);assert.equal(cursor,0);seek(ply);assert.equal(cursor,-1);
}
`,{gc:global.gc,performance,process,Buffer});
