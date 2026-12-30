'use strict';
const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs'),path=require('node:path');
const {HEAD,csv,queue,load,apply,validate,preview,exportRows}=require('./editorial.cjs');
const source=load(),id=source.library.en.scenes.defiance[0].id;
const record=o=>({Status:'Pending',Action:'REPLACE',Language:'en','Scene key':'defiance','Variant ID':id,...o});
const run=(state,...records)=>apply(state,queue(csv([HEAD,...records.map(r=>HEAD.map(h=>r[h]??''))])));
assert.equal(queue(csv([HEAD,HEAD.map(h=>h==='Narration'?'one,\n"two"':'')]))[0].Narration,'one,\n"two"');
assert.throws(()=>queue('Status,Action\nPending,ADD'));
const replaced=run(source,record({'First speaker':'New words','Narration':'[CLEAR]'}));
assert.equal(replaced.next.library.en.scenes.defiance[0].id,id);
assert.equal(replaced.next.library.en.scenes.defiance[0].first,'New words');
assert.equal(replaced.next.library.en.scenes.defiance[0].narration,'');
assert.equal(replaced.next.library.en.scenes.defiance[0].second,source.library.en.scenes.defiance[0].second);
for(const code of Object.keys(source.library).filter(c=>c!=='en'))assert.deepEqual(replaced.next.library[code],source.library[code]);
const add=record({Action:'ADD','Variant ID':'','First speaker':'First','Second speaker':'Second','Closing speaker':'End','Weight':'0'});
const added=run(source,add),newId=added.changes[0].id;
assert.equal(newId,run(source,add).changes[0].id);
assert.throws(()=>run(added.next,add),/already exists/);
const deleted=run(added.next,record({Action:'DELETE','Variant ID':newId}));
assert(deleted.next.retired.includes(newId));
assert.throws(()=>run(deleted.next,add),/retired/);
assert.throws(()=>run(source,record({'First speaker':'{invalid}'})));
assert.throws(()=>run(source,record({Weight:'101'})));
assert.throws(()=>run(source,record({'First speaker':'[CLEAR]'})));
assert.throws(()=>run(source,record({Action:'NEW_SCENE','Scene key':'new.unknown','Trigger condition':'new trigger'})));
assert.equal(run(source,record({Status:'Applied','First speaker':'ignored'})).changes.length,0);
assert.equal(exportRows(source,'en')[1][3],id);
assert(preview(source,'en','defiance',id)[0]);
const optional=structuredClone(source);
optional.defs.newScene={...source.defs.defiance,optional:true,description:'Test-only trigger'};
const introduced=run(optional,record({Action:'NEW_SCENE','Scene key':'newScene','Variant ID':'','Trigger condition':'Test-only trigger','Scene title':'New scene','First speaker':'One','Second speaker':'Two'})).next;
validate(introduced);assert(!introduced.library.zh.scenes.newScene);
const scope={narrativeLibrary:introduced.library,narrativeDefinitions:introduced.defs,lang:'zh',assert};
const local=name=>fs.readFileSync(path.join(__dirname,name),'utf8');
vm.runInNewContext(local('selector.js')+'\n'+local('conversations.js')+
 '\nassert.equal(narrativeSelector(1).select({},"newScene"),null);'+
 '\nconst voice=voices({entry:[],selector:narrativeSelector(1),book:{}});'+
 '\nassert.equal(voice.exchange("newScene",[{},null],[{},null]),false);assert.equal(voice.spoken,false);'+
 '\nlang="en";assert.equal(narrativeSelector(1).select({},"newScene").first,"One");',scope);
console.log('Editorial CSV, stable IDs, language isolation, optional scenes and validation passed.');
