// A scene fires in one of three places: the opening order, the ordered
// event stream, or the aftermath. One conversation slot spans all three.
function orderScene(c){
 if(!c.attempt)return 'skip';
 if(c.castle)return 'castle';
 if(c.mate)return c.target?'mateCapture':'mate';
 if(c.target){
  if(c.victim!==c.b)return c.threatens?'epCheck':'ep';
  if(c.target.type==='k')return c.threatens?'crownCheck':'crown';
  return c.threatens?'attackCheck':'attack';
 }
 return c.threatens?'check':c.moveRolls?'danger':'march';
}
function termsScene(c,e){
 if(c.spot!==c.dest)return e.twice?'epTwice':'epTerms';
 if(e.twice)return e.count===1?'eloquent':'eloquentMany';
 return e.count===1?'parley':'chorus';
}
function directAction(c,selector,allegiance,book){
 const {board,before,frame,pending,attempt,rows,p,a,b,castle,mate,prom,threatens,moveRolls}=c;
 const entry=[],grammar=narrativeLibrary[lang].grammar;
 const add=(text,kind='story')=>{if(text)entry.push({text,kind})};
 const voice=voices({...c,entry,selector,allegiance,book});
 function tell(scene,extra={},kind='story'){
  const key=scene.startsWith('brutal.')?scene:'story.'+scene;
  const row=selector.select(book,key);
  if(!row)return false;
  add(formatNarrative(row.narration,narrativeSlots(c,extra)),kind);
  return true;
 }
 tell(pending?'response':'turn',{team:teamName(pending?before.turn:p.color)},'action');
 if(rows.some(e=>e.type==='fallback'))tell('fallback',{},'note');
 if(frame.action?.castle&&frame.chess960!=null){
  const leg=(from,to)=>from===to?from:from+' → '+to;
  const notation=castle.rookTo%8===5?'O-O':'O-O-O';
  add([notation,characterName(p)+' '+leg(c.start,c.dest),
   characterName(board[castle.rookFrom])+' '+leg(square(castle.rookFrom),square(castle.rookTo))].join(' · '));
 }else{
  const rank=c.start[1];
  tell(orderScene(c),{rook:pieceName('r'),rookFrom:(b>a?'h':'a')+rank,rookTo:(b>a?'f':'d')+rank});
 }
 for(const fx of frame.fx){
  if(!attempt)continue;
  if(fx.k==='brave'&&fx.id===p.id)tell('brave',{},'note');
  if(fx.k==='inspire'&&board[fx.i]?.color===c.actor.color)
   tell('inspire',{ally:characterName(board[fx.i]),allySquare:square(fx.i)},'note');
 }
 let fearSource=null,scared=false;
 for(const e of rows){
  const {actor,target,spot,to,cell,dest}=c;
  switch(e.type){
   case 'roll':{
    const located=(e.skill==='fear'||e.skill==='surrender')&&isSquare(e.at);
    const source=located?board[e.at]:target;
    if(e.skill==='fear'&&e.hit&&!fearSource)fearSource=source;
    if(e.skill==='scare'&&e.hit)scared=true;
    add(rollEntry(e,source,located?square(e.at):spot),e.hit?'hit':'miss');
    break;
   }
   case 'refusal':{
    const royal=actor.skill!=='brutal'&&!scared&&fearSource?.type==='k'&&threatens;
    voice.refusal(actor,scared?target:fearSource,scared,mate,threatens,c.start);
    if(grammar.royalHalt||!royal||!entry.some(line=>line.kind==='speech'))tell('halt');
    break;
   }
   case 'flight':
    if(target)voice.exchange('panic',[target,'terrifying'],[actor,'fear']);
    tell('fled');break;
   case 'offer':
    tell(termsScene(c,e),{count:e.count,terms:[L('surrender')+' × '+e.count,e.twice&&L('eloquent')+' × 2'].filter(Boolean).join(' · ')});
    break;
   case 'blocked':{
    const key={brutal:'brutal',brave:'blockedBrave',inspire:'blockedInspire'}[e.cause]||'blockedNone';
    tell(key,{guard:isSquare(e.guard)?square(e.guard):'?',reason:technicalEvent(e)},'note');
    break;
   }
   case 'defect':
    tell('convert',{team:teamName(actor.color)});
    if(target?.skill==='brutal')tell('brutal.turncoat');
    voice.betrayal(target,actor,cell);break;
   case 'swift':
    voice.exchange('swift',[actor,null],[target,'swift']);tell('swift');break;
   case 'resume':
    if(pending){Object.assign(c,c.original());tell('resume')}
    break;
   case 'cancel':tell('cancel');break;
   case 'promotion':{
    const piece=pieceName(e.piece);
    tell('promote',{piece:grammar.lowerPromotion?piece.toLowerCase():piece,gift:L(e.skill)});
    const promoted=identityAt(frame.board,to,actor.id),liege=frame.board.find(q=>q?.color===actor.color&&q.type==='k');
    if(promoted)voice.exchange('promotion',[liege,null],[promoted,null]);
    break;
   }
   case 'capture':{
    const killer=frame.board[to],victor=characterName(killer||actor);
    const revived=rows.some(x=>x.type==='revival');
    const challenger=challengerAfter(frame,actor,to,revived);
    if(!revived&&!prom)voice.confrontation(actor,target,challenger);
    tell('fall',{victor,landing:spot!==dest?' ('+victor+' · '+dest+')':''});
    if(target?.skill==='brutal')tell(actor.skill==='brutal'?'brutal.equals':'brutal.reckoning');
    else if(actor.skill==='brutal')tell('brutal.cruelty');
    if(challenger)voice.defiance(killer,challenger);
    if(!frame.winner&&actor.skill==='brutal')tell('dread',{victor},'note');
    break;
   }
   case 'revival':
    voice.exchange('prophet',[actor,null],[target,'prophet']);
    tell('reborn',{home:square(e.home)});break;
   case 'occupied':
    tell('shut',{home:target?square(target.home):'?'});break;
   case 'end':
    if(e.reason==='king')tell(e.winner==='draw'?'draw':'win',{winner:teamName(e.winner),verdict:technicalEvent(e)},grammar.finishKind);
    break;
   case 'legacy':case 'timeout':add(technicalEvent(e));break;
  }
 }
 if(!voice.spoken&&!c.target&&attempt&&frame.board[b]?.id===p.id){
  const source=frame.fx.find(f=>f.k==='inspire');
  if(source)voice.exchange('rally',[board[source.i],'inspire'],[p,null]);
  if(p.skill==='brave'&&frame.fx.some(f=>f.k==='brave'&&f.id===p.id)){
   const position=Object.create(Engine.prototype);position.board=board;
   const foes=position.controllers(b,other(p.color)).map(j=>board[j]);
   const brute=foes.find(q=>q.skill==='brutal');
   if(brute)voice.defiance(brute,p);
   else voice.exchange('advance',[foes[0],null],[p,'brave']);
  }
 }
 if(!c.target&&!castle&&frame.board[b]?.id===p.id&&!prom&&(moveRolls||threatens))tell(threatens?'breakCheck':'break');
 if(rows.some(repeated))add(L('repeatLog')+' · '+L('repetition'),'result');
 return entry;
}
