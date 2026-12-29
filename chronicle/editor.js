function wireEditor(){
 const dialog=$('editor'),button=$('workshop');
 const ed=id=>$('ed'+id);
 let code,key,index,draft,dirty,saving,focusField,cast;
 const tr=(en,zh)=>code==='zh'?zh:en;
 const text=k=>locales[code][k];
 const copy=object=>JSON.parse(JSON.stringify(object));
 const rows=()=>draft[code][key], current=()=>rows()[index];
 const fields={A:'first',B:'second',N:'narration',C:'closing'};
 const scene=()=>narrativeDefinitions[key];
 const dialogue=()=>!!scene().cast;
 const title=id=>narrativeLibrary[code].titles[id]||id;
 const piece=id=>({color:id[0],type:id[1]});
 function msg(s,error=false){ed('Msg').textContent=s;ed('Msg').dataset.error=String(error)}
 function change(){dirty=true;msg(tr('Unsaved changes','尚未保存'))}
 function idle(){msg(readProblem?tr('Stored Chronicle edits could not be loaded.','无法读取已保存的战报修改。'):tr('Changes apply from the next action.','保存后从下一次行动起生效。'),readProblem)}
 function expand(book){
  const out=copy(narrationDefaults);
  for(const c of Object.keys(narrationDefaults))Object.assign(out[c],copy(book[c]||{}));
  return out;
 }
 function edits(){
  validateBook(draft);
  const out={};
  for(const c of Object.keys(narrationDefaults))for(const s of Object.keys(narrationDefaults[c])){
   if(JSON.stringify(draft[c][s])!==JSON.stringify(narrationDefaults[c][s]))(out[c]??={})[s]=copy(draft[c][s]);
  }
  return out;
 }
 const name=id=>characterName(piece(id),code);
 const label=i=>speakerName(piece(cast[i]),scene().roles[i],code);
 function sample(){
  const loc=locales[code],actor=piece(cast[0]),target=piece(cast[1]);
  const slots=narrativeSlots({actor,target,start:'b8',dest:'b2',spot:'b2',king:piece('wk'),kingSquare:'a1',mate:true},
   {ally:name('br'),allySquare:'a8',rook:loc.rook,rookFrom:'h8',rookTo:'f8',guard:'a1',home:'e2',winner:loc.black,
    team:loc.black,verdict:loc.winB,reason:loc.brave,terms:loc.surrender+' × 2',count:2,
    piece:loc.queen,gift:loc.brave,landing:'',victor:name(cast[0])},code);
  return formatNarrative(current().narration,slots);
 }
 function preview(){
  const box=ed('Preview');box.replaceChildren();
  const lines=[];
  if(dialogue()){
   const [a,b,n,c]=fillLines(current(),...cast.map(name),scene().a,scene().b,code,true);
   lines.push([label(0),a],[label(1),b]);
   lines.splice(key==='flinch'?0:1,0,['',n]);
   if(c)lines.push([label(0),c]);
  }else lines.push(['',sample()]);
  for(const [who,words] of lines){
   if(!words&&!who)continue;
   const p=document.createElement('p');
   if(who){const s=document.createElement('strong');s.textContent=who;p.append(s)}
   else p.className='stage';
   p.append(words||'…');box.append(p);
  }
  const total=rows().reduce((sum,r)=>sum+r.weight,0);
  ed('Share').textContent=current().weight+' / '+total+' · '+(total?+(100*current().weight/total).toFixed(1)+'%':'—');
  ed('Odds').textContent=total?tr('Zero mutes this version. Equal weights avoid consecutive repeats.','权重为零时不出现。权重相等时避免连续重复。'):tr('All versions muted. This scene will be skipped.','所有版本权重均为零，将跳过此场景。');
 }
 function list(){
  const query=ed('Query').value.trim().toLowerCase(),filter=ed('Skill').value;
  const nav=ed('List');nav.replaceChildren();
  for(const id of Object.keys(draft[code])){
   const s=narrativeDefinitions[id];
   if(filter&&!s.skills?.includes(filter))continue;
   const results=[id,title(id),...(s.skills||[]).map(text),...draft[code][id].flatMap(x=>[x.first,x.second,x.narration,x.closing??""])];
   if(query&&!results.join(' ').toLowerCase().includes(query))continue;
   const b=document.createElement('button'),n=document.createElement('span');
   b.type='button';b.dataset.scene=id;b.setAttribute('aria-pressed',id===key);n.textContent=draft[code][id].length;
   b.append(title(id),n);b.onclick=()=>{key=id;index=0;showScene()};
   nav.append(b);
  }
  if(!nav.children.length)nav.textContent=tr('No matching scenes','没有匹配的场景');
 }
 function variant(){
  ed('Variant').replaceChildren();
  rows().forEach((r,i)=>ed('Variant').add(new Option(tr('Version ','版本 ')+(i+1)+' / '+rows().length,i)));
  ed('Variant').value=String(index);
  ed('Delete').disabled=rows().length===1;
  ed('Add').disabled=rows().length>=100;
  for(const [id,k] of Object.entries(fields))ed(id).value=current()[k]??'';
  ed('Weight').value=current().weight;focusField=ed(dialogue()?'A':'N');
  preview();
 }
 function insertKeys(){
  ed('Keys').replaceChildren();
  for(const token of placeholders(key)){
   const b=document.createElement('button');b.textContent='{'+token+'}';
   b.onclick=()=>{
    if(focusField.value.length+b.textContent.length>600)return;
    focusField.setRangeText(b.textContent,focusField.selectionStart,focusField.selectionEnd,'end');
    focusField.oninput();focusField.focus();
   };
   ed('Keys').append(b);
  }
 }
 function showScene(){
  ed('LabelN').textContent=key==='flinch'?tr('Opening narration · optional','开场旁白 · 可选'):tr('Narration between lines · optional','中间旁白 · 可选');
  if(!dialogue())ed('LabelN').textContent=tr('Narration','旁白');
  for(const field of ['A','B','C'])ed(field).parentElement.hidden=!dialogue();
  list();cast=[...(scene().cast||['bq','wp'])];
  ed('Scene').textContent=title(key);
  ed('Tags').textContent=(scene().skills||[]).map(text).join(' · ');
  insertKeys();
  for(const [i,what] of ['First','Second'].entries()){
   const select=ed(what);select.replaceChildren();
   for(const team of ['w','b'])for(const t of 'kqrbnp')select.add(new Option(name(team+t),team+t));
   select.value=cast[i];select.onchange=()=>{cast[i]=select.value;preview()};
  }
  variant();
 }
 function localize(){
  ed('Info').title=tr('first and second are the speakers. from and to are the move squares.','first 和 second 为双方棋子，from 和 to 为起止格。');
  dialog.lang=code;
  for(const id of ['A','B','C','N','Preview','List','Scene','Query','First','Second'])ed(id).dir=['ar','fa'].includes(code)?'rtl':'ltr';
  ed('Lang').value=code;
  for(const [id,en,zh] of [
   ['Title','Chronicle editor','战报编辑器'],['Add','+ Add','＋ 新增'],['Delete','Delete','删除'],
   ['LabelA','Opening line','先手台词'],['LabelC','First speaker’s last word · optional','第一位棋子追加台词 · 可选'],['LabelB','Reply','回应台词'],
   ['WeightLabel','Weight','权重'],['PreviewTitle','Live preview','即时预览'],['Import','Import','导入'],['Export','Export','导出'],
   ['Save','Save changes','保存修改'],['Reset','Restore scene defaults','恢复此场景默认内容'],
   ['Info','Insert a placeholder. Preview pieces only affect this sample.','点击标签插入占位符。实战时自动使用当时的棋子。']
  ])ed(id).textContent=tr(en,zh);
  for(const [id,en,zh] of [['Variant','Version','版本'],['Close','Close','关闭'],['Skill','Skill','技能'],['First','First speaker','第一位棋子'],['Second','Second speaker','第二位棋子'],['Query','Search scenes','搜索场景']])ed(id).setAttribute('aria-label',tr(en,zh));
  ed('Query').value='';ed('Query').placeholder=tr('Search scenes or lines','搜索场景或台词');
  ed('Skill').replaceChildren();ed('Skill').add(new Option(tr('All skills','全部技能'),''));
  for(const k of [...Object.keys(RULES),'promote'])ed('Skill').add(new Option(text(k),k));
  if(!dirty)idle();else change();
  showScene();
 }
 function valid(){
  for(const c of Object.keys(narrationDefaults))for(const [s,options] of Object.entries(draft[c])){
   const i=options.findIndex(row=>{
    try{validateBook({[c]:{[s]:[row]}});return false}catch{return true}
   });
   if(i!==-1){
    code=c;key=s;index=i;localize();
    focusField.focus();
    msg(tr('Check the required text, weight and available placeholders.','请检查必填文字、权重及可用占位符。'),true);
    return false;
   }
  }
  return true;
 }
 button.onclick=()=>{
  if(busy||queued)return;
  code=lang;key='royal';index=0;dirty=false;saving=false;draft=expand(customBook);
  localize();dialog.showModal();ed('Query').focus();
 };
 ed('Lang').onchange=()=>{code=ed('Lang').value;if(!draft[code][key])key=narrativeLibrary[code].aliases[key]||'royal';index=0;localize()};
 ed('Skill').onchange=list;ed('Query').oninput=list;
 ed('Variant').onchange=()=>{index=Number(ed('Variant').value);variant()};
 ed('Add').onclick=()=>{
  rows().push({id:'custom.'+newMatchId(),...(dialogue()?{first:'',second:''}:{}),narration:'',weight:1});
  index=rows().length-1;change();list();variant();focusField.focus()
 };
 ed('Delete').onclick=()=>{
  if(rows().length<2||!confirm(tr('Delete this version?','删除这个版本？')))return;
  rows().splice(index,1);index=Math.min(index,rows().length-1);change();list();variant()
 };
 ed('Reset').onclick=()=>{
  if(!confirm(tr('Restore this scene in this language?','恢复当前语言下此场景的默认台词？')))return;
  draft[code][key]=copy(narrationDefaults[code][key]);index=0;change();showScene()
 };
 for(const [id,k] of Object.entries(fields)){
  ed(id).onfocus=()=>focusField=ed(id);
  ed(id).oninput=()=>{if(k==='closing'&&!ed(id).value)delete current()[k];else current()[k]=ed(id).value;change();preview();if(ed('Query').value)list()};
 }
 ed('Weight').oninput=()=>{current().weight=Number(ed('Weight').value);change();preview()};
 ed('Export').onclick=()=>{
  if(!valid())return;
  const a=document.createElement('a'),file=new Blob([JSON.stringify(collection(draft))],{type:'application/json'});
  if(file.size>4000000){msg(tr('Collection exceeds 4 MB.','对白文件超过 4 MB。'),true);return}
  a.href=URL.createObjectURL(file);
  a.download='fortune-narrative.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000);
  msg(tr('Exported all languages.','已导出所有语言的内容。'))
 };
 ed('Import').onclick=()=>ed('File').click();
 ed('File').onchange=async()=>{
  const file=ed('File').files[0];ed('File').value='';
  if(!file)return;
  const original=draft;
  try{
   if(file.size>4000000)throw Error();
   const incoming=parseCollection(await file.text());
   if(!dialog.open||draft!==original||saving)return;
   if(!confirm(tr('Replace the editor draft with this collection? Save to use it in play.','用导入内容替换当前草稿？保存后才会用于对局。')))return;
   draft=expand(incoming);index=0;change();showScene();msg(tr('Imported. Save to apply.','已导入，保存后生效。'))
  }catch{msg(tr('Invalid narrative file. Your draft is intact.','文件格式有误，保留原草稿。'),true)}
 };
 ed('Save').onclick=async()=>{
  if(saving||!valid())return;
  if(readProblem&&!confirm(tr('Replace the unreadable narrative file?','覆盖未能读取的对白文件？')))return;
  saving=true;dialog.querySelector('.edBox').inert=true;
  try{
   const book=edits(),raw=JSON.stringify(collection(book));
   if(new Blob([raw]).size>4000000)throw Error();
   if(hosted){
    const response=await fetch('/dialogue',{method:'POST',headers:{'Content-Type':'application/json'},body:raw});
    if(!response.ok||!(await response.json()).saved)throw Error();
   }else localStorage.setItem(storageKey,raw);
   customBook=book;dirty=readProblem=false;
   msg(tr('Saved. New lines take effect on the next action.','已保存。下一次行动起生效。'));
  }catch{msg(tr('Save failed. Export a copy to keep your draft.','保存失败，请导出草稿备份。'),true)}
  finally{saving=false;dialog.querySelector('.edBox').inert=false}
 };
 const close=()=>{if(!saving&&(!dirty||confirm(tr('Discard unsaved changes?','放弃未保存的修改？'))))dialog.close()};
 ed('Close').onclick=close;dialog.oncancel=e=>{e.preventDefault();close()};
}
