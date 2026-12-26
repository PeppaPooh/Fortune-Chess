const vm=require('vm'),fs=require('fs'),assert=require('assert/strict');
const src=fs.readFileSync(__dirname+'/fortune-chess.html','utf8').split('<script>')[1].split('</script>')[0];
const els={},el=()=>({hidden:false,remove(){},append(){},add(){},replaceChildren(){},setAttribute(){}});
const ctx=vm.createContext({document:{getElementById:id=>els[id]??=el(),createElement:el},Option:class{},location:{protocol:'http:'},setTimeout(){},structuredClone,crypto:require('crypto').webcrypto,AbortSignal,assert,fetch:async()=>({ok:true,json:async()=>({move:'e2e4'})})});
vm.runInContext(src+`
$('confirm').onclick();$('confirm').onclick();
assert.equal(($('ruletext').innerHTML.match(/class="wood"/g)||[]).length,10);
game.board[52].skill='swift';
game.board[27]=game.board[11];game.board[11]=null;
game.board[27].skill='terrifying';
game.board[36]=game.board[52];game.board[52]=null;
game.rng=()=>0;
game.command(36,27);render();
assert(!game.board[36]);
assert.equal(frames[1].fx.map(f=>f.k).join(),'fear,terrifying,scare');
assert.equal(frames[1].fx.map(f=>f.at).join(),'36,27,36');
seek(0);seek(1);assert($('inspect').textContent.includes('惊吓'));
assert.equal(game.fx.length,0);
function trial(skill,target,dice,expected,blocked=false){
 game=new Engine(()=>dice.shift()??0.9);frames=[];cursor=-1;
 game.start(draft);game.board[3]=null;
 game.board[36]=game.board[52];game.board[52]=null;
 game.board[27]=game.board[11];game.board[11]=null;
 game.board[36].skill=skill;game.board[27].skill=target;
 if(blocked)game.board[11]=game.board[1];
 beginHistory();render();
 let live='';
 $('burst').append=group=>live+=group.innerHTML;
 game.command(36,27);render();
 assert.equal(frames[1].fx.map(f=>f.k).join(),expected);
 seek(0);seek(1);
 for(const [k,[name]] of Object.entries(RULES)){
   const active=expected.split(',').includes(k);
   assert.equal(live.includes(name),active);
   assert.equal($('inspect').textContent.includes(name),active);
 }
}
trial('swift','brave',[],'');
trial('eloquent','swift',[.8,.9,.9],'');
trial('eloquent','swift',[.8,0],'eloquent,surrender');
trial('swift','terrifying',[.9,.9],'');
trial('swift','terrifying',[0],'terrifying,scare');
trial('swift','prophet',[.9,0],'',true);
trial('swift','prophet',[.9,0],'prophet');
trial('brutal','swift',[0],'swift');
trial('brutal','brave',[],'brutal');

`,ctx);
console.log('Rules, simultaneous terror, removed piece and history passed')
