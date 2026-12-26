const vm=require('vm'),fs=require('fs'),assert=require('node:assert/strict');
const src=fs.readFileSync(__dirname+'/fortune-chess.html','utf8').split('<script>')[1].split('</script>')[0];
const els={},el=()=>({children:[],hidden:false,remove(){},append(...nodes){this.children.push(...nodes)},add(){},replaceChildren(){this.children=[]},setAttribute(){},showModal(){this.open=true},close(){this.open=false}});
const ctx=vm.createContext({document:{getElementById:id=>els[id]??=el(),createElement:el},Option:class{},location:{protocol:'http:'},setTimeout(){},structuredClone,crypto:require('crypto').webcrypto,assert});
vm.runInContext(src+`
$('confirm').onclick();$('confirm').onclick();
function blank(){
 game=new Engine(()=>.95);game.start(draft);frames=[];cursor=-1;flipped=false;
 game.board.forEach((p,i)=>{if(p?.type!=='k')game.board[i]=null});
}
blank();put(56,'w','r','prophet');put(0,'b','r','brave');beginHistory();render();
game.rng=()=>0;game.command(56,48);render();assert.equal(hi(),'48,56');assert(game.board[56]);
const legacy4=JSON.parse(JSON.stringify(record()));delete legacy4.action;for(const f of legacy4.frames)delete f.action;
assert.equal(decode(legacy4).frames[1].action.to,48);
blank();put(56,'w','r','brutal');put(48,'b','r','prophet').home=8;beginHistory();render();
game.rng=()=>0;game.command(56,48);render();
assert.equal(hi(),'48,56');assert(game.board[8]);assert($('board').children[8].className.includes('effectSquare'));
seek(0);assert.equal(hi(),'');seek(1);$('flip').onclick();
assert.equal(hi(),'48,56');assert($('board').children[55].className.includes('effectSquare'));
function put(i,color,type,skill){return game.board[i]={id:color+type+i,type,color,skill,moved:true,home:i,brutalUntil:-1}}
function hi(){return $('board').children.flatMap((btn,i)=>btn.className.split(' ').includes('last')?[flipped?63-i:i]:[]).sort((a,b)=>a-b).join()}
for(const c of ['w','b'])for(const [n,t] of [...'qrbn'].entries()){
 blank();game.turn=c;const a=c==='w'?8:48,b=c==='w'?0:56;
 put(a,c,'p','brave');beginHistory();render();click(a);click(b);
 assert($('promotion').open);$('cancelPromo').onclick();assert(!queued);assert(game.board[a]);
 click(a);click(b);$('promoChoices').children[n].onclick();
 assert.equal(game.board[b].type,t);assert.equal(game.turn,other(c));assert(!queued);assert(!$('promotion').open);
 assert.equal(hi(),[a,b].sort((a,b)=>a-b).join());$('flip').onclick();assert.equal(hi(),[a,b].sort((a,b)=>a-b).join());
 seek(0);assert.equal(hi(),'');seek(1);assert(hi());
}
blank();put(8,'w','p','eloquent');put(1,'b','r','swift');beginHistory();render();
let seq=[.9,.9,0];game.rng=()=>seq.shift()??.9;
click(8);click(1);$('promoChoices').children[3].onclick();assert(game.pending);assert.equal(hi(),'1,8');
game.skipSwift();render();assert.equal(game.board[1].type,'n');assert.equal(hi(),'1,8');
blank();
const victim=put(27,'b','p','eloquent');put(36,'w','p','eloquent');put(18,'b','p','eloquent');
beginHistory();render();
for(const a of [36,18,36]){
 seq=[.9,.9,0];game.rng=()=>seq.shift()??.9;
 const before=game.events.length;
 assert(game.command(a,27));render();
 assert.equal(game.board[27],victim);assert.equal(victim.color,game.board[a].color);
 assert.equal(game.events.slice(before).filter(x=>x.startsWith('劝降 ·')).length,2);
 assert.equal(hi(),[a,27].sort((a,b)=>a-b).join());
 assert($('board').children[27].className.includes('effectSquare'));
}
game.rng=()=>.9;assert(game.command(18,27));render();assert.equal(hi(),'18,27');assert.equal(game.board[27].id,'bp18');
assert.equal(game.board.filter(p=>p===victim).length,0);
blank();put(36,'w','p','brave');const converted=put(27,'b','p','eloquent');
put(20,'b','n','eloquent');game.rng=()=>0;assert(game.command(36,27));
assert.equal(converted.color,'w');assert(game.command(4,5));
seq=[.9,0];game.rng=()=>seq.shift()??.9;
assert(game.command(27,20));assert.equal(game.board[20].color,'w');assert.equal(game.board[27],converted);
blank();put(36,'w','p','brave');const old=put(27,'b','p','swift');put(18,'b','p','eloquent');
game.rng=()=>0;game.command(36,27);
seq=[.9,.9,.9,0];game.rng=()=>seq.shift()??.9;
game.command(18,27);assert.equal(game.pending.pieceId,old.id);game.skipSwift();
assert.equal(game.board[27].id,'bp18');assert.equal(game.turn,'w');
`,ctx);
console.log('Passed promotion, Swift, highlights, replay and repeat conversion');
