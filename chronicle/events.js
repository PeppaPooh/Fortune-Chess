// Save v5. Snapshot identities before a mutation, never hold live board objects.
function participant(p){
 if(!p)return null;
 const {id,type,color,skill,home}=p;
 return {id,type,color,skill,home};
}
const REPETITION_EVENT=Object.freeze({type:'end',reason:'repetition',winner:'draw'});
const repeated=e=>e?.type==='end'&&e.reason==='repetition';
const eventTypes=new Set([
 'attempt','move','castle','capture','enPassant','skill','roll','flight','refusal',
 'offer','blocked','defect','swift','resume','cancel','pass','promotion','revival',
 'occupied','end','timeout','fallback','bot','legacy'
]);
function validEvent(e){
 if(!e||!eventTypes.has(e.type)||e.type!=='legacy'&&e.raw!=null)return false;
 for(const k of ['actor','target','source','rook']){
  const p=e[k];
  if(p==null||e.type==='bot')continue;
  if(typeof p.id!=='string'||!p.id||!Object.hasOwn(TYPES,p.type)||!['w','b'].includes(p.color)||
     !Object.hasOwn(SKILLS,p.skill)||!isSquare(p.home))return false;
 }
 if(e.type==='end')return ['king','resigned','agreed','repetition'].includes(e.reason)&&['w','b','draw'].includes(e.winner);
 for(const key of ['from','to','at','guard','victim','home','rookFrom','rookTo']){
  if(e[key]!=null&&!isSquare(e[key]))return false;
 }
 if(e.type==='skill')return Object.hasOwn(RULES,e.skill)&&isSquare(e.at);
 if(e.type==='blocked')return ['none','brave','inspire','brutal'].includes(e.cause);
 if(['attempt','move','capture','enPassant','castle','refusal','flight','swift'].includes(e.type))
  return !!e.actor&&isSquare(e.from)&&isSquare(e.to);
 if(e.type==='roll')return Object.hasOwn(RULES,e.skill)&&Number.isInteger(e.die)&&e.die>=1&&e.die<=6&&typeof e.hit==='boolean';
 if(e.type==='promotion')return isPromotion(e.piece)&&Object.hasOwn(SKILLS,e.skill);
 if(e.type==='offer')return Number.isInteger(e.count)&&e.count>0&&e.count<=64;
 if(e.type==='revival')return isSquare(e.home);
 if(e.type==='timeout')return ['w','b'].includes(e.color);
 if(e.type==='legacy')return typeof e.raw==='string';
 return true;
}

// Existing archives retain their original technical log. No second director.
function importedEvent(raw){
 if(typeof raw!=='string')return raw;
 if(raw==='三次重复局面，和局')return REPETITION_EVENT;
 if(/^BONK:[wb]$/.test(raw))return {type:'timeout',color:raw.at(-1)};
 const die=raw.match(/(?:掷出|🎲)\s*([1-6])/);
 return {type:'legacy',raw,...(die?{die:+die[1]}:{})};
}
function legacyMessage(s){
 if(s==='BONK:w'||s==='BONK:b')return '⏳ '+teamName(s.at(-1))+' · '+menu(11);
 if(lang==='zh')return s;
 const fixed={'既怕死又受到惊吓，进攻者被移出棋盘':'removed','拒绝执行，消耗本次行动':'refused','迅捷：目标可抢先行动一次；也可以放弃':'extra','先知初始格被占，移除':'blocked','原吃子继续结算（不重复怕死、劝降）':'continueMove','原目标已逃离或进攻者离场，原吃子取消':'cancelMove','标准棋无可用建议，按吃子价值和安全性选择':'fallback','双方王均离场，和局':'draw','白方获胜':'winW','黑方获胜':'winB'};
 if(Object.hasOwn(fixed,s))return L(fixed[s]);
 let m;
 if(m=s.match(/^(.+) 尝试 (.+)$/))return pieceText(m[1])+' · '+L('attempt')+' · '+m[2];
 if(m=s.match(/^(.+)尝试劝降(.+)，共 (\d+) 枚/))return pieceText(m[1])+' → '+pieceText(m[2])+' · '+L('surrender')+' × '+m[3]+(s.includes('善辩')?' × 2 · '+L('eloquent'):'');
 if(m=s.match(/^劝降成功，(.+)改为替(白方|黑方)/))return pieceText(m[1])+' · '+L('converted')+' '+teamName(m[2]==='白方'?'w':'b');
 if(s.endsWith('不进行劝降。')){
   const cause=['brutal','brave','inspire'].find(k=>s.includes(RULES[k][0]));
   return [L('prevented'),cause&&L(cause),...(s.match(/[a-h][1-8]/g)||[])].filter(Boolean).join(' · ');
 }
 if(m=s.match(/^(.+)被吃$/))return pieceText(m[1])+' · '+L('captured');
 if(s.startsWith('先知回归'))return L('prophet')+' · '+L('returned')+' '+s.slice(-2);
 if(s.startsWith('升变为'))s=L('promote')+' '+pieceText(s[3])+s.slice(4);
 for(const [k,[name]] of Object.entries(RULES))s=s.replaceAll(name,L(k));
 return s.replace('掷出',L('roll')).replace('未生效',L('no')).replace('生效',L('yes'))
 .replace('因'+L('brutal')+'必定'+L('fear'),L('brutal')+' → '+L('yes'))
 .replace('备用走法',L('fallback')).replace('直接吃王',L('captured')+' · '+pieceName('k'));
}
