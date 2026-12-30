// Earlier branches have priority. One slot spans the entire exchange,
// even if a Swift response later resumes the original attack.
function voices({entry,selector,board,frame,allegiance,book,start,dest,mate}){
 let spoken=false;
 function talk(person,role,text){
  entry.push({kind:'speech',speaker:speakerName(person,role),color:person.color,text});
 }
 function exchange(key,first,second){
  if(spoken||!first[0]||!second[0])return false;
  const chosen=selector.select(book,key);
  if(!chosen){
   // Optional scenes can fall through without consuming the exchange.
   if(!narrativeDefinitions[key]?.optional)spoken=true;
   return false;
  }
  const [a,b,description,closing]=fillLines(chosen,characterName(first[0]),characterName(second[0]),start,dest,lang,mate);
  const stage=()=>{if(description)entry.push({text:description,kind:'story'})};
  if(key==='flinch')stage();
  talk(...first,a);
  if(key!=='flinch')stage();
  talk(...second,b);
  if(closing)talk(...first,closing);
  spoken=true;
  return true;
 }
 function defiance(brute,hero){
  exchange('defiance',[brute,'brutal'],[hero,'brave']);
 }
 function refusal(actor,foe,scared,mate,threatens,start){
  if(!foe)return;

  if(actor.skill==='brutal'&&!scared){
   // Only a fellow soldier can complain about being sent to die.
   const ally=board.find(q=>q?.color===actor.color&&q.type==='n'&&q.id!==actor.id)
    ??board.find(q=>q?.color===actor.color&&q.id!==actor.id);
   if(ally)exchange('flinch',[ally,null],[actor,'brutal']);
   else{
    const row=selector.select(book,'flinch',x=>x.narration&&!x.narration.includes('{first}'));
    if(row){
     entry.push({text:fillLines(row,'',characterName(actor),start,dest,lang,mate)[2],kind:'story'});
    }
   }
  }else if(scared){
   exchange('terror',[foe,'terrifying'],[actor,'scare']);
  }else if(foe.type==='k'&&threatens){
   exchange('royal',[foe,null],[actor,null]);
  }else if(foe.skill==='brutal'){
   exchange('mercy',[foe,'brutal'],[actor,'fear']);
  }else{
   exchange('fear',[foe,null],[actor,'fear']);
  }
 }
 function betrayal(old,recruiter,index){
  const recruit=frame.board[index];
  if(!old||!recruit||old.id!==recruit.id||old.color===recruit.color)return;
  const previous=allegiance.get(old.id);
  const comrades=new Set(board.filter(q=>q?.color===old.color&&q.id!==old.id).map(q=>q.id));
  allegiance.set(old.id,comrades);
  const witness=witnessAfter(frame,old,index);
  if(!witness){
   exchange('alone',[recruiter,null],[recruit,'turncoat']);
  }else if(previous){
   exchange('again',[witness,null],[recruit,'turncoat']);
  }else if(old.type==='k'){
   exchange('kingChanges',[witness,null],[recruit,'turncoat']);
  }else if(witness.type==='k'){
   exchange('desertion',[witness,null],[recruit,'turncoat']);
  }else{
   exchange('betrayal',[witness,null],[recruit,'turncoat']);
  }
 }
 function confrontation(actor,target,challenger){
  if(spoken||!actor||!target)return;
  const changed=allegiance.get(actor.id)?.has(target.id)?actor:
   allegiance.get(target.id)?.has(actor.id)?target:null;
  if(changed){
   const former=changed===actor?target:actor;
   exchange('reunion',[former,null],[changed,'turncoat']);
  }else if(actor.skill==='brutal'&&target.skill==='brave'){
   exchange('lastMercy',[actor,'brutal'],[target,'brave']);
  }
  else if(actor.skill==='brave'&&target.skill==='terrifying'){
   exchange('unafraid',[target,'terrifying'],[actor,'brave']);
  }else if(actor.skill==='brutal'&&!challenger){
   if(target.skill==='brutal'||selector.execution())
    exchange('execution',[actor,'brutal'],[target,null]);
   else exchange('plea',[target,null],[actor,'brutal']);
  }else if(target.skill==='brave'){
   exchange('lastStand',[actor,null],[target,'brave']);
  }else if(actor.skill==='eloquent'){
   exchange('failedPitch',[actor,'eloquent'],[target,null]);
  }
 }
 return {exchange,defiance,refusal,confrontation,betrayal,get spoken(){return spoken}};
}
