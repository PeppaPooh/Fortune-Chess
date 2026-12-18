const vm=require('vm'),fs=require('fs'),assert=require('assert/strict');
const src=fs.readFileSync(__dirname+'/fortune-chess.html','utf8').split('<script>')[1].split('</script>')[0];
const els={},el=()=>({hidden:false,remove(){},append(){},add(){},replaceChildren(){},setAttribute(){}});
const ctx=vm.createContext({document:{getElementById:id=>els[id]??=el(),createElement:el},Option:class{},location:{protocol:'http:'},setTimeout(){},structuredClone,crypto:require('crypto').webcrypto,AbortSignal,assert,fetch:async()=>({ok:true,json:async()=>({move:'e2e4'})})});
vm.runInContext(src+ `
(async()=>{
 $('mode').value='w';configure();$('confirm').onclick();
 assert.equal(Object.keys(game.loadouts.w).length,6);
 game.board[52].skill='swift'; game.board[19]=game.board[11];game.board[11]=null;
 game.board[27]=game.board[19];game.board[19]=null;
 game.rng=()=>0;
 let before=position(game);
 await playBot();
 assert.equal(game.turn,'b');assert(game.board[52]);assert(!game.board[36]);assert.equal(position(game).split(' ')[0],before.split(' ')[0]);
 assert(game.events.some(x=>x.includes('拒绝')));
})()`,ctx).then(()=>console.log('AI loadout and fear refusal passed')).catch(e=>{console.error(e);process.exitCode=1});
