// Each motif owns its stream. No engine RNG, wall clock or global state.
function narrativeSelector(seed){
 const phrases=new Map();
 function pick(key,choices){
  let state=phrases.get(key);
  if(!state){
   let hash=seed;
   for(const ch of key)hash=Math.imul(hash^ch.charCodeAt(0),16777619)>>>0;
   state={hash,last:-1};
   phrases.set(key,state);
  }
  state.hash=(Math.imul(state.hash,1664525)+1013904223)>>>0;
  if(choices.some(x=>x.weight!==choices[0].weight)){
   let r=state.hash/4294967296*choices.reduce((sum,x)=>sum+x.weight,0);
   return choices.find(x=>(r-=x.weight)<0)??choices.at(-1);
  }
  const size=choices.length;
  if(state.last>=size)state.last=-1;
  const draw=n=>Math.floor(state.hash/4294967296*n);
  state.last=state.last<0?(seed?draw(size):0):(state.last+1+draw(size-1))%size;
  return choices[state.last];
 }
 function select(book,key,filter=()=>true){
  const locale=narrativeLibrary[lang];
  const scene=locale.aliases[key]||key;
  const rows=book[lang]?.[scene]??locale.scenes[scene]??
   (narrativeDefinitions[key]?.optional?undefined:narrativeLibrary.en.scenes[key]);
  const options=rows?.filter(row=>row.weight&&filter(row));
  if(!options?.length)return null;
  const motif=scene.startsWith('story.')?scene.slice(6):scene.startsWith('brutal.')?scene.replace('.','-'):'voices-'+scene;
  return pick(locale.motifs[motif]??motif,options);
 }
 return {select,execution:()=>pick('mercy-denied',['plea','execution'])==='execution'};
}
