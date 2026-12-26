// Shared Node harness. Exercise the same inline script shipped to browsers.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
function gameScript(html=fs.readFileSync(__dirname+'/fortune-chess.html','utf8')){
 const scripts=[...html.matchAll(/<script\b[^>]*>([\s\S]*?)<\/script\s*>/gi)]
  .map(match=>match[1]).filter(code=>/\bclass\s+Engine\b/.test(code));
 assert.equal(scripts.length,1,'expected one inline game script');
 return scripts[0];
}
function element(){
 return {
  children:[],hidden:false,attributes:{},add(){},remove(){},
  append(...items){this.children.push(...items)},
  replaceChildren(...items){this.children=items},
  getAttribute(name){return this.attributes[name]},
  setAttribute(name,value){this.attributes[name]=value},
  showModal(){this.open=true},close(){this.open=false}
 };
}
function context(overrides={}){
 const elements=new Map();
 return vm.createContext({
  document:{
   getElementById(id){if(!elements.has(id))elements.set(id,element());return elements.get(id)},
   createElement:element
  },
  location:{protocol:'http:'},Option:class{},structuredClone,AbortSignal,
  setTimeout(){},clearTimeout(){},confirm:()=>true,
  crypto:require('node:crypto').webcrypto,assert,console,...overrides
 });
}
function runGame(code,overrides){
 return vm.runInContext(gameScript()+'\n'+code,context(overrides),{filename:'fortune-chess.html'});
}
module.exports={gameScript,context,element,runGame};
