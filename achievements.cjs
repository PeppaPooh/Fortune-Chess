// Exercise the shipped inline script. Use actual moves for event generation,
// small event sequences for rare combinations and exact turn boundaries.
const {runGame}=require('./game-test.cjs');
runGame(`
{
assert.equal(Object.keys(medals).length,122);
assert.equal(Object.values(medals).filter(([,hidden])=>hidden).length,64);
for(lang of Object.keys(locales)){
 assert.equal(medalText[lang].categories.length,9);
 for(const id of Object.keys(medals))assert(medalText[lang][id].every(v=>v.trim()));
 for(const name of careerKeys)assert(careerLabel(name));
}
for(const s of ["yes i'm sure","YeS, I’m Sure!","YES IM SURE"])assert(validReset(s));
for(const s of ['yes','no','yes i am sure','not yes im sure','yes im sure1'])assert(!validReset(s));
const key='1500:w:standard:classic';
function result(key,result='w',skills=[],found={}){
 return {id:'a'.repeat(32),key,result,ply:44,time:100,skills,found};
}
function has(t,...nums){
 for(const n of nums)assert(t.found[medalId(n)],'expected '+medalId(n));
}
function lacks(t,...nums){
 for(const n of nums)assert(!t.found[medalId(n)],'unexpected '+medalId(n));
}
let state=freshProfile([key]);
assert.equal(state.stars[key],1);assert(!state.stats[key]);
for(const r of 'wwwwld')state=applyChange(state,result(key,r));
assert.equal(state.stars[key],3);
assert.equal(state.stats[key].join(),'4,1,1');
state=applyChange(state,{clear:'stars'});
assert(!state.stars[key]&&state.wins.includes(key));
state=applyChange(state,{clear:'awards'});
assert.equal(state.stats[key].join(),'4,1,1');assert.equal(state.wins.length,0);
for(const rank of originalRanks)for(const color of ['w','b'])for(const mode of ['classic','fortune']){
 assert(!state.awards[medalId(120)]);
 state=applyChange(state,result([rank,color,'standard',mode].join(':'),'w',['brave']));
}
has({found:state.awards},3,115,116,117,118,119,120);
lacks({found:state.awards},114,121);
for(const c of ['w','b'])for(const m of ['classic','fortune'])
 state=applyChange(state,result('600:'+c+':chess960:'+m,'w',Object.keys(SKILLS)));
has({found:state.awards},114,121);
const lost=result('600:w:standard:classic','l');
for(const r of ['l','l','d','l','l'])state=applyChange(state,{...lost,result:r});
lacks({found:state.awards},122);
state=applyChange(state,lost);has({found:state.awards},122);
const cleared=applyChange(state,{clear:'awards'});
assert(!cleared.streak&&!cleared.skills.length&&!cleared.wins.length);
assert.deepEqual(cleared.stats,state.stats);assert.deepEqual(cleared.stars,state.stars);

// A real capture and promotion must use pre-move identity and skill.
const fixture=new Engine(()=>.99);
const army=skill=>Object.fromEntries(Object.keys(TYPES).map(t=>[t,skill]));
fixture.start({w:army('brutal'),b:army('prophet')});
const opening=structuredClone(fixture.board);
const piece=(id,props={})=>({...opening.find(p=>p?.id===id),...props});
const match=()=>new MatchAwards(opening,'w',1500,null,false,'b'.repeat(32));
const tracker=match();
fixture.facts=[];
fixture.board[9]=piece('wp1',{moved:true});
fixture.board[49]=null;
fixture.board[0]=piece('bq3');fixture.board[3]=null;
assert(fixture.command(9,0,'n'));
tracker.step({...takeFrame(fixture),facts:fixture.facts});
has(tracker,1,40,74,76,77,78);
lacks(tracker,75,80,95);
assert.equal(fixture.board[0].type,'n');
assert.equal(fixture.facts[0].p.type,'p');
const pawn=piece('wp0'),king=piece('wk4'),queen=piece('wq3');
const enemy=piece('bp0'),blackKing=piece('bk4'),blackQueen=piece('bq3');
const capture=(p,q,bonus=false)=>({kind:'capture',p,q,bonus});
const defect=(p,q)=>({kind:'defect',p,q,queen:true,lead:-20});
const revive=(p,q)=>({kind:'revival',p,q});
const turn=(t,ply,facts=[],board=opening)=>t.step({ply,facts,board,fx:[]});
const finish=(t,board,winner='w',ply=22,resigned=null)=>t.finish({board,winner,ply,resigned});
for(const [i,id] of ['wp0','wk4','wn1','wb2','wr0','wq3'].entries()){
 const t=match();
 turn(t,1,[capture(piece(id),blackKing)]);
 finish(t,[king,queen], 'w',1);
 has(t,7,8+i,86,94,113);
 lacks(t,93);
}
const switched=match(),traitor={...pawn,color:'b'},ally={...enemy,color:'w'};
turn(switched,1,[defect(pawn,enemy)]);
turn(switched,2,[defect(blackQueen,ally)]);
turn(switched,4,[capture(enemy,pawn)]);
has(switched,20,21,23,36,38);
turn(switched,5,[defect(queen,enemy),capture(ally,blackKing)]);
has(switched,22,24,29);
const betrayal=match();
turn(betrayal,2,[defect(enemy,pawn)]);
turn(betrayal,4,[capture(traitor,queen),capture(traitor,piece('wp2')),capture(traitor,king)]);
has(betrayal,25,26,30,31,47,101,102);
const prophet=match();
turn(prophet,2,[capture(enemy,king),revive(enemy,king)]);
turn(prophet,3,[capture(king,enemy)]);
turn(prophet,4,[capture(blackQueen,king),revive(blackQueen,king)]);
turn(prophet,5,[capture(king,blackKing)],[king]);
finish(prophet,[king],'w',5);
has(prophet,6,63,64,65,66,67,69,70,71,84,85);
const swift=match();
turn(swift,2,[capture(pawn,blackQueen,true)]);
has(swift,59,62);lacks(swift,60);
const double=match();
turn(double,1,[capture(queen,enemy)]);
turn(double,2,[capture(pawn,blackQueen,true)]);
has(double,60);
const different=match();
turn(different,1,[capture(queen,enemy)]);
turn(different,4,[capture(pawn,blackQueen,true)]);
lacks(different,60);
const fear=match();
const refusal=(p,q,source,kind='refusal')=>({kind,p,q,sources:[source],dread:true,guarded:true});
turn(fear,2,[refusal(blackQueen,king,pawn)]);
turn(fear,4,[refusal(enemy,king,pawn)]);
turn(fear,6,[refusal(blackKing,king,pawn)]);
has(fear,48,50,51,58);
turn(fear,7,[refusal(king,enemy,blackKing)]);
turn(fear,9,[refusal(king,enemy,blackKing),refusal(pawn,enemy,blackKing)]);
turn(fear,10,[defect(enemy,queen)]);
turn(fear,11,[refusal(pawn,enemy,blackKing,'flight')]);
has(fear,42,43,52,53,54,55);lacks(fear,57);
const oldQueen=match();
turn(oldQueen,2,[capture(enemy,queen),revive(enemy,queen)]);
lacks(oldQueen,92);
turn(oldQueen,3,[{kind:'promotion',p:pawn,type:'q'}]);
has(oldQueen,92);
const prophetPawn=piece('wp0',{skill:'prophet'});
const source=opening.map(p=>p?.id===prophetPawn.id?prophetPawn:p);
const homecoming=new MatchAwards(source,'w',600,null,false,'c'.repeat(32));
turn(homecoming,2,[defect(enemy,prophetPawn)]);
turn(homecoming,3,[capture(queen,traitor),revive(queen,traitor)]);
has(homecoming,33,35,68);
const major=match();
turn(major,2,[capture(enemy,queen)]);
turn(major,4,[defect(enemy,piece('wr0'))]);
lacks(major,99);
turn(major,5,[refusal(piece('wr7'),enemy,blackKing,'flight')]);
has(major,99);
const material=match();
const lead=[king,queen,piece('wr0'),piece('wr7'),pawn,blackKing];
turn(material,10,[],lead);
lacks(material,103);
turn(material,11,[],[...lead,piece('wp1')]);
has(material,103);
turn(material,12,[],[king,blackKing,blackQueen,piece('br0'),piece('br7'),piece('bp1'),enemy]);
turn(material,14,[],[king,queen,pawn,blackKing]);
has(material,104,109);
finish(material,[king,queen,pawn],'b',14,'w');
lacks(material,106,108,112);
const end=match();
turn(end,149);lacks(end,111);
turn(end,150);has(end,111);
finish(end,[king,pawn],'w',150);
has(end,87,93,110);lacks(end,113);
const pending=match();
pending.step({board:[king],pending:{},ply:149,facts:[],fx:[{k:'swift'}]});
lacks(pending,84,111);
finish(pending,[king,pawn,piece('wp2')]);
has(pending,88);lacks(pending,95);
const quiet=match();
turn(quiet,2);
finish(quiet,opening);
has(quiet,95,96);

// Save/resume preserves match identity and evidence. Merely reviewing is inert.
configure('b');$('confirm').onclick();
game.rng=()=>.99;
for(const [a,b] of [[52,36],[11,27],[36,27]])assert(game.command(a,b));
assert(profile.awards[medalId(1)]);
const before=JSON.stringify(profile),save=JSON.parse(JSON.stringify(record()));
assert(save.matchId&&save.frames[3].facts.some(f=>f.kind==='capture'));
openSaved(decode(save));seek(0);seek(2);
assert.equal(JSON.stringify(profile),before);
$('resume').onclick();
assert.equal(game.tracker.id,save.matchId);
assert.equal(game.tracker.captures,1);
assert.equal(JSON.stringify(profile),before);
$('resign').onclick();render();render();
assert.equal(profile.stats[key].join(),'0,1,0');
$('newGame').onclick();configure();$('confirm').onclick();$('confirm').onclick();
assert(!game.tracker);
}
`);
console.log('Achievement events, mastery, records and resets passed');
