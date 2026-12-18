const vm=require('vm'),fs=require('fs'),assert=require('assert/strict');
const src=fs.readFileSync(__dirname+'/fortune-chess.html','utf8').split('<script>')[1].split('</script>')[0];
const els={},el=()=>({hidden:false,remove(){},append(){},add(){},replaceChildren(){},setAttribute(){}});
const ctx=vm.createContext({document:{getElementById:id=>els[id]??=el(),createElement:el},Option:class{},location:{protocol:'http:'},setTimeout(){},structuredClone,crypto:require('crypto').webcrypto,AbortSignal,assert,fetch:async()=>({ok:true,json:async()=>({move:'e2e4'})})});
vm.runInContext(src+`
let opens=0;
const dialog=$('result');
dialog.showModal=()=>{opens++;dialog.open=true};
dialog.close=()=>{dialog.open=false};
for(const [mode,titles] of [['',['White Wins','Black Wins','Draw']],['b',['Victory','Loss','Draw']],['w',['Loss','Victory','Draw']]]){
 for(const [i,winner] of ['w','b','draw'].entries()){
 $('mode').value=mode;configure();$('confirm').onclick();if(!mode)$('confirm').onclick();
 flipped=!flipped;
 if(winner!=='w')game.board[60]=null;
 if(winner!=='b')game.board[4]=null;
 game.checkWin();game.finish();render();
 assert(dialog.open);assert.equal($('resultTitle').textContent,titles[i]);
 $('reviewGame').onclick();seek(0);seek(1);assert(!dialog.open);
 $('showResult').onclick();assert(dialog.open);
 $('newGame').onclick();assert(!dialog.open);assert.equal(game.winner,null);
 }
}
assert.equal(opens,18);
`,ctx);
console.log('All nine result perspectives, review, reopen and reset passed');
