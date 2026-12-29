// Only describe a potential finishing blow if ordinary chess offers no
// defence. Fortune Chess itself still requires the king to be lost.
function matingThreat(projected,king,from,to){
 const side=projected.board[king].color,enemy=other(side);
 const pos=Object.create(Engine.prototype);
 pos.board=projected.board.slice();
 const attacker=pos.board[to];
 const ownKing=pos.board.findIndex(q=>q?.color===enemy&&q.type==='k');
 if(ownKing<0||pos.controllers(ownKing,side).length)return false;
 pos.ep=attacker.type==='p'&&Math.abs(from-to)===16?{target:(from+to)/2,pawn:to,color:enemy}:null;
 if(pos.ep)pos.board[to]={...attacker,moved:true};
 const response=Object.create(Engine.prototype);
 for(let j=0;j<64;j++){
  const defender=pos.board[j];
  if(defender?.color!==side)continue;
  for(const k of pos.moves(j)){
   response.board=pos.board.slice();
   const victim=enPassantVictim(pos,j,k);
   if(victim!==null)response.board[victim]=null;
   response.board[j]=null;response.board[k]=defender;
   if(!response.controllers(j===king?k:king,enemy).length)return false;
  }
 }
 return true;
}

// Look up identity on the frame on which a role is played, never on the live board.
function identityAt(board,index,id){
 const p=board[index];
 return id&&p?.id!==id?null:p;
}
function actionContext(frame,before,rows){
 const attempt=rows.find(e=>e.type==='attempt'),pending=before?.pending;
 if(!before||!attempt&&!pending||rows.some(e=>e.type==='legacy'))return null;
 const board=before.board,a=attempt?attempt.from:pending.a,b=attempt?attempt.to:pending.b;
 const p=identityAt(board,a,attempt?attempt.actor?.id:pending.attackerId);
 if(!p||!isSquare(b)||attempt?.actor&&(attempt.actor.color!==p.color||attempt.actor.type!==p.type))return null;
 const victim=attempt?.victim??(p.type==='p'&&!board[b]&&a%8!==b%8?a-a%8+b%8:b);
 const prom=rows.find(e=>e.type==='promotion');
 const castle=frame.action?.castle||(p.type==='k'&&Math.abs(a-b)===2);
 const king=board.findIndex(q=>q?.type==='k'&&q.color!==p.color);
 const sim=Object.create(Engine.prototype);
 sim.board=board.slice();sim.board[a]=sim.board[victim]=null;
 sim.board[b]=prom&&frame.board[b]?.id===p.id?frame.board[b]:p;
 const threatens=king>=0&&king!==victim&&sim.attacks(b,king);
 const mate=threatens&&matingThreat(sim,king,a,b);
 function pair(from,to,cell,actorId,targetId){
  return {actor:identityAt(board,from,actorId),target:identityAt(board,cell,targetId),
   start:square(from),dest:square(to),spot:square(cell),from,to,cell};
 }
 const roles=pair(a,b,victim,p.id,attempt?.target?.id);
 if(frame.action?.castle)roles.target=null;
 return {board,frame,before,rows,attempt,pending,p,a,b,victim,castle,prom,threatens,mate,
  king:board[king],kingSquare:king<0?'':square(king),...roles,
  moveRolls:rows.some(e=>e.type==='roll'&&['fear','scare'].includes(e.skill)),
  original:()=>pair(pending.a,pending.b,pending.victimIndex??pending.b,pending.attackerId,pending.pieceId)};
}
function witnessAfter(frame,old,index){
 const position=Object.create(Engine.prototype);position.board=frame.board;
 const friends=frame.board.flatMap((q,i)=>q?.color===old.color?[i]:[]);
 const score=i=>(position.attacks(i,index)?50:0)+(frame.board[i].type==='r'?20:0)-
  Math.max(Math.abs(i%8-index%8),Math.abs((i>>3)-(index>>3)));
 return frame.board[friends.sort((i,j)=>score(j)-score(i))[0]];
}
function challengerAfter(frame,actor,index,revived){
 const killer=frame.board[index];
 if(frame.winner||revived||actor.skill!=='brutal'||killer?.id!==actor.id||killer.skill!=='brutal')return;
 const after=Object.create(Engine.prototype);after.board=frame.board;
 return frame.board.find((q,i)=>q?.skill==='brave'&&q.color!==killer.color&&after.attacks(index,i));
}
