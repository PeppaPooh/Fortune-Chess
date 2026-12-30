let lastLog;
function drawLog(events,index){
 const log=$('log');
 const edition=game.editions,seed=game.storySeed;
 if(lastLog?.history===frames&&lastLog.notes===game.awardNotes&&lastLog.index===index&&lastLog.lang===lang&&lastLog.length===events.length&&
    lastLog.book===edition?.[index]&&lastLog.edition===edition&&lastLog.seed===seed&&lastLog.frame===frames[index]&&lastLog.tail===events.at(-1))return;
 lastLog={history:frames,notes:game.awardNotes,index,lang,length:events.length,edition,book:edition?.[index],seed,frame:frames[index],tail:events.at(-1)};
 let entries;
 try{entries=chronicle(events,frames,index,seed,edition,game.awardNotes)}
 catch(error){
  console.warn('Chronicle unavailable',error);
  entries=[events.map(technicalEvent).filter(Boolean).map(text=>({kind:'plain',text}))];
 }
 renderChronicle(log,entries);
}
function renderChronicle(log,entries){
 log.dir=['ar','fa'].includes(lang)?'rtl':'ltr';
 log.replaceChildren();
 for(const lines of entries){
  const group=document.createElement('div');group.className='dispatch';
  for(const {kind,text,speaker,color} of lines){
   const el=document.createElement('p');el.className=kind;
   if(kind==='awardNote')el.append(awardBadge(),text);
   else if(speaker){
    const who=document.createElement('strong');
    who.className=color==='w'?'whiteVoice':'blackVoice';
    who.textContent=speaker+narrativeLibrary[lang].grammar.separator;
    el.append(who,text);
   }else el.textContent=text;
   group.append(el);
  }
  log.append(group);
 }
 log.scrollTop=log.scrollHeight;
}
