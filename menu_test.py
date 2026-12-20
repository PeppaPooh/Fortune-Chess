"""Check responsive menus, radio groups and a complete setup in real Chrome."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

script = """
<script>
(async()=>{
 const check=(condition,message)=>{if(!condition)throw Error(message)};
 applyLanguage('en');
 check($('home').offsetWidth&&!$('modeScreen').offsetWidth,'main menu');
 check($('homeTitle').textContent==='Fortune Chess','title');
 check($('rulesBtn').offsetWidth&&$('languages').offsetWidth,'header controls');
 check(document.documentElement.scrollWidth<=innerWidth,'home overflow');
 check(!document.getElementById('editVoices'),'editor shortcut in chronicle');
 $('workshop').click();
 check($('editor').open,'workshop');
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
 game.winner='draw';
 game.events.push(REPETITION_EVENT);
 render();
 check(!stars.size&&!$('rank2000').querySelector('.star'),'draw earned a star');
 openResult();
 for(const code of Object.keys(locales)){
  applyLanguage(code);
  check($('result').open && $('resultTitle').textContent===L('draw'),code+' draw');
  check($('resultReason').textContent===L('repetition'),code+' reason');
  check($('result').matches(':lang('+code+')'),code+' language');
  check($('showResult').textContent===L('showResult'),code+' result button');
 }
 $('newGame').click();
 applyLanguage('en');
 $('botChoice').disabled=false;
 $('botChoice').click();
 $('modeNext').click();
 await $('modeNext').onclick();
 game.winner='w';
 render();
 check(stars.size===1&&stars.has('2000:w:chess960:fortune'),'win by player color and modes');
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
 document.title='PASS';
})().catch(e=>document.title='FAIL '+e.message);
</script>
"""

with TemporaryDirectory() as tmp:
    test = Path(tmp) / 'menu.html'
    html = Path('fortune-chess.html').read_text(encoding='utf-8')
    test.write_text(html.replace('</html>', script + '</html>'), encoding='utf-8')
    for width in (390, 820, 1280):
        result = subprocess.run(['google-chrome', '--headless', '--disable-gpu', '--no-first-run',
                                 '--user-data-dir=' + tmp + '/profile-' + str(width), f'--window-size={width},940',
                                 '--dump-dom', test.as_uri()], capture_output=True, text=True, timeout=35, check=True)
        title = result.stdout.split('<title>')[-1].split('</title>')[0]
        assert title == 'PASS', (width, title[:150])
        print('Menu passed at', width)
