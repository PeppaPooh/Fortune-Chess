// Golden output captured from the last v1.7.2 build, before event migration.
// Hash the entries, not their DOM, to catch differences in exact punctuation,
// attribution, dice presentation, ordering and deterministic variant selection.
const {runGame}=require('../game-test.cjs');
const {createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const digest=x=>createHash('sha256').update(JSON.stringify(x)).digest('hex');
const sample=runGame(`
(()=>{
 const games=[],texts=Object.fromEntries(Object.keys(locales).map(code=>[code,[]]));
 for(let i=0;i<8;i++){
  let state=103+i;
  const random=()=>((state=(Math.imul(state,1664525)+1013904223)>>>0)/4294967296);
  const g=new Engine(random);
  g.fortune=i%2===0;
  g.start({w:randomSkillLoadout(random),b:randomSkillLoadout(random)},i%3?null:137);
  const history=[snapshot(g)];
  trackHistory(g,history);
  for(let n=0;n<65&&!g.winner;n++){
   const options=candidates(g),captures=options.filter(move=>g.board[move.b]);
   const pool=captures.length&&random()<.7?captures:options;
   if(g.pending&&(!options.length||random()<.35)){g.skipSwift();continue}
   if(!pool.length)break;
   const {a,b,promo}=pool[Math.floor(random()*pool.length)];
   assert(g.command(a,b,promo||'q'));
  }
  games.push({board:g.board,commands:g.commands,ply:g.ply,winner:g.winner,state});
  for(lang of Object.keys(texts)){
   const result=chronicle(g.events,history,history.length-1,i*177);
   texts[lang].push(result);
  }
 }
 return {games,texts};
})()`);
const actual=Object.fromEntries(Object.entries({gameplay:sample.games,...sample.texts}).map(([k,v])=>[k,digest(v)]));
assert.deepEqual(actual,require('./baseline.json'));
console.log('v1.7.2 gameplay and Chronicle baseline passed in 13 languages');
