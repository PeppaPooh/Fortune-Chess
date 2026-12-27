const {runGame}=require('./game-test.cjs');
runGame(`
(async()=>{
let opens=0;
const dialog=$('result');
dialog.showModal=()=>{opens++;dialog.open=true};
dialog.close=()=>{dialog.open=false};
for(lang of Object.keys(locales)){
 labelResult();
 for(const key of ['over','reviewGame','newGame','showResult'])assert.equal($(key).textContent,L(key));
 if(lang==='zh'){
  assert.equal(L('over'),'对局结束');
  assert.equal(L('winW'),'白方获胜');
  assert.equal(L('reviewGame'),'复盘');
 }
 for(const [mode,titles] of [['',['winW','winB','draw']],['b',['victory','loss','draw']],['w',['loss','victory','draw']]]){
 for(const [i,winner] of ['w','b','draw'].entries()){
 savedProfile=freshProfile();displayProfile();
 configure(mode);$('confirm').onclick();if(!mode)$('confirm').onclick();
 assert.equal($('resign').hidden,!mode);
 flipped=!flipped;
 if(winner!=='w')game.board[60]=null;
 if(winner!=='b')game.board[4]=null;
 game.checkWin();game.finish();render();
 const earned=titles[i]==='victory'?[rating+':'+winner+':standard:classic']:[];
 assert.deepEqual([...stars],earned);
 assert(dialog.open);assert.equal($('resultTitle').textContent,L(titles[i]));
 $('reviewGame').onclick();seek(0);seek(1);assert(!dialog.open);
 $('showResult').onclick();assert(dialog.open);
 assert.equal($('resultTitle').textContent,L(titles[i]));
 assert.deepEqual([...stars],earned);
 $('newGame').onclick();assert(!dialog.open);assert.equal(game.winner,null);
 }
}
}
assert.equal(opens,18*Object.keys(locales).length);
for(const side of ['w','b']){
 savedProfile=freshProfile();displayProfile();
 configure(side);$('confirm').onclick();
 globalThis.confirm=()=>false;
 $('resign').onclick();
 assert.equal(game.winner,null);
 globalThis.confirm=()=>true;
 $('resign').onclick();
 assert.equal(game.winner,side);
 assert.equal(stars.size,0);
 assert.equal($('resultTitle').textContent,L('loss'));
 assert($('resign').hidden);
 const saved=decode(structuredClone(record()));
 assert.equal(saved.resigned,other(side));
 assert.equal(saved.frames.at(-1).winner,side);
 assert.throws(()=>decode({...saved,resigned:side}));
 $('newGame').onclick();
}
// The active match, not the menu or board orientation, determines credit.
const posted=[];
location.hostname='127.0.0.1';
globalThis.fetch=async(url,opts)=>{
 assert.equal(url,'/career');
 const update=JSON.parse(opts.body);
 posted.push(update);
 return {ok:true,json:async()=>update.profile};
};
for(const [side,color] of [['w','b'],['b','w']]){
 for(const [index,layout] of [[null,'standard'],[0,'chess960']]){
  for(const [fortune,skills] of [[false,'classic'],[true,'fortune']]){
   configure(side,600);
   game.chess960=index;
   game.fortune=fortune;
   startMatch();
   game.winner=color;
   render();render();
   assert(stars.has('600:'+color+':'+layout+':'+skills));
   await Promise.resolve();await Promise.resolve();
   const post=posted.at(-1);
   assert(post.finished&&post.match===game.tracker.id);
   assert.equal(post.profile.stars['600:'+color+':'+layout+':'+skills],1);
   $('newGame').onclick();
  }
 }
}
assert.equal(stars.size,8);
assert.equal(posted.length,8);
// A delayed result should survive a modal or review, even after its timer fires.
for(const id of ['rules','library','editor','languageDialog','replay']){
 savedProfile=freshProfile();displayProfile();posted.length=0;
 const timers=[];
 setTimeout=(fn,ms)=>timers.push({fn,ms});
 configure('b',600);$('confirm').onclick();
 game.winner='w';game.finish();
 frames.at(-1).fx=[{i:1,at:1,k:'brave',name:'wp'}];
 liveFrame=null;
 render();render();
 await Promise.resolve();await Promise.resolve();
 assert.equal(posted.length,1);assert(!dialog.open);
 if(id==='replay')seek(0);else $(id).showModal();
 const waits=timers.filter(t=>t.ms===3000);
 assert.equal(waits.length,1);waits[0].fn();
 assert(!dialog.open&&!game.resultSeen);
 if(id==='replay')seek(1);else{$(id).close();$(id).onclose()}
 assert(dialog.open&&game.resultSeen);
 $('reviewGame').onclick();render();assert(!dialog.open);
 $('showResult').onclick();assert(dialog.open);
 assert.equal(posted.length,1);
 $('newGame').onclick();
}
})()
`).then(()=>console.log('All result perspectives, review, reopen and reset passed in 13 languages')).catch(e=>{console.error(e);process.exitCode=1});
