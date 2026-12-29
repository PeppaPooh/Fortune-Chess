const INITIAL_EDITS=null;
// Keep the original storage key for in-place upgrades.
const storageKey='fortune-dialogue-v1';
let customBook={},readProblem=false;
const narrationDefaults=Object.fromEntries(Object.entries(narrativeLibrary).map(([code,data])=>[code,data.scenes]));
const collection=scenes=>({format:'fortune-narrative',version:2,scenes});
const objectMap=v=>v!==null&&typeof v==='object'&&!Array.isArray(v);
const placeholders=key=>narrativeDefinitions[key].slots.split(' ').filter(Boolean);
function validateTemplate(text,key,required){
 if(typeof text!=='string'||text.length>600||required&&!text.trim())return false;
 const allowed=placeholders(key);
 return !/[{}]/.test(text.replace(/{{|}}|\{(\w+)\}/g,(token,k)=>!k||allowed.includes(k)?'':token));
}
function validateBook(book){
 const check=value=>{if(!value)throw Error('Invalid narrative collection')};
 check(objectMap(book));
 const ids=new Set();
 for(const [code,scenes] of Object.entries(book)){
  check(Object.hasOwn(narrationDefaults,code)&&objectMap(scenes));
  for(const [key,rows] of Object.entries(scenes)){
   check(Object.hasOwn(narrationDefaults[code],key)&&Array.isArray(rows)&&rows.length&&rows.length<=100);
   const speech=!!narrativeDefinitions[key].cast;
   for(const row of rows){
    check(objectMap(row)&&Number.isInteger(row.weight)&&row.weight>=0&&row.weight<=100);
    check(typeof row.id==='string'&&/^[a-zA-Z0-9._-]{1,120}$/.test(row.id)&&!ids.has(row.id));
    ids.add(row.id);
    check(validateTemplate(row.narration,key,!speech));
    if(speech){
     check(validateTemplate(row.first,key,true)&&validateTemplate(row.second,key,true));
     if(Object.hasOwn(row,'closing'))check(validateTemplate(row.closing,key,false));
    }
    check(Object.keys(row).length===(speech?(Object.hasOwn(row,'closing')?6:5):3));
   }
  }
 }
 return book;
}
// Version 1 used literal braces outside its five recognized substitutions.
// Preserve those literals via escaped braces rather than evaluating expressions.
function legacyId(code,key,row,used){
 // v1 never had IDs. Derive the first ID once from the complete exchange,
 // independent of array order, and persist it unchanged on subsequent edits.
 let hash=2166136261;
 for(const ch of JSON.stringify([row.first,row.second,row.narration,row.closing,row.weight]))
  hash=Math.imul(hash^ch.codePointAt(0),16777619)>>>0;
 const base='v1.'+code+'.'+key+'.'+hash.toString(16);
 let id=base;
 for(let n=2;used.has(id);n++)id=base+'.'+n;
 used.add(id);
 return id;
}
function migrateDialogue(book){
 if(!objectMap(book))throw Error('Invalid legacy book');
 for(const [code,scenes] of Object.entries(book)){
  if(!Object.hasOwn(narrationDefaults,code)||!objectMap(scenes))throw Error('Language');
  for(const [key,rows] of Object.entries(scenes)){
   if(!Object.hasOwn(narrativeDefinitions,key)||!narrativeDefinitions[key].cast||!Array.isArray(rows))throw Error('Scene');
   const used=new Set();
   for(const row of rows){
    if(!objectMap(row)||Object.hasOwn(row,'id'))throw Error('Legacy row');
    row.id=legacyId(code,key,row,used);
    for(const field of ['first','second','narration','closing']){
     if(typeof row[field]==='string')row[field]=row[field].replace(/\{(?:first|second|from|to|peril)\}|[{}]/g,v=>v.length===1?v+v:v);
    }
   }
  }
 }
 return validateBook(book);
}
function parseCollection(data){
 const obj=JSON.parse(data);
 if(obj?.format==='fortune-dialogue'&&obj.version===1)return migrateDialogue(obj.scenes);
 if(obj?.format!=='fortune-narrative'||obj.version!==2)throw Error('Format');
 return validateBook(obj.scenes);
}
// Keep an invalid edition intact for re-export. Only that interval falls
// back to built-ins, so a damaged translation cannot block a valid board.
const rejectedBooks=new WeakSet();
function readEditions(raw){
 if(raw==null)return {};
 if(!objectMap(raw))throw Error('Editions');
 for(const [index,book] of Object.entries(raw)){
  if(!/^\d+$/.test(index)||!objectMap(book))throw Error('Index');
  try{
   const sample=Object.values(book).flatMap(s=>Object.values(s)).flat()[0];
   if(sample&&!Object.hasOwn(sample,'id'))raw[index]=migrateDialogue(structuredClone(book));
   else validateBook(book);
  }catch{
   rejectedBooks.add(book);
   console.warn('Invalid narrative edition at frame',index);
  }
 }
 return raw;
}
function stampEdition(g,index){
 const editions=g.editions??={};
 const previous=Object.values(editions).at(-1)??{};
 if(previous!==customBook&&JSON.stringify(previous)!==JSON.stringify(customBook))editions[index]=customBook;
}
function loadBook(){
 try{
  const raw=hosted?INITIAL_EDITS:localStorage.getItem(storageKey);
  if(raw!=null)customBook=parseCollection(raw);
 }catch{readProblem=true}
}
