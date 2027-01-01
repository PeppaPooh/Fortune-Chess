"""Check menus, gameplay, keyboard focus and saved Swift responses in real Chrome."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

# Let the load event wait for actual images outside the virtual-clock tests.
graphics = """
<script>
try {
 const assertImage=(ok,message)=>{if(!ok)throw Error(message)};
 assertImage(location.protocol==='file:'&&!$('bonkArt').hasAttribute('src'),'offline and deferred BONK');
 showBonk({role:'guest'},{id:1,color:'b'});
 assertImage(!$('bonk').hidden && $('bonkArt').src===GRAPHICS['artwork.bonk'],'BONK');
 const artwork=Object.entries(GRAPHICS).map(([key,src])=>{
  assertImage(src.startsWith('data:image/'),key+' external image');
  const image=new Image();image.src=src;return [key,image];
 });
 window.addEventListener('load',()=>{
  try {
   const canvas=document.createElement('canvas'),ctx=canvas.getContext('2d');
   for(const [key,image] of [...artwork,['cover',$('cover')],['bonk',$('bonkArt')]]){
    assertImage(image.complete && image.naturalWidth && image.naturalHeight,key+' unavailable');
    ctx.drawImage(image,0,0,1,1);
   }
   document.title='PASS';
  }catch(e){document.title='FAIL '+e.message}
 });
}catch(e){document.title='FAIL '+e.message}
</script>
"""

script = """
<script>
(async()=>{
 const check=(condition,message)=>{if(!condition)throw Error(message)};
 applyLanguage('en');
 $('rulesBtn').click();
 const icons=[...$('ruletext').querySelectorAll('.wood')];
 check(icons.length===Object.keys(RULES).length,'rule icons');
 for(const image of icons){
  const rect=image.getBoundingClientRect();
  check(rect.width>0&&Math.abs(rect.width-rect.height)<1,'square rule icon');
  check(getComputedStyle(image).backgroundImage.includes('data:image/'),'embedded rule icon');
 }
 $('closeRules').click();
 // Exercise overlapping batches with Chrome's virtual clock and real buttons.
 const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
 const visible=()=>[...$('earnedNotice').querySelectorAll('.awardNotice:not([hidden])')];
 const titles=()=>visible().map(card=>card.querySelector('b').textContent).join('|');
 const expected=(...numbers)=>numbers.map(n=>medalText[lang][medalId(n)][0]).join('|');
 announceAwards([medalId(1)]);
 await wait(1000);
 announceAwards([2,3,4,5].map(medalId));
 check(titles()===expected(1,2,3),'overlapping unlocks in order: '+titles());
 check(visible().every(card=>card.getBoundingClientRect().right<=innerWidth),'notice overflow');
 check(visible().every(card=>card.matches('.awardCard')&&card.querySelector('.awardIcon svg')),'shared notification cards');
 check(visible()[0].querySelector('p').textContent===medalText.en[medalId(1)][1],'notice description');
 const dismiss=visible()[1].querySelector('button');
 check(dismiss.getAttribute('aria-label').includes(L('close')),'accessible close');
 dismiss.click();
 check(titles()===expected(1,3,4),'dismiss only one, advance queue');
 await wait(8900);
 check(titles()===expected(1,3,4),'early timeout');
 await wait(200);
 check(titles()===expected(3,4,5),'independent expiry and promotion');
 await wait(1000);
 check(titles()===expected(5),'queued card gets its own timer');
 $('settings').click();
 await wait(10100);
 check(!visible().length,'pause while modal covers notifications');
 applyLanguage('zh');$('closeSettings').click();
 await wait(8800);
 check(titles()===expected(5),'resume and translate pending notification');
 await wait(300);
 check(!$('earnedNotice').children.length,'all notices expired');
 applyLanguage('en');
 check($('home').offsetWidth&&!$('modeScreen').offsetWidth,'main menu');
 check($('homeTitle').textContent==='Fortune Chess','title');
 check($('quitHome').offsetWidth && $('quitHome').textContent==='Quit','home quit');
 check($('rulesBtn').offsetWidth&&$('settings').offsetWidth,'header controls');
 check(document.documentElement.scrollWidth<=innerWidth,'home overflow');
 check(!document.getElementById('editVoices'),'editor shortcut in chronicle');
 $('settings').click();
 check($('settingsDialog').open&&$('boardArrows').checked,'default square navigation');
 for(const code of Object.keys(locales)){
  [...$('languageGrid').children].find(button=>button.lang===code).click();
  check($('export').textContent===locales[code].export,code+' save game label');
  check(lang===code&&readLanguage()===code&&$('settingsDialog').open,code+' language in settings');
  check($('settingsLabel').textContent===settingsText[code][0]&&$('historyArrowsLabel').textContent,code+' settings labels');
  check($('settingsDialog').scrollWidth<=$('settingsDialog').clientWidth,code+' settings overflow');
 }
 $('closeSettings').click();applyLanguage('en');
 $('workshop').click();
 check($('editor').open,'workshop');
 const sample=$('edList').querySelector('[data-scene="story.march"]');
 sample.click();
 check($('edA').parentElement.hidden && !$('edN').parentElement.hidden,'standalone editor');
 const original=$('edN').value;
 $('edAdd').click();
 $('edN').value='<img src=x onerror=alert(1)> {actor} {to}';$('edN').oninput();
 check(!$('edPreview').querySelector('img') && $('edPreview').textContent.includes('<img'),'plain text preview');
 $('edWeight').value=0;$('edWeight').oninput();
 const oldConfirm=window.confirm;
 window.confirm=()=>true;
 $('edDelete').click();
 $('edReset').click();
 window.confirm=oldConfirm;
 check($('edN').value===original,'restore narration');
 $('edLang').value='ar';$('edLang').onchange();
 check($('edPreview').dir==='rtl' && !$('edPreview').textContent.includes('{'),'RTL narration preview');
 $('edList').querySelector('[data-scene="royal"]').click();
 check(!$('edA').parentElement.hidden && $('edPreview').querySelector('strong'),'conversation preview');
 $('editor').close();
 $('archive').click();
 check($('library').open,'archive');
 $('library').close();
 $('begin').click();
 $('homeBack').click();
 check(!$('home').hidden,'home navigation');
 $('begin').click();
 check(!$('timed').checked&&$('seconds').value==='60','hourglass default');
 for(const code of Object.keys(locales)){
  applyLanguage(code);
  check($('gameVersion').textContent==='v'+GAME_VERSION && document.title.endsWith('v'+GAME_VERSION),code+' version');
  check($('gameGrid').offsetWidth && $('botGrid').hidden,'mode screen');
  check(document.documentElement.scrollWidth<=innerWidth,code+' mode overflow');
  check($('fortuneLabel').textContent && $('classicLabel').textContent,code);
 }
 applyLanguage('en');
 check($('standardLabel').textContent==='Standard','starting position');
 check($('classicLabel').textContent==='Classic','skills');
 $('fortuneChoice').click();
 $('randomChoice').click();
 // This temporary file stands in for the desktop launcher's hosted page.
 $('botChoice').disabled=false;
 $('botChoice').click();
 $('modeNext').click();
 check($('botGrid').offsetWidth && $('gameGrid').hidden,'bot step');
 check(document.documentElement.scrollWidth<=innerWidth,'bot overflow');
 check($('difficulties').querySelectorAll('input').length===8,'ranks');
 $('level2000').click();
 $('playBlack').click();
 check($('level2000').checked && $('playBlack').checked,'separate groups');
 $('playBlack').parentElement.previousElementSibling.querySelector('input').click();
 await $('modeNext').onclick();
 check(bot==='b' && rating===2000 && game.chess960!=null,'bot setup');
 check(game.fortune && $('setup').hidden && document.querySelectorAll('#board .badge').length===32,'deal');
 check($('upper').textContent.includes('Champion'),'bot name');
 for(const code of Object.keys(locales)){
  applyLanguage(code);
  check($('hint').textContent===L('hint'),code+' hint');
  check(!$('hint').textContent.includes(setupText[code][2]),code+' mode in hint');
  check($('variantStatus').textContent.includes(setupText[code][2]),code+' missing mode');
 }
 applyLanguage('en');
 check($('hint').textContent==='Take the king to win. You may ignore check.','English rules hint');
 announceAwards([medalId(1)]);
 game.winner='draw';
 announceAwards([medalId(2)]);
 announceAwards([medalId(3)]);
 game.events.push(REPETITION_EVENT);
 render();
 check(!stars.size&&!$('rank2000').querySelector('.star'),'draw earned a star');
 openResult();
 await Promise.resolve();
 check(titles()===expected(1)&&$('result').contains(visible()[0]),'results show queue in order');
 visible()[0].querySelector('button').click();
 check(titles()===expected(2),'end-of-game notification');
 check(visible()[0].offsetHeight>0,'popup visible in modal');
 await wait(9900);
 check(titles()===expected(2),'ten visible seconds for end-of-game unlock');
 await wait(200);
 check(titles()===expected(3),'expiry while results stay open');
 check([1,2,3].every(n=>$('resultAwards').textContent.includes(medalText.en[medalId(n)][0])),'results retain both batches');
 for(const code of Object.keys(locales)){
  applyLanguage(code);
  check($('result').open && $('resultTitle').textContent===L('draw'),code+' draw');
  check($('resultReason').textContent===L('repetition'),code+' reason');
  check($('result').matches(':lang('+code+')'),code+' language');
  const labels=[...$('resultCards').querySelectorAll('h4')].map(el=>el.textContent);
  check(labels.join('|')===[careerLabel('during'),careerLabel('end')].join('|'),code+' award groups');
  check($('resultCards').querySelector('b').textContent===medalText[code][medalId(1)][0],code+' earlier achievement first');
  check($('showResult').textContent===L('showResult'),code+' result button');
 }
 $('newGame').click();
 await Promise.resolve();
 check(titles()===expected(3),'remaining notification survives results');
 visible()[0].querySelector('button').click();
 applyLanguage('en');
 $('botChoice').disabled=false;
 $('botChoice').click();
 $('modeNext').click();
 await $('modeNext').onclick();
 game.winner='w';
 render();
 check(stars.size===1&&stars.has('2000:w:chess960:fortune'),'win by player color and modes');
 await Promise.resolve();
 check(game.newMedals.length && $('result').contains(visible()[0]),'actual win triggers results popup');
 const unlocks=game.newMedals.slice();
 check(awardQueue.map(item=>item.id).join()===unlocks.join(),'all win awards queued once');
 const notes=()=>$('log').querySelectorAll('.awardNote');
 check(notes().length===unlocks.length&&notes()[0].querySelector('svg'),'end notes with medals');
 $('reviewGame').click();$('showResult').click();render();
 check(notes().length===unlocks.length&&awardQueue.length===unlocks.length,'reopen does not replay unlocks');
 $('newGame').click();
 const pick=(group,value)=>document.querySelector('input[name="'+group+'"][value="'+value+'"]').click();
 for(const variant of ['standard','chess960'])for(const skills of ['classic','fortune']){
  pick('variant',variant);
  pick('skills',skills);
  $('modeNext').click();
  const modes=(variant==='standard'?'Standard':'Chess960')+' · '+(skills==='classic'?'Classic':"Fortune's Hand");
  check(!$('botModes').hidden&&$('botModes').textContent===modes,'bot setup subtitle '+modes);
  for(const color of ['w','b']){
   pick('humanColor',color);
   const star=$('rank2000').querySelector('.star');
   const earned=variant==='chess960'&&skills==='fortune'&&color==='w';
   check(!!star===earned,modes+' as '+color);
   if(star)check(star.title.includes(L('victory'))&&star.title.includes(modes),'victory tooltip');
  }
  $('modePrev').click();
  check($('botModes').hidden,'subtitle outside bot step');
 }
 pick('humanColor','w');
 const modeKey='2000:w:chess960:fortune';
 const firstUnlock=profile.awards[medalId(2)].time;
 check(profile.stats[modeKey].join()==='1,0,1','W/L/D');
 for(let n=0;n<3;n++){
  $('modeNext').click();await $('modeNext').onclick();
  game.winner='w';render();render();$('newGame').click();
 }
 check(profile.awards[medalId(2)].time===firstUnlock,'first unlock overwritten');
 $('modeNext').click();
 check($('rank2000').querySelector('.star').textContent.trim()==='★★★','three stars');
 $('statsTab').click();
 check(!$('statistics').hidden&&$('modeNext').hidden&&$('botGrid').hidden,'stats tab');
 const total=id=>[...$(id).querySelectorAll('tfoot td')].map(e=>e.textContent).join();
 check(total('byRank')==='4,0,1'&&total('byMode')==='4,0,1','distinct games beyond star cap');
 for(const [id,value] of [['layoutPick','standard'],['rulesPick','classic'],['sidePick','b'],['rankPick','600']]){
  $(id).value=value;$(id).onchange();
  check(total(id==='rankPick'?'byMode':'byRank')==='0,0,0',id+' stats filter');
  $(id).value='';$(id).onchange();
 }
 for(const code of Object.keys(locales)){
  applyLanguage(code);
  check(!$('statistics').hidden&&document.documentElement.scrollWidth<=innerWidth,code+' stats overflow');
  check($('byRank').textContent.includes(botName(2000))&&total('byMode')==='4,0,1',code+' stats labels');
 }
 applyLanguage('en');
 $('playTab').click();
 $('clearProgress').click();
 check($('confirmReset').open&&$('applyReset').disabled,'confirm clear');
 const type=s=>{$('phrase').value=s;$('phrase').dispatchEvent(new Event('input'))};
 type('yes');$('applyReset').click();
 check(stars.size===1&&$('confirmReset').open,'incomplete phrase');
 type("YES, I'm sure!");$('cancelReset').click();
 check(stars.size===1,'cancel');
 $('clearProgress').click();
 check(!$('phrase').value&&$('applyReset').disabled,'prompt resets');
 type('YeS I’m SuRe.');$('applyReset').click();
 check(!stars.size&&!$('rank2000').querySelector('.star')&&profile.awards[medalId(2)],'clear stars only');
 announceAwards([1,2,3,4].map(medalId));
 $('modePrev').click();$('homeBack').click();$('achievements').click();
 for(const code of Object.keys(locales)){
  applyLanguage(code);
  check($('collection').open&&$('cards').querySelectorAll('article').length===122,code+' catalogue');
  check($('collection').scrollWidth<=$('collection').clientWidth+1,code+' catalogue overflow');
  check(!$('cards').textContent.includes(medalText[code][medalId(122)][0]),code+' hidden achievement');
  check($('cards').textContent.includes(medalText[code][medalId(2)][0]),code+' localized award');
 }
 applyLanguage('en');
 $('onlyEarned').click();
 check($('cards').querySelectorAll('article').length===Object.keys(profile.awards).length,'earned filter');
 $('onlyEarned').click();
 $('category').value='1';$('category').onchange();
 check($('cards').querySelectorAll('article').length===6,'category filter');
 $('resetAchievements').click();type("no i'm sure");$('applyReset').click();
 check($('confirmReset').open&&profile.wins.length,'wrong confirmation');
 type('YES IM SURE');$('applyReset').click();
 check(!profile.wins.length&&!Object.keys(profile.awards).length&&profile.stats[modeKey].join()==='4,0,1','reset achievements only');
 $('exitCollection').click();
 await Promise.resolve();
 check(!awardQueue.length&&!$('earnedNotice').children.length,'reset clears visible and queued notices');
 $('begin').click();
 // Exercise real dialog, focus, keyboard and pointer handlers in the offline game.
 pick('variant','standard');pick('skills','classic');pick('opponent','local');
 await $('modeNext').onclick();
 $('confirm').click();$('confirm').click();
 check(!bot&&!game.fortune&&game.chess960==null,'local setup');
 const at=i=>$('board').children[flipped?63-i:i];
 const key=(i,key)=>at(i).dispatchEvent(new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true}));
 const pawn=at(52);
 at(0).focus();key(0,'ArrowLeft');key(0,'ArrowUp');
 check(document.activeElement===at(0),'arrow at corner');
 key(0,'ArrowRight');check(document.activeElement===at(1),'arrow across rank');
 key(1,'ArrowDown');check(document.activeElement===at(9),'arrow down file');
 check([...squares].filter(b=>b.tabIndex===0).length===1,'one tab stop');
 pawn.focus();pawn.click();
 const buttonY=$('flip').getBoundingClientRect().top;
 pawn.blur();
 check($('flip').getBoundingClientRect().top===buttonY,'board blur moved controls');
 pawn.focus();
 check(pawn.getAttribute('aria-pressed')==='true','selection state');
 check(at(36).getAttribute('aria-label').includes(L('boardTarget')),'target label');
 key(52,'Escape');check(selected===null,'clear selection');
 pawn.focus();pawn.click();
 check(document.activeElement===pawn&&pawn.classList.contains('selected'),'selection focus');
 $('flip').click();
 check(at(52)===pawn&&pawn.getAttribute('aria-label').startsWith('e2'),'flipped pawn');
 pawn.focus();key(52,'ArrowRight');
 check(document.activeElement===at(51),'flipped navigation');
 at(36).dispatchEvent(new PointerEvent('click',{pointerType:'touch',bubbles:true}));
 check(game.board[36]?.id==='wp4'&&!pawn.title,'touch click and empty tooltip');
 document.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowLeft'}));
 check(cursor===0&&at(52).getAttribute('aria-disabled')==='true'&&at(52).querySelector('.piece'),'keyboard review');
 pawn.focus();key(52,'ArrowRight');at(51).click();
 check(document.activeElement===at(51)&&cursor===0&&selected===null&&!$('boardDetail').hidden,'review inspection');
 document.dispatchEvent(new KeyboardEvent('keydown',{key:'End'}));
 check(cursor===-1&&at(52).getAttribute('aria-disabled')==='false','return to live play');
 $('settings').click();$('historyArrows').click();
 key(52,'ArrowLeft');check(cursor===-1,'settings block review');
 $('closeSettings').click();
 check(readPreference('fortuneArrows')==='history','save keyboard preference');
 $('boardArrows').checked=true;wireSettings();
 check($('historyArrows').checked,'restore history mode');
 pawn.focus();key(52,'ArrowLeft');
 check(cursor===0&&document.activeElement===pawn,'review from focused square');
 key(52,'ArrowRight');check(cursor===-1,'forward from focused square');
 $('settings').click();$('boardArrows').click();$('closeSettings').click();
 pawn.focus();key(52,'ArrowLeft');
 check(cursor===-1&&document.activeElement===at(53),'restore flipped square mode');
 const latest=JSON.stringify([game.board,game.commands,frames]);
 for(const code of Object.keys(locales)){
  applyLanguage(code);
  check(L('boardCapture')&&L('boardCastle')&&L('boardTarget'),code+' target labels');
  for(const error of ['transport','seat','active','network','full','protocol','size','snapshot','turn'])
   check(lanStatusMessage(error),code+' LAN error '+error);
  check(document.documentElement.scrollWidth<=innerWidth,code+' board overflow');
 }
 check(latest===JSON.stringify([game.board,game.commands,frames]),'cosmetic paints mutated history');
 applyLanguage('en');
 // Arrange a promotion capture interrupted by Swift.
 resetMatch();configure();choosingMode=false;
 $('confirm').click();$('confirm').click();
 const mover=game.board[49],target=game.board[0];
 game.board=game.board.map(p=>p?.type==='k'?p:null);
 game.board[9]=mover;mover.moved=true;mover.skill='brutal';
 game.board[0]=target;target.skill='swift';game.rng=()=>0;
 beginHistory();render();
 at(9).click();check(at(0).getAttribute('aria-label').includes(L('boardCapture')),'capture label');
 at(0).click();
 check($('promotion').open&&$('promoChoices').children.length===4,'promotion choices');
 $('cancelPromo').click();
 check(!queued&&!$('promotion').open&&frames.length===1,'cancel promotion');
 at(9).click();at(0).click();$('promoChoices').children[3].click();
 check(game.pending&&$('skip')&&!$('promotion').open,'Swift response');
 const pendingSave=JSON.parse(JSON.stringify(record()));
 openSaved(decode(pendingSave));
 check(cursor===1&&at(9).getAttribute('aria-disabled')==='true','saved review');
 window.confirm=()=>true;
 $('resume').click();$('skip').click();
 check(game.board[0].id===mover.id&&game.board[0].type==='n'&&!game.pending,'resumed promotion');
 check(frames.length===3&&game.ply===1,'settled Swift');
 for(const code of Object.keys(locales)){
  applyLanguage(code);
  check(at(0).querySelector('.badge').textContent===L(game.board[0].skill),code+' promotion label');
  check(at(0).title.includes(L(game.board[0].skill)),code+' promotion tooltip');
  check($('log').textContent&&!/undefined|NaN/.test($('log').textContent),code+' chronicle');
 }
 // Use native modal close dispatch to resume a deferred reply exactly once.
 resetMatch();configure('w');$('confirm').click();
 let deliver,calls=0;
 window.fetch=()=>{calls++;return new Promise(resolve=>deliver=resolve)};
 const search=playBot();
 $('rulesBtn').click();
 check($('rules').open,'rules during search');
 deliver({ok:true,json:async()=>({move:'e2e4'})});
 await search;
 check(!game.ply&&busy,'move behind rules');
 const closed=new Promise(resolve=>$('rules').addEventListener('close',resolve,{once:true}));
 $('closeRules').click();
 await closed;
 check(game.ply===1&&!busy&&calls===1,'resume on native close');
 resetMatch();
 lan=lanSession('host',{invites:['http://127.0.0.1:9000/#invite=example']});
 for(const code of Object.keys(locales)){
  applyLanguage(code);
  check($('lanInvites').children[0].getAttribute('aria-label')===L('lanInvite'),code+' invite');
  check($('lanInviteLabel').textContent===L('lanShare'),code+' invite text');
  check(document.documentElement.scrollWidth<=innerWidth,code+' LAN overflow');
 }
 document.title='PASS';
})().catch(e=>document.title='FAIL '+e.message);
</script>
"""

awards = """
<script>
try{
 const check=(condition,message)=>{if(!condition)throw Error(lang+' '+message)};
 const list=$('resultCards'),dialog=$('result');
 const cards=()=>list.querySelectorAll('.awardCard');
 const fits=()=>{
  for(const id of ['resultTitle','score','resultReason','reviewGame','newGame']){
   const el=$(id),r=el.getBoundingClientRect();
   check(r.height>0 && r.top>=0 && r.bottom<=innerHeight && r.left>=0 && r.right<=innerWidth,id+' outside viewport');
  }
  check(dialog.scrollHeight<=dialog.clientHeight && dialog.scrollWidth<=dialog.clientWidth,'dialog overflow');
  check(list.scrollWidth<=list.clientWidth,'list overflow');
 };
 applyLanguage('en');
 configure();$('confirm').click();$('confirm').click();
 const reduced=matchMedia('(prefers-reduced-motion:reduce)').matches;
 check(reduced===REDUCED_MOTION,'motion emulation');
 announceAwards([medalId(1)]);
 const notice=$('earnedNotice').firstElementChild;
 if(reduced)check([notice,notice.querySelector('.awardIcon')].every(el=>getComputedStyle(el).animationName==='none'),'popup motion');
 notice.querySelector('button').click();
 game.inPlay=[];
 const before=JSON.stringify(profile);
 game.winner='draw';game.events.push(REPETITION_EVENT);
 openResult();
 check($('resultAwards').hidden&&!cards().length,'empty results');
 fits();
 announceAwards([medalId(1)]);updateResult();
 const popup=dialog.querySelector('.awardNotice');
 check(popup && popup.offsetHeight>0,'result notification present');
 fits();
 popup.querySelector('button').click();
 check(cards().length===1 && !$('resultAwards').hidden,'one achievement');
 check(list.querySelector('use:last-child').getAttribute('href')==='#awardStar','default medal');
 if(innerHeight>600)check(list.scrollHeight===list.clientHeight,'unnecessary scrollbar');
 fits();
 const ids=[2,1,4].map(medalId);
 game.newMedals=[...ids,ids[0]];
 for(const code of Object.keys(locales)){
  applyLanguage(code);
  const exit={en:'Exit Game',zh:'退出对局'}[code];
  if(exit)check($('restart').textContent===exit && $('newGame').textContent===exit,'exit labels');
  check($('awardsLabel').textContent===L('awardsHeading') && $('awardsCount').textContent===(3).toLocaleString(code),'heading');
  check(cards().length===3 && !list.querySelector('button'),'duplicate or dismissible result');
  check(list.querySelector('use:last-child').getAttribute('href')==='#awardCrown','custom medal');
  ids.forEach((id,i)=>{
   const card=cards()[i],name=card.querySelector('b'),desc=card.querySelector('p');
   const [title,text]=medalText[code][id];
   check(name.textContent===title && desc.textContent===text,'localized card order');
   check(name.offsetLeft===desc.offsetLeft && name.offsetTop+name.offsetHeight<=desc.offsetTop+1,'description alignment');
  });
  fits();
 }
 applyLanguage('en');
 const [first,second]=cards();
 check((first.offsetTop===second.offsetTop)===(innerWidth>=800),'responsive columns');
 if(reduced)check(getComputedStyle(first).animationName==='none' && getComputedStyle(dialog).animationName==='none','reduced motion');
 else check(getComputedStyle(first).animationName!=='none' && parseFloat(getComputedStyle(second).animationDelay)>0,'stagger');
 const long=first.querySelector('p');
 long.textContent='ExtraLongDescription'.repeat(120);
 check(long.clientHeight>list.clientHeight && long.scrollHeight<=long.clientHeight+1,'clipped long description');
 fits();
 game.newMedals=Object.keys(medals);
 const original=game.newMedals.slice();
 updateResult();
 check(cards().length===original.length && list.clientHeight>0 && list.scrollHeight>list.clientHeight,'many achievements');
 list.scrollTop=list.scrollHeight;
 const last=list.lastElementChild,position=list.scrollTop;
 updateResult();openResult();
 check(list.lastElementChild===last && list.scrollTop===position && position>0,'repeated render lost scroll');
 check(last.getBoundingClientRect().bottom<=list.getBoundingClientRect().bottom+1,'last card unreachable');
 fits();
 dialog.close();openResult();
 check(cards().length===original.length && JSON.stringify(game.newMedals)===JSON.stringify(original),'reopened results');
 game.newMedals=[];updateResult();
 check($('resultAwards').hidden && !cards().length,'stale cards');
 check(before===JSON.stringify(profile),'presentation changed progression');
 $('newGame').click();
 check(!dialog.open && choosingMode && $('begin').textContent==='New Game','exit to mode choice');
 document.title='PASS';
}catch(e){document.title='FAIL '+e.message}
</script>
"""


archive = """
<script>
(async()=>{
 const check=(ok,msg)=>{if(!ok)throw Error(msg)};
 applyLanguage('en');
 $('begin').click();$('fortuneChoice').click();
 // Fix the deal as well as the rolls so both pawns have the same skill.
 game.rng=()=>.99;
 await $('modeNext').onclick();
 for(const i of [52,36,11,27,36,27])click(i);
 // IndexedDB runs on a real I/O thread. Give it event-loop turns before
 // headless Chrome advances its virtual clock to the dump deadline.
 const pending=setInterval(()=>{},5);
 const notes=()=>$('log').querySelectorAll('.awardNote');
 // First Blood and The Better Me unlock on the same capture.
 function checkCaptureNotes(code){
  const texts=Array.from(notes(),note=>note.textContent);
  for(const number of [1,83]){
   const id=medalId(number);
   const title=medalText[code][id][0];
   check(texts.filter(text=>text.endsWith(' · '+title)).length===1,code+' capture note '+id);
  }
 }
 checkCaptureNotes('en');
 seek(2);check(!notes().length,'no notes before unlock');
 seek(3);applyLanguage('zh');
 checkCaptureNotes('zh');
 applyLanguage('en');
 while(awardQueue.length)dismissAward(awardQueue[0]);
 const log=$('log').textContent,board=JSON.stringify(game.board),id=game.matchId;
 await flushGameSaves();
 resetMatch();
 await browse();
 check($('savedList').children.length===1,'one recent entry');
 await $('savedList').firstElementChild.onclick();
 check(suspended && $('log').textContent===log && JSON.stringify(game.board)===board,'reopened chronicle');
 window.confirm=()=>true;
 $('resume').click();
 check(!suspended && game.matchId===id && cursor===-1,'live match');
 check(!awardQueue.length&&$('log').textContent===log,'silent resume preserves achievement history');
 await savePosition(true);
 click(6);click(21);
 await flushGameSaves();
 check((await browserRead('matches',id)).ply===4,'manual save follows live position');
 const original=record();
 for(let i=0;i<31;i++)await browserSave({...original,matchId:i.toString(16).padStart(32,'0')},false);
 const recent=await browserRead('recent');
 check(recent.length===30 && recent.every(item=>item.id!==id),'rolling limit');
 check((await browserRead('manual')).length===1 && (await browserRead('matches',id)).ply===4,'manual save retained');
 await browse(true);
 check($('savedList').children.length===1,'manual tab');
 clearInterval(pending);
 document.title='PASS';
})().catch(e=>document.title='FAIL '+e.message);
</script>
"""


def run_chrome(tmp, html, checks, width, height, reduced=False):
    test = Path(tmp) / 'menu.html'
    script_text = checks.replace('REDUCED_MOTION', 'true' if reduced else 'false')
    test.write_text(html.replace('</html>', script_text + '</html>'), encoding='utf-8')
    budget = 480000 if checks is archive else 45000
    flags = ['--force-prefers-reduced-motion'] if reduced else []
    if checks is not graphics:
        flags.append(f'--virtual-time-budget={budget}')
    result = subprocess.run(['google-chrome', '--headless', '--disable-gpu', '--no-first-run', *flags,
                             f'--user-data-dir={tmp}/profile-{width}-{height}', f'--window-size={width},{height}',
                             '--dump-dom', test.as_uri()],
                            capture_output=True, text=True, timeout=35, check=True)
    title = result.stdout.split('<title>')[-1].split('</title>')[0]
    assert title == 'PASS', (width, height, title[:150])


with TemporaryDirectory() as tmp:
    html = Path('fortune-chess.html').read_text(encoding='utf-8')
    run_chrome(tmp, html, graphics, 1024, 800)
    print('Offline graphics, cover and BONK passed')
    for width in (390, 820, 1280):
        run_chrome(tmp, html, script, width, 940)
        print('Menus and gameplay passed at', width)
    for width, height in [(360, 480), (840, 360), (1024, 740)]:
        run_chrome(tmp, html, awards, width, height, reduced=height == 360)
        print('Achievement results passed at', width, height)
    run_chrome(tmp, html, archive, 800, 720)
    print('Browser autosave, resume and retention passed')
