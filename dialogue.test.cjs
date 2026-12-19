const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict');
const source=fs.readFileSync(__dirname+'/fortune-chess.html','utf8').split('<script>')[1].split('let game=new Engine()')[0];
const t=vm.runInNewContext(source+';({DIALOGUE,SCENES,locales,validateBook,parseCollection,fillLines,readEditions})',{structuredClone});
const file=fs.readFileSync(__dirname+'/dialogue-defaults.json','utf8');
assert.equal(JSON.stringify(t.parseCollection(file)),JSON.stringify(t.DIALOGUE));
assert.equal(Object.keys(t.SCENES).length,24);
assert.equal(t.locales.en.logTitle,'Battle chronicle');
assert.equal(t.locales.en.fear,'Dread of Death');
assert.equal(Object.keys(t.locales).length,13);
for(const code of Object.keys(t.locales)){
 let count=0;
 for(const [key,scene] of Object.entries(t.SCENES)){
  const rows=t.DIALOGUE[code][key];
  assert(scene[code]&&rows.length>1,key+' '+code);
  for(const r of rows){
   const vals=t.fillLines(r,'Attacker','Defender',scene.a,scene.b,code,false);
   assert(!/[{}]|undefined/.test(vals.join('')));
   assert(code!=='en'||!/[一-龥]/.test(vals.join('')));
   count++;
  }
 }
 assert.equal(count,['en','zh'].includes(code)?57:49);
}
assert.throws(()=>t.parseCollection('{"format":"fortune-dialogue","version":1,"scenes":{"en":{"unknown":[]}}}'));
assert.throws(()=>t.validateBook({en:{royal:[{first:'a',second:'b',narration:'',weight:-1}]}}));
for(const closing of [null, false, {}, 'x'.repeat(601)]){
 assert.throws(()=>t.validateBook({en:{plea:[{first:'a',second:'b',narration:'',weight:1,closing}]}}));
}
assert.throws(()=>t.readEditions({bad:{}}));
console.log('Dialogue defaults, placeholders and input validation passed.');
