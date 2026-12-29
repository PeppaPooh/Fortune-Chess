// Reconstruct one immutable prefix. The renderer never chooses text.
function chronicle(events,history,last,seed=0,editions={}){
 const selector=narrativeSelector(seed),allegiance=new Map(),entries=[];
 const plain=rows=>rows.map(technicalEvent).filter(Boolean).map(text=>({text,kind:'plain'}));
 let end=0,book={};
 for(let i=0;i<=last;i++){
  if(Object.hasOwn(editions,i))book=rejectedBooks.has(editions[i])?{}:editions[i];
  const frame=history[i],rows=events.slice(end,frame.end);
  end=frame.end;
  if(!rows.length)continue;
  const context=actionContext(frame,history[i-1],rows);
  const lines=context?directAction(context,selector,allegiance,book):plain(rows);
  if(lines.length)entries.push(lines);
 }
 if(end<events.length)entries.push(plain(events.slice(end)));
 return entries;
}
