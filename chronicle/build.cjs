// Update the shared source first, then regenerate the offline download.
const fs=require('node:fs'),path=require('node:path');
const root=path.dirname(__dirname);
const read=name=>fs.readFileSync(path.join(__dirname,name),'utf8').replaceAll('\r\n','\n');
const defs=JSON.parse(read('definitions.json'));
const codes='en zh es fr de ru ja ko hi tl ar fa sw'.split(' ');
const library=Object.fromEntries(codes.map(code=>[code,JSON.parse(read('locales/'+code+'.json'))]));
function check(condition,where){if(!condition)throw Error('Invalid narrative source: '+where)}
const ids=new Set();
for(const [code,locale] of Object.entries(library)){
 const {scenes,aliases,titles,grammar}=locale;
 check(locale.locale===code&&locale.version===2&&grammar.peril.length===2&&Object.keys(grammar.names).length===12,code);
 for(const [key,def] of Object.entries(defs)){
  check(def.group&&def.trigger&&typeof def.slots==='string',key);
  if(['story.terms','story.blocked'].includes(key))continue; // shared translations
  check(scenes[aliases[key]||key]?.length,code+'/'+key);
 }
 for(const key of ['story.epCheck','story.crownCheck',...Object.keys(aliases)])
  check(scenes[aliases[key]]?.length,code+'/'+key+' alias');
 for(const [key,rows] of Object.entries(scenes)){
  check(titles[key],code+'/'+key+' title');
  check(Object.hasOwn(defs,key)&&rows.length,code+'/'+key);
  for(const row of rows){
   check(row.id?.startsWith(code+'.'+key+'.')&&!ids.has(row.id),code+'/'+key+' duplicate ID');
   ids.add(row.id);
  }
 }
}
// Use the game's own validation for row shape, placeholders and weights.
require('node:vm').runInNewContext(read('schema.js')+'\nvalidateBook(narrationDefaults);',
 {narrativeLibrary:library,narrativeDefinitions:defs});
const literal=data=>JSON.stringify(data,null,1).replaceAll('<','\\u003c');
const modules=names=>names.split(' ').map(name=>'// chronicle/'+name+'.js\n'+read(name+'.js').trimEnd()).join('\n\n');
const bundles={
 events:modules('events'),
 library:'const narrativeDefinitions='+literal(defs)+';\nconst narrativeLibrary='+literal(library)+';\n'+
  modules('schema formatter selector context conversations director index renderer'),
 editor:modules('editor')
};
function output(name,text){
 const dest=path.join(root,name);
 if(process.argv.includes('--check'))check(read('../'+name)===text,name+' is stale. Run node chronicle/build.cjs');
 else fs.writeFileSync(dest,text);
}
let html=read('../game.html');
for(const [name,body] of Object.entries(bundles)){
 const start='// @chronicle:'+name+'\n',end='// @end:'+name;
 const a=html.indexOf(start),b=html.indexOf(end,a);
 check(a>=0&&b>a&&!/<\/script/i.test(body),name);
 html=html.slice(0,a+start.length)+body+'\n'+html.slice(b);
}
output('game.html',html);
const scenes=Object.fromEntries(codes.map(code=>[code,library[code].scenes]));
const slots=Object.fromEntries(Object.entries(defs).map(([k,v])=>[k,v.slots]));
output('dialogue-defaults.json',JSON.stringify({format:'fortune-narrative',version:2,scenes,slots},null,1)+'\n');
const python=process.env.PYTHON||(process.platform==='win32'?'python':'python3');
require('node:child_process').execFileSync(python,[path.join(root,'build_assets.py'),
 ...(process.argv.includes('--check')?['--check']:[])],{stdio:'inherit'});
