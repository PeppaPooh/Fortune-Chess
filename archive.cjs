const vm=require('vm'),fs=require('fs'),assert=require('node:assert/strict');
const src=fs.readFileSync(__dirname+'/fortune-chess.html','utf8').split('<script>')[1].split('</script>')[0];
const els={},el=()=>({children:[],hidden:false,remove(){},append(...nodes){this.children.push(...nodes)},add(){},replaceChildren(){this.children=[]},setAttribute(){},showModal(){this.open=true},close(){this.open=false}});
const ctx=vm.createContext({document:{getElementById:id=>els[id]??=el(),createElement:el},Option:class{},confirm:()=>true,fetch:(path,opts)=>fetch(process.argv[2]+path,opts),location:{protocol:'http:'},setTimeout(){},structuredClone,crypto:require('crypto').webcrypto,assert});
vm.runInContext(src+`
(async()=>{
$('confirm').onclick();$('confirm').onclick();
for(const i of [52,36,11,27,36,27])click(i);
const old=JSON.parse(JSON.stringify(record()));delete old.frames;old.version=3;
assert.equal(decode(old).frames.length,4);
await $('export').onclick();await $('export').onclick();
await browse();assert.equal($('savedList').children.length,2);
const original=game;
await $('savedList').children[0].onclick();
assert(suspended);assert.equal(cursor,3);assert.equal(game.board[27].color,'w');
seek(0);assert.equal(frames[0].board[27],null);seek(3);assert.equal(cursor,3);
$('returnGame').onclick();assert.equal(game,original);
await browse();await $('savedList').children[0].onclick();$('resume').onclick();
assert.equal(cursor,-1);assert(game.command(6,21));render();assert.equal(frames.length,5);
resetMatch();$('confirm').onclick();$('confirm').onclick();
game.board[36]=game.board[52];game.board[52]=null;game.board[27]=game.board[11];game.board[11]=null;
game.board[36].skill='brutal';game.board[27].skill='swift';game.board[3]=null;
game.rng=()=>0;game.command(36,27);render();assert(game.pending);
openSaved(decode(JSON.parse(JSON.stringify(record()))));$('resume').onclick();assert(game.pending);
game.skipSwift();render();assert.equal(game.board[27].color,'w');
})()`,ctx).then(()=>console.log('Archive tests passed')).catch(e=>{console.error(e);process.exitCode=1});
