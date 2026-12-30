#!/usr/bin/env node
'use strict';
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const crypto=require('node:crypto'),cp=require('node:child_process');
const HERE=__dirname,ROOT=path.dirname(HERE);
const CODES='en zh es fr de ru ja ko hi tl ar fa sw'.split(' ');
const HEAD=['Status','Action','Language','Scene key','Variant ID','Trigger condition','Scene title','First speaker','Second speaker','Narration','Closing speaker','Weight','Notes','Applied version'];
const TEXT={'First speaker':'first','Second speaker':'second','Narration':'narration','Closing speaker':'closing'};
const read=p=>JSON.parse(fs.readFileSync(p,'utf8'));
const localePath=c=>path.join(HERE,'locales',c+'.json');
const ledger=path.join(HERE,'retired-variant-ids.json');
const own=(o,k)=>Object.hasOwn(o,k);
function load(){return {defs:read(path.join(HERE,'definitions.json')),library:Object.fromEntries(CODES.map(c=>[c,read(localePath(c))])),retired:read(ledger)};}
function parseCSV(input){
 const s=input.replace(/^\uFEFF/,'');let row=[],rows=[],cell='',quoted=false,closed=false;
 const push=()=>{row.push(cell);cell='';closed=false;};
 for(let i=0;i<s.length;i++){
  const c=s[i];
  if(quoted){if(c==='"'){if(s[i+1]==='"'){cell+='"';i++;}else{quoted=false;closed=true;}}else cell+=c;continue;}
  if(c===','){push();continue;}
  if(c==='\r'||c==='\n'){if(c==='\r'&&s[i+1]==='\n')i++;push();rows.push(row);row=[];continue;}
  if(closed)throw Error('Unexpected text after closing CSV quote');
  if(c==='"'){if(cell)throw Error('Unexpected CSV quote');quoted=true;}else cell+=c;
 }
 if(quoted)throw Error('Unterminated CSV quote');
 if(cell||row.length||closed){push();rows.push(row);}
 return rows;
}
const csv=rows=>rows.map(r=>r.map(v=>'"'+String(v??'').replaceAll('"','""')+'"').join(',')).join('\r\n')+'\r\n';
function queue(input){
 const [header,...rows]=parseCSV(input);
 if(!header||new Set(header).size!==header.length||HEAD.some(h=>!header.includes(h)))throw Error('Invalid Updates CSV headers');
 return rows.map((row,i)=>{
  if(row.length>header.length)throw Error('Too many columns in record '+(i+2));
  return {...Object.fromEntries(header.map((h,j)=>[h,row[j]??''])),record:i+2};
 });
}
function validate({defs,library,retired}){
 const ids=new Set(retired);
 if(ids.size!==retired.length)throw Error('Duplicate retired ID');
 for(const [code,locale] of Object.entries(library)){
  for(const [key,rows] of Object.entries(locale.scenes)){
   if(!locale.titles[key]?.trim()||!Array.isArray(rows)||!rows.length||rows.length>100)throw Error('Invalid scene: '+code+'/'+key);
   for(const row of rows){
    if(!row.id?.startsWith(code+'.'+key+'.')||ids.has(row.id))throw Error('Duplicate, retired or invalid ID: '+row.id);
    ids.add(row.id);
   }
  }
  for(const [key,def] of Object.entries(defs)){
   if(['story.terms','story.blocked'].includes(key))continue;
   if(def.optional===true&&!own(locale.scenes,locale.aliases[key]||key))continue;
   if(!locale.scenes[locale.aliases[key]||key]?.length)throw Error('Missing required scene: '+code+'/'+key);
  }
  for(const target of Object.values(locale.aliases))if(!locale.scenes[target]?.length)throw Error('Missing alias target: '+code+'/'+target);
 }
 vm.runInNewContext(fs.readFileSync(path.join(HERE,'schema.js'),'utf8')+'\nvalidateBook(narrationDefaults);',{narrativeLibrary:library,narrativeDefinitions:defs});
}
function apply(state,records){
 const next=structuredClone(state),changes=[];validate(next);
 for(const q of records){
  try{
   const status=q.Status.trim();
   if(!status&&!HEAD.some(h=>q[h]?.trim()))continue;
   if(!['Pending','Applied','Rejected'].includes(status))throw Error('Invalid Status');
   if(status!=='Pending')continue;
   const action=q.Action.trim(),code=q.Language.trim(),key=q['Scene key'].trim(),requested=q['Variant ID'].trim();
   if(!['ADD','REPLACE','DELETE','NEW_SCENE'].includes(action)||!CODES.includes(code))throw Error('Invalid action or language');
   if(!own(next.defs,key))throw Error('Unknown scene: implement trigger first');
   const def=next.defs[key],locale=next.library[code];
   if(own(locale.aliases,key))throw Error('Use canonical scene '+locale.aliases[key]);
   let rows=locale.scenes[key];
   if(action==='NEW_SCENE'){
    if(def.optional!==true||!q['Trigger condition'].trim())throw Error('NEW_SCENE requires an implemented optional definition and trigger description');
    if(rows)throw Error('Scene already has content in this language; use ADD');
   }else if(!rows&&!(action==='ADD'&&def.optional===true))throw Error('No scene in this language');
   if(!['NEW_SCENE','ADD'].includes(action)&&!requested)throw Error('Variant ID required');
   if(q['Trigger condition'].trim()&&action!=='NEW_SCENE')throw Error('Trigger changes require a coding task');
   const title=q['Scene title'],oldTitle=locale.titles[key];
   if(title==='[CLEAR]')throw Error('Scene title cannot be cleared');
   if(action==='DELETE'){
    if(title||q.Weight||Object.keys(TEXT).some(k=>q[k]))throw Error('DELETE must not include text, title or weight');
    const index=rows.findIndex(r=>r.id===requested);
    if(index<0)throw Error('Variant ID not found');
    if(rows.length===1)throw Error('Cannot delete the final variant; mute with weight 0');
    const [before]=rows.splice(index,1);next.retired.push(before.id);
    changes.push({record:q.record,action,code,key,id:before.id,before,after:null});continue;
   }
   const replacing=action==='REPLACE',index=replacing?rows.findIndex(r=>r.id===requested):-1;
   if(replacing&&index<0)throw Error('Variant ID not found');
   const before=replacing?structuredClone(rows[index]):null;
   const row=replacing?structuredClone(before):{id:'',...(def.cast?{first:'',second:''}:{}),narration:'',weight:1};
   for(const [col,field] of Object.entries(TEXT)){
    const value=q[col];if(!value)continue;
    if(!def.cast&&field!=='narration')throw Error('Speech fields invalid for standalone narration');
    if(value==='[CLEAR]'){
     if(!def.cast||!['narration','closing'].includes(field))throw Error('Cannot clear required text');
     if(field==='closing')delete row.closing;else row.narration='';
    }else row[field]=value;
   }
   if(q.Weight.trim()){
    if(!/^(0|[1-9]\d?|100)$/.test(q.Weight.trim()))throw Error('Weight must be an integer 0–100');
    row.weight=Number(q.Weight.trim());
   }
   if(!replacing){
    const identity=JSON.stringify([code,key,row.first??'',row.second??'',row.narration,row.closing??'',row.weight]);
    row.id=requested||code+'.'+key+'.edit-'+crypto.createHash('sha256').update(identity).digest('hex').slice(0,16);
    if(!rows){rows=[];locale.scenes[key]=rows;}
    if(rows.some(r=>r.id===row.id))throw Error('Variant ID already exists; use REPLACE or assign a new ID');
    rows.push(row);
   }else rows[index]=row;
   if(title.trim())locale.titles[key]=title;
   if(!locale.titles[key]?.trim())throw Error('Scene title required for first translation');
   changes.push({record:q.record,action,code,key,id:row.id,before,after:structuredClone(row),...(oldTitle!==locale.titles[key]?{titleBefore:oldTitle,titleAfter:locale.titles[key]}:{})});
  }catch(error){throw Error('CSV record '+q.record+': '+error.message);}
 }
 validate(next);return {next,changes};
}
function preview(state,code,key,id){
 const {defs,library}=state,def=defs[key],rows=library[code]?.scenes[key];
 if(!def||!rows)throw Error('Unknown localized scene');
 const row=id?rows.find(r=>r.id===id):rows[0];if(!row)throw Error('Unknown variant ID');
 const samples={from:def.a||'e2',to:def.b||'e4',spot:def.b||'e4',kingSquare:'e8',rookFrom:'h1',rookTo:'f1',allySquare:'d2',guard:'d2',home:'a1',count:2,team:'White',winner:'White',landing:'',verdict:'White wins'};
 for(const k of def.slots.split(' ').filter(Boolean))if(!own(samples,k))samples[k]='['+k+']';
 return vm.runInNewContext(fs.readFileSync(path.join(HERE,'formatter.js'),'utf8')+
  '\n(def.cast?fillLines(row,characterName({color:def.cast[0][0],type:def.cast[0][1]},code),characterName({color:def.cast[1][0],type:def.cast[1][1]},code),def.a,def.b,code,false):[formatNarrative(row.narration,samples)])',
  {narrativeLibrary:library,narrativeDefinitions:defs,row,def,code,samples});
}
function exportRows(state,code){
 const locale=state.library[code];if(!locale)throw Error('Unknown language');
 const rows=[['Set','Scene / key','Variant','Variant ID','Scene title','First speaker','Second speaker','Narration / text','Closing speaker','Weight','Trigger','Trigger description','Slots','Source']];
 for(const [key,variants] of Object.entries(locale.scenes)){
  const d=state.defs[key];
  variants.forEach((r,i)=>rows.push([key.startsWith('story.')?'Chronicle':key.startsWith('brutal.')?'Brutal dialogue':'Dialogue',key,i+1,r.id,locale.titles[key],r.first,r.second,r.narration,r.closing,r.weight,d.trigger,d.description||'',d.slots,'narrativeLibrary.'+code+'.scenes']));
 }
 for(const [key,title] of Object.entries(locale.titles))if(!own(locale.scenes,key))rows.push(['Title',key,'','',title,'','','','','','',state.defs[key]?.description||'','','narrativeLibrary.'+code+'.titles']);
 function flatten(obj,prefix,set){
  for(const [k,v] of Object.entries(obj)){const key=prefix?prefix+'.'+k:k;
   if(v!==null&&typeof v==='object')flatten(v,key,set);
   else rows.push([set,key,'','','','','',typeof v==='string'?v:JSON.stringify(v),'','','','','','narrativeLibrary.'+code+'.'+set.toLowerCase()]);
  }
 }
 for(const k of ['grammar','aliases','motifs'])flatten(locale[k],'',k[0].toUpperCase()+k.slice(1));
 return rows;
}
function commitFiles(state,result){
 const files=new Map();
 for(const code of new Set(result.changes.map(c=>c.code)))files.set(localePath(code),JSON.stringify(result.next.library[code],null,1)+'\n');
 if(JSON.stringify(state.retired)!==JSON.stringify(result.next.retired))files.set(ledger,JSON.stringify(result.next.retired,null,1)+'\n');
 const backups=new Map([...files.keys(),path.join(ROOT,'fortune-chess.html'),path.join(ROOT,'dialogue-defaults.json')].map(p=>[p,fs.existsSync(p)?fs.readFileSync(p):null]));
 try{
  for(const [p,content] of files)fs.writeFileSync(p,content);
  cp.execFileSync(process.execPath,[path.join(HERE,'build.cjs')],{stdio:'inherit'});
  cp.execFileSync(process.execPath,[path.join(HERE,'build.cjs'),'--check'],{stdio:'inherit'});
 }catch(error){for(const [p,data] of backups){if(data===null)fs.rmSync(p,{force:true});else fs.writeFileSync(p,data);}throw error;}
}
function main(args){
 const [command,file,...rest]=args,state=load();
 if(command==='validate'){validate(state);console.log('Narrative source valid');return;}
 if(command==='export'){if(!file)throw Error('Specify output directory');validate(state);fs.mkdirSync(file,{recursive:true});for(const code of CODES)fs.writeFileSync(path.join(file,code+'.csv'),csv(exportRows(state,code)));return;}
 if(command==='preview'){console.log(preview(state,file,rest[0],rest[1]).join('\n'));return;}
 if(command==='import'||command==='diff'){
  if(!file||rest.some(x=>x!=='--apply')||command==='diff'&&rest.length)throw Error('Usage: import updates.csv [--apply] or diff updates.csv');
  const result=apply(state,queue(fs.readFileSync(file,'utf8')));
  console.log(JSON.stringify(result.changes,null,2));
  if(command==='import'&&rest.includes('--apply')&&result.changes.length)commitFiles(state,result);
  else console.error('Dry run: no source files changed');
  return;
 }
 throw Error('Commands: export DIR | validate | preview LANG SCENE [ID] | diff CSV | import CSV [--apply]');
}
if(require.main===module){try{main(process.argv.slice(2));}catch(e){console.error(e.message);process.exitCode=1;}}
module.exports={HEAD,parseCSV,csv,queue,load,validate,apply,preview,exportRows};
