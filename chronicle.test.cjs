const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict');
const src=fs.readFileSync(__dirname+'/fortune-chess.html','utf8').split('<script>')[1].split('</script>')[0];
const els={},el=()=>({children:[],hidden:false,remove(){},append(...n){this.children.push(...n)},add(){},replaceChildren(){this.children=[]},setAttribute(){},showModal(){this.open=true},close(){this.open=false}});
const ctx=vm.createContext({document:{getElementById:id=>els[id]??=el(),createElement:el},Option:class{},location:{protocol:'http:'},setTimeout(){},structuredClone,crypto:require('crypto').webcrypto,assert,console,confirm:()=>true});
vm.runInContext(src+ `
$('confirm').onclick();$('confirm').onclick();
function blank(dice=[]){
 game=new Engine(()=>dice.shift()??.99);game.start(draft);game.board.fill(null);
 frames=[];cursor=-1;flipped=false;showMarks=false;
 put(56,'w','k');put(7,'b','k');game.turn='b';
}
function put(i,color,type,skill='prophet'){return game.board[i]={id:color+type+i,type,color,skill,moved:true,home:i,brutalUntil:-1}}
function act(a,b){if(!frames.length)beginHistory();assert(game.command(a,b));render()}
function log(){return $('log').children.flatMap(el=>el.children.map(p=>p.textContent??p.children.map(x=>x.textContent??x).join(''))).join('\\n')}
blank([0,0]);put(1,'b','q');put(42,'b','k');game.board[7]=null;beginHistory();render();
game.events.push('Maia 1800 · b8b2');
act(1,49);
const first=log();
console.log(first);
assert.equal(first,['黑方行动','黑后准备从 b8 进军 b2，给予白王最后一击。','「怕死」 · 白王 · a1 · 掷出 1 · 生效','白王：你敢再向前一步试试？','白王怒目而视，浑身散发着令人胆寒的杀气。黑后竟被这位命悬一线的君王吓得不敢动弹。','黑后：……今日暂且饶你一命。'].join('\\n'));
assert.equal(game.turn,'w');assert(game.board[1]);assert(!game.board[49]);
seek(0);assert.equal(log(),'');seek(1);assert.equal(log(),first);
game.turn='b';act(1,49);
assert(!log().slice(first.length).includes('怒目而视'));
const second=log();
// Replay the same two refusals with all localized royal exchanges.
for(const code of Object.keys(EPIC)){
 lang=code;render();
 const entry=chronicle(game.events,frames,frames.length-1,game.storySeed).flat();
 const spoken=entry.filter(r=>r.kind==='speech');
 assert.equal(spoken.length,4,code);
 assert.notEqual(spoken[0].text,spoken[2].text,code);
 assert.equal(spoken[0].speaker,EPIC[code].names.wk);
 assert.equal(spoken[1].speaker,EPIC[code].names.bq);
 assert.equal(entry.filter(r=>r.kind==='hit'&&r.text.includes('a1')&&r.text.includes(L('roll')+' 1')).length,2,code);
 assert(log().includes('b8')&&log().includes('b2')&&!/Turncoat|undefined|NaN|[{}]/.test(log()),code);
 assert.equal($('log').dir,['fa','ar'].includes(lang)?'rtl':'ltr');
 if(code==='fr'){
  assert.match(log(),/La dame noire peut mettre fin au règne en un coup, de b8 à b2\./);
  assert.match(log(),/La dame noire reste en b8\./);
 }
}
lang='en';render();assert.match(log(),/White king/);assert(!/[一-龥]/.test(log()));
lang='zh';render();assert.equal(log(),second);
const save=JSON.parse(JSON.stringify(record()));openSaved(decode(save));assert.equal(log(),second);$('returnGame').onclick();assert.equal(log(),second);
blank([0,.9]);put(1,'b','q');put(48,'w','r');render();act(1,49);
assert.match(log(),/白车/);assert(!log().includes('怒目而视'));assert.match(log(),/a1 · 掷出 6 · 未生效/);
lang='fr';render();assert.match(log(),/Si la dame noire gagne b2 depuis b8, le roi en a1 sera en échec\./);
lang='zh';render();
blank([0]);put(1,'b','r');render();act(1,49);assert(!log().includes('剑指'));
blank([0,0]);put(1,'b','q');put(49,'w','p','terrifying');render();act(1,49);
assert(!game.board[1]);assert.match(log(),/惊吓/);assert.match(log(),/逃出了棋盘/);
blank([.9,0]);put(1,'b','q','eloquent');put(25,'w','r');render();act(1,25);
assert.match(log(),/善辩/);assert.match(log(),/倒戈/);assert.equal(game.board[25].color,'b');
blank([0]);put(1,'b','q','brutal');put(25,'w','r','prophet').home=57;render();act(1,25);
assert.match(log(),/先知/);assert.match(log(),/b1 点卯/);
blank([0]);put(1,'b','q','brutal');put(25,'w','r','prophet');render();act(1,25);
assert.match(log(),/老家 b5/);
blank([0]);put(1,'b','q','brutal');put(25,'w','r','swift');render();act(1,25);
assert(game.pending);game.skipSwift();render();assert.match(log(),/放弃了「迅捷」/);assert.match(log(),/白车倒在 b5/);
blank([0,0]);put(1,'b','q','brutal');put(25,'w','r','swift');render();act(1,25);act(25,17);
assert.match(log(),/攻势继续/);assert.match(log(),/黑后一击得手，白车倒在 b5/);
blank([0]);put(1,'b','q','brutal');put(25,'w','r','swift');render();act(1,25);act(25,26);
assert.match(log(),/作罢/);assert(game.board[26]);
blank();put(33,'b','p','brave');put(34,'w','p','brave');game.ep={pawn:34,target:42,color:'w'};render();act(33,42);
assert.match(log(),/b4 斜扑 c3/);assert.match(log(),/白兵倒在 c4/);
blank();put(50,'b','p','brave');render();act(50,58);assert.match(log(),/加封为后/);
blank();put(0,'b','r','brutal');game.board[56].skill='brave';render();act(0,56);assert.match(log(),/黑方大胜/);
// An unprotected queen on b2 could simply be taken.
blank([0]);put(1,'b','q');render();act(1,49);
assert(!log().includes('最后一击'));assert(!log().includes('命悬一线'));
blank([0]);game.turn='w';put(1,'b','r','brutal');render();act(56,57);
assert.match(log(),/残暴·黑车：准备好迎接死亡了吗？/);assert.match(log(),/怕死·白王：没有。以后也不会有。/);
console.log(log());
blank([.99,0]);put(1,'b','r','eloquent');put(25,'w','n','prophet');put(24,'w','r','brutal');render();act(1,25);
assert.equal(game.board[25].color,'b');
assert.match(log(),/白车：三姓家奴！你还有何颜面面对你的君王？/);
assert.match(log(),/叛变的黑马：至少我还有机会面对明天的太阳。/);
assert.match(log(),/「劝降」 · 黑车 · b8 · 掷出 1/);
const remembered=log();
openSaved(decode(JSON.parse(JSON.stringify(record()))));$('resume').onclick();
game.rng=()=>.99;act(24,25);
assert.match(log(),/白车：你还认得我吗？/);assert.match(log(),/叛变的黑马：认得。/);
seek(1);assert.equal(log(),remembered);console.log(log());
blank();put(1,'b','r','brutal');put(25,'w','p','brave');render();act(1,25);
assert.match(log(),/残暴·黑车：现在求饶/);assert.match(log(),/勇猛·白兵：休想/);
assert.match(log(),/残暴·黑车：很好/);
console.log(log());
blank([0]);put(1,'b','r','eloquent');put(25,'w','p','terrifying');render();act(1,25);
assert.match(log(),/骇人·白兵：/);assert.match(log(),/惊吓·黑车：/);
blank();put(1,'b','r','brave');put(25,'w','p','terrifying');render();act(1,25);
assert.match(log(),/骇人·白兵：看着我的眼睛。/);assert.match(log(),/勇猛·黑车：看着呢。你先眨了。/);
blank();put(1,'b','r','brutal');put(25,'w','n','swift');put(26,'w','p','brave');render();act(1,25);
assert(log().indexOf('下一个是谁？')>log().indexOf('倒在 b5'));assert.match(log(),/勇猛·白兵：死亡若想带走我，就让它亲自来！/);
blank([0,.99,0]);put(1,'b','r','prophet');put(25,'w','n','swift');put(24,'w','r','prophet');render();
game.rng=(()=>{const dice=[.99,0,.99,0];return ()=>dice.shift()??.99})();
act(1,25);act(24,25);assert.equal(game.board[25].color,'w');assert.match(log(),/叛变的白马：昨日我也是真心的。/);
console.log('Narration, replay stability, monarch threats, conversion, Swift, Prophet, en passant, promotion and victory passed.');
const cue=()=>soundCues(frames.at(-2),frames.at(-1)).join(',');
const played=[];
sounds.play=keys=>{if(keys.length)played.push(keys.join(','))};
function allLanguages(motif,speeches){
 for(const code of Object.keys(locales)){
  lang=code;
  const lines=chronicle(game.events,frames,frames.length-1).at(-1);
  const words=lines.filter(l=>l.kind==='speech');
  assert.equal(words.length,speeches,code+' '+motif);
  for(const l of lines)assert(l.text&&!/[{}]|undefined|NaN/.test(l.text),code+' '+l.text);
  if(motif){
   const fragment=BRUTAL_STORIES[code][motif][0].split(/[{][mv][}]/).sort((a,b)=>b.length-a.length)[0];
   assert(lines.some(l=>l.text.includes(fragment)),code+' '+motif);
  }
 }
 lang='zh';
}
blank();put(1,'b','q','brutal');put(25,'w','p','swift');render();act(1,25);
assert.equal(cue(),'brutal');allLanguages('cruelty',2);
assert.match(log(),/白兵：我投降！我已经投降了！/);
assert.match(log(),/残暴·黑后：可我什么时候说过要接受你的投降/);
assert.match(log(),/个人想象力/);
const once=log();render();seek(0);seek(1);
assert.equal(log(),once);assert.equal(played.join(),'brutal');
const state=JSON.parse(JSON.stringify(lanRecord()));
const guest={role:'guest',loaded:false};
loadLanState(state,guest);assert.equal(played.length,1);
frames=frames.slice(0,-1);loadLanState(state,guest);assert.equal(played.length,2);
loadLanState(state,guest);assert.equal(played.length,2);
blank();put(1,'b','q','brutal');put(25,'w','n','brave');render();act(1,25);
allLanguages('cruelty',3);
const edited=structuredClone(DIALOGUE.zh.lastMercy[0]);
edited.closing='{first}记住了{second}。';
const editions=readEditions({1:{zh:{lastMercy:[edited]}}});
assert(chronicle(game.events,frames,1,0,editions).flat().some(l=>l.speaker==='残暴·黑后'&&l.text==='黑后记住了白马。'));
blank([0]);put(1,'b','q','brutal');put(4,'b','n');put(24,'w','r');render();act(1,25);
assert.match(log(),/一向视人命如草芥/);assert.match(log(),/黑马：原来你也会害怕/);
assert.match(log(),/残暴·黑后：闭嘴/);allLanguages(null,2);assert.equal(cue(),'fear');
blank([0]);put(1,'b','q','eloquent');put(25,'w','r','brutal');render();act(1,25);
allLanguages('turncoat',2);assert.equal(cue(),'eloquent,surrender');
assert(!log().includes('倒在'));assert.equal(game.board[25].color,'b');
blank();put(1,'b','q','brave');put(25,'w','r','brutal');render();act(1,25);
allLanguages('reckoning',0);assert.equal(cue(),'capture');
blank();put(1,'b','q','brutal');put(25,'w','r','brutal');render();act(1,25);
allLanguages('equals',2);assert.equal(cue(),'brutal');
blank([0]);put(1,'b','q','brutal');put(25,'w','n','swift');render();act(1,25);
assert.equal(cue(),'swift');act(25,35);assert.equal(cue(),'move');assert(!log().includes('个人想象力'));
blank([0]);put(1,'b','q','brutal');put(25,'w','n','swift');render();act(1,25);
game.skipSwift();render();assert.equal(cue(),'brutal');
blank([0]);put(1,'b','q','brutal');put(25,'w','p','prophet').home=34;render();act(1,25);
assert.equal(cue(),'brutal,prophet');
blank();put(33,'b','p','brutal');put(34,'w','p','swift');game.ep={pawn:34,target:42,color:'w'};render();act(33,42);
assert.equal(cue(),'brutal');
blank([0]);put(1,'b','q','brutal');put(25,'w','p','terrifying');render();act(1,25);
assert.equal(cue(),'scare');assert(!log().includes('个人想象力'));
blank([0,0]);put(1,'b','q','brutal');put(49,'w','p','terrifying');render();act(1,49);
assert.equal(cue(),'fear,scare');
blank();put(1,'b','q','brutal');put(25,'w','p','brave');put(24,'w','r');put(26,'b','r','inspire');render();act(1,25);
assert.equal(cue(),'inspire,brutal');
blank();put(1,'b','q','brave');put(25,'w','p','swift');put(24,'w','r','inspire');render();act(1,25);
assert.equal(cue(),'inspire,brave,capture');assert(!log().includes('擂鼓助阵'));
blank();put(1,'b','q');put(24,'w','r').brutalUntil=0;render();act(1,25);
assert.equal(cue(),'fear');
blank();put(50,'b','p','brave');render();act(50,58);assert.equal(cue(),'move,promotion');
blank();game.board[7]=null;put(4,'b','k').moved=false;put(7,'b','r').moved=false;render();act(4,6);
assert.equal(cue(),'castle');
blank();put(0,'b','r','brutal');game.board[56].skill='brave';render();act(0,56);
assert.equal(cue(),'brutal,victory');
// Direct HTML playback tries real files, skips unavailable cues and
// keeps the volume controls usable even when the folder is empty.
const requests=[];
globalThis.Audio=class {
 sources=[];
 append(source){this.sources.push(source)}
 play(){requests.push(this.sources);return Promise.resolve()}
 pause(){this.paused=true}
};
const player=gameAudio();
player.wire();
player.play(['brutal']);
assert.equal(requests[0].map(s=>s.src).join(),'sounds/brutal.mp3,sounds/brutal.wav,sounds/brutal.ogg');
requests[0].at(-1).onerror();
player.play(['brutal']);
assert.equal(requests.length,1);
$('mute').onclick();
player.play(['capture']);
assert.equal(requests.length,1);
$('mute').onclick();
player.play(['move']);
assert.equal(requests.at(-1)[0].src,'sounds/move.mp3');
console.log('All language scenes, LAN deduplication and live sound cues passed.');
`,ctx);
