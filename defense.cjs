const {runGame}=require('./game-test.cjs');
runGame(`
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
`);
console.log('Fallback protected the king over moving the rook')
