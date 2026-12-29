function formatNarrative(template,vars){
 return template.replace(/{{|}}|\{(\w+)\}/g,(token,k,index)=>{
  if(!k)return token[0];
  let value=Object.hasOwn(vars,k)?String(vars[k]??''):'';
  if((k==='actorNoun'||k==='targetNoun')&&(index===0||/[.!?]\s+$/.test(template.slice(0,index)))){
   value=value.charAt(0).toUpperCase()+value.slice(1);
  }
  return value;
 });
}
function characterName(p,code=lang){
 const grammar=narrativeLibrary[code].grammar;
 return p?grammar.names[p.color+p.type]:grammar.guard;
}
function speakerName(piece,role,code=lang){
 const grammar=narrativeLibrary[code].grammar;
 const actor=characterName(piece,code);
 if(role==='turncoat')return formatNarrative(grammar.turncoat,{actor});
 return role&&role!=='-'?locales[code][role]+grammar.roleJoin+actor:actor;
}
function inflect(piece,code){
 const label=characterName(piece,code);
 if(!piece)return label;
 switch(narrativeLibrary[code].grammar.nounForm){
  case 'german':{
   const [color,noun]=label.split(' ');
   return (piece.type==='q'?'die':'der')+' '+color.toLowerCase().replace(/er$/,'e')+' '+noun;
  }
  case 'french':case 'spanish':{
   const article=['q','r'].includes(piece.type)?'la':code==='fr'?'le':'el';
   return article+' '+label.toLowerCase();
  }
  case 'lower':return label.toLowerCase();
  default:return label;
 }
}
function fillLines(row,first,second,from,to,code,mate){
 const vars={first,second,from,to,peril:narrativeLibrary[code].grammar.peril[mate?1:0]};
 return [row.first,row.second,row.narration,row.closing??''].map(text=>formatNarrative(text,vars));
}
function narrativeSlots({actor,target,start,dest,spot,king,kingSquare,mate},extra={},code=lang){
 const loc=locales[code],grammar=narrativeLibrary[code].grammar;
 const name=p=>characterName(p,code);
 const vars={
  actor:name(actor),target:name(target),actorNoun:inflect(actor,code),targetNoun:inflect(target,code),
  from:start,to:dest,spot,king:name(king),kingSquare,verb:grammar.verbs?.[actor.type],
  details:[name(king),mate&&kingSquare,target&&name(target),target&&spot].filter(Boolean).join(' · '),
  voices:grammar.voices?.[extra.count===1?0:1],
  ...Object.fromEntries(['turn','swift','fallback','skip','brave','inspire','eloquent','brutal'].map(k=>[k,loc[k]])),
  ...extra
 };
 return vars;
}
function rollEntry(e,source,cell){
 const grammar=narrativeLibrary[lang].grammar;
 const skill=formatNarrative(grammar.die,{skill:L(e.skill)});
 const result=e.forced?formatNarrative(grammar.forced,{brutal:L('brutal'),yes:L('yes')}):L(e.hit?'yes':'no');
 return [skill,source&&characterName(source),cell,L('roll')+' '+e.die,result].filter(Boolean).join(' · ');
}
function technicalEvent(e){
 if(e.type==='timeout')return '⏳ '+teamName(e.color)+' · '+menu(11);
 if(repeated(e))return L('repeatLog');
 if(e.type==='end')return ['agreed','resigned'].includes(e.reason)?'':L(e.winner==='w'?'winW':e.winner==='b'?'winB':'draw');
 if(e.type==='blocked'){
  const positions=['inspire','brave'].includes(e.cause)?[e.at,e.guard].filter(isSquare).map(square):[];
  return [L('prevented'),e.cause!=='none'&&L(e.cause),...positions].filter(Boolean).join(' · ');
 }
 if(e.raw)return legacyMessage(e.raw);
 if(e.type==='roll')return rollEntry(e,e.source,isSquare(e.at)?square(e.at):'');
 if(e.type==='attempt')return [characterName(e.actor),L('attempt'),square(e.from)+' → '+square(e.to)].join(' · ');
 const key={fallback:'fallback',refusal:'refused',flight:'removed',occupied:'blocked',resume:'continueMove',cancel:'cancelMove',
  capture:'captured',defect:'converted',swift:'extra',offer:'surrender',revival:'returned',promotion:'promote'}[e.type];
 return key?L(key):'';
}
