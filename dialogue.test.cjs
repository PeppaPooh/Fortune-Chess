const fs=require('node:fs'),assert=require('node:assert/strict');
const {runGame}=require('./game-test.cjs');
require('node:child_process').execFileSync(process.execPath,[require.resolve('./chronicle/build.cjs'),'--check']);
require('./chronicle/baseline.cjs');
require('./chronicle/editorial.test.cjs');
const t=runGame('({narrationDefaults,narrativeDefinitions,locales,validateBook,parseCollection,fillLines,readEditions,formatNarrative})');
const file=fs.readFileSync(__dirname+'/dialogue-defaults.json','utf8');
assert.equal(JSON.stringify(t.parseCollection(file)),JSON.stringify(t.narrationDefaults));
assert.equal(t.locales.en.logTitle,'Battle chronicle');
assert.equal(t.locales.en.fear,'Dread of Death');
assert.equal(Object.keys(t.locales).length,13);
// Freeze the migrated text, IDs, blank fields, order and weights, even for
// passages not reached in the eight replay fixtures.
const migration=require('./chronicle/content-baseline.json');
for(const code of Object.keys(t.locales)){
 const scenes=t.narrationDefaults[code];
 const hash=require('node:crypto').createHash('sha256').update(JSON.stringify(scenes)).digest('hex');
 assert.equal(hash,migration[code],code+' content changed');
 for(const [key,rows] of Object.entries(scenes)){
  const def=t.narrativeDefinitions[key];
  for(const r of rows){
   const values=def.cast?t.fillLines(r,'Attacker','Defender',def.a,def.b,code,false):
    [t.formatNarrative(r.narration,Object.fromEntries(def.slots.split(' ').map(k=>[k,'sample'])))];
   assert(!/[{}]|undefined/.test(values.join('')),code+'/'+key);
   assert(code!=='en'||!/[一-龥]/.test(values.join('')));
  }
 }
}
const legacy={first:'{first}: {literal}',second:'b',narration:'',weight:1};
const v1=rows=>t.parseCollection(JSON.stringify({format:'fortune-dialogue',version:1,scenes:{en:{royal:rows}}})).en.royal;
const pair=v1([legacy,legacy]);
assert.notEqual(pair[0].id,pair[1].id);
assert.equal(t.fillLines(pair[0],'King','Queen','a1','b2','en',false)[0],'King: {literal}');
assert.equal(t.readEditions({4:{en:{royal:[{...legacy}]}}})[4].en.royal[0].id,pair[0].id);
for(const closing of [null,false,{},'x'.repeat(601)])assert.throws(()=>v1([{...legacy,closing}]));
assert.throws(()=>t.readEditions({bad:{}}));
assert.throws(()=>t.parseCollection('{"format":"fortune-dialogue","version":1,"scenes":{"en":{"unknown":[]}}}'));
const row={id:'sample',weight:1,narration:'{actor} {from} {to}'};
const book=rows=>({en:{'story.march':rows}});
for(const bad of [[],[row,row],...[{id:''},{id:null},{weight:-1},{weight:101},{weight:0.1},{first:'a'},
 ...['','{first}','{toString}','{actor.name}','{to','x'.repeat(601)].map(narration=>({narration}))].map(change=>[{...row,...change}])]){
 assert.throws(()=>t.validateBook(book(bad)));
}
runGame(`
lang='en';
const make=(narration,weight=1)=>({narration,weight,id:narration});
const book=(...rows)=>({en:{'story.march':rows}});
function draws(rows){
 const s=narrativeSelector(153);
 return Array.from({length:2048},()=>s.select(rows,'story.march')?.id);
}
const equal=draws(book(make('a'),make('b'),make('c')));
assert(equal.every((id,i)=>id&&id!==equal[i-1]));
const weights=book(make('a',0),make('b'),make('c',3));
const weighted=draws(weights);
assert.deepEqual(weighted,draws(weights));
assert(!weighted.includes('a'));
const c=weighted.filter(id=>id==='c').length;
assert(c>1400&&c<1650);
assert(!draws(book(make('off',0))).some(Boolean));
assert.equal(narrativeSelector(1).select({},'unknown'),null);
configure();$('confirm').onclick();$('confirm').onclick();
customBook=book(make('First'));assert(game.command(52,36));
customBook=book(make('Second'));assert(game.command(12,28));
const saved=decode(JSON.parse(JSON.stringify(record())));
function stories(r){return chronicle(r.events,r.frames,2,r.storySeed,r.editions).flat().filter(l=>l.kind==='story').map(l=>l.text)}
assert.equal(stories(saved).join(),'First,Second');
assert.equal(stories(saved).join(),'First,Second');
const damaged=structuredClone(saved);
damaged.editions[1].en['story.march'][0].narration='{unknown}';
const recovered=decode(damaged);
assert.equal(stories(recovered)[1],'Second');
assert(!stories(recovered)[0].includes('{'));
assert.equal(recovered.editions[1].en['story.march'][0].narration,'{unknown}');
assert(saved.events.every(validEvent));
assert(!validEvent({type:'attempt',from:52,to:36}));
assert(!validEvent({type:'roll',die:7,skill:'fear',hit:false}));
assert.equal(saved.events.map(e=>e.type).join(),'attempt,move,attempt,move');
assert.equal(saved.events[0].actor.id,saved.board[36].id);
const older=decode({...structuredClone(saved),version:4,events:['白兵 尝试 e2 → e4','','黑兵 尝试 e7 → e5','']});
assert.equal(older.events[0].type,'legacy');
assert(chronicle(older.events,older.frames,2).flat()[0].text.includes('e2'));
for(lang of ['ar','fa','en']){
 render();
 assert.equal($('log').dir,lang==='en'?'ltr':'rtl');
}
`);
console.log('Narrative collections, editions, deterministic weights, inputs and RTL passed.');
