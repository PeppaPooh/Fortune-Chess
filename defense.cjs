const vm=require('vm'),fs=require('fs'),assert=require('assert/strict');
const src=fs.readFileSync(__dirname+'/fortune-chess.html','utf8').split('<script>')[1].split('</script>')[0];
const els={},el=()=>({hidden:false,remove(){},append(){},add(){},replaceChildren(){},setAttribute(){}});
const ctx=vm.createContext({document:{getElementById:id=>els[id]??=el(),createElement:el},Option:class{},location:{protocol:'http:'},setTimeout(){},structuredClone,crypto:require('crypto').webcrypto,AbortSignal,assert,fetch:async()=>({ok:true,json:async()=>({move:'e2e4'})})});
vm.runInContext(src+`
$('confirm').onclick();$('confirm').onclick();
game.board=Array(64).fill(null);
for(const [i,color,type] of [[0,'b','r'],[4,'b','k'],[60,'w','r'],[63,'w','k']])
 game.board[i]={color,type,id:i,moved:true,skill:'brave'};
game.turn='b';
const before=JSON.stringify(game);
const pick=emergencyMove(game,candidates(game));
assert.equal(JSON.stringify(game),before);
game.command(pick.a,pick.b);
assert.equal(game.controllers(game.board.findIndex(p=>p?.color==='b'&&p.type==='k'),'w').length,0);
`,ctx);
console.log('Fallback protected the king over moving the rook')
