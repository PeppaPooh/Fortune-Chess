// One headless game for tournament.py. Exchange only /choose requests and
// replies over stdio. Use the shipped game for every action, including Swift.
const {runGame}=require('./game-test.cjs');
const input=require('node:readline').createInterface({input:process.stdin})[Symbol.asyncIterator]();
const config=JSON.parse(process.argv[2]);
async function request(body,swift){
 console.log(JSON.stringify({body,swift}));
 const reply=await input.next();
 if(reply.done)throw Error('Missing bot reply');
 return JSON.parse(reply.value);
}
runGame(`
(async()=>{
 function stream(seed){
  return ()=>((seed=(Math.imul(1664525,seed)+1013904223)>>>0)/4294967296);
 }
 const {seed,layout,fortune,levels,limit,books}=config;
 const deal=stream(seed),dice=stream(seed^0x456789ab);
 Math.random=stream(seed^0x76543210);
 game=new Engine(deal);
 game.fortune=fortune;
 draft={w:randomSkillLoadout(deal),b:randomSkillLoadout(deal)};
 game.start(draft,layout);
 game.rng=dice;
 game.bookUntil=books?3+Math.floor(deal()*5):0;
 game.storySeed=seed;
 $('setup').hidden=true;
 beginHistory();
 fetch=async(_,options)=>{
  const result=await request(JSON.parse(options.body),!!game.pending);
  return {ok:true,json:async()=>result};
 };
 let turns=0;
 while(!game.winner&&game.ply<limit){
  bot=game.turn;rating=levels[bot];
  const before=frames.length;
  await playBot();
  if(failure)throw Error(failure);
  if(before===frames.length)break;
  turns++;
 }
 const outcome=game.winner||(game.ply>=limit?'limit':'blocked');
 console.log(JSON.stringify({outcome,ply:game.ply,turns,cutoff:game.bookUntil}));
})()`,{request,config}).catch(e=>{console.error(e);process.exitCode=1}).finally(()=>process.stdin.destroy());
