import json, sys, time
sys.path.insert(0,'/workspace/qa')
import cdp
B='/workspace/qa/site-test2'; OUT=[]
def js(b,e):
    r=b.ev(e)
    if isinstance(r,dict) and '__error' in r: return {'__error':r['__error']}
    try: return json.loads(r)
    except Exception: return r
def rec(i,n,ok,d=''):
    OUT.append({'id':i,'name':n,'ok':bool(ok),'detail':str(d)[:240]})
    print(('PASS ' if ok else 'FAIL ')+i+' | '+n+' | '+str(d)[:200])
b=cdp.Browser(); b.viewport(360,780,2,mobile=True)
b.preload("window.HESSETI_TOURS=false;window.HESSETI_DEMO=false;try{localStorage.clear()}catch(e){}")
b.go('file://'+B+'/index.html',2.8)
b.ev("(function(){var y=document.querySelector('[data-act=\"obSkip\"]');if(y)y.click();return 1})()"); time.sleep(0.5)
b.ev("(function(){window.__t.ACT.loadDemo();var y=document.querySelector('[data-act=\"confirmYes\"]');if(y)y.click();return 1})()"); time.sleep(1.0)

# G1: سطر الحالة مطابق للمفتاح في كل المفاتيح
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 S.settings.payRemind=true;S.settings.remindMin=15;S.settings.alertAfter=3;
 var g=S.groups.filter(function(x){return x.active!==false&&x.type!=='individual'})[0];
 g.payRemind=null;g.remindMin=null;g.alertAfter=null;
 T.ACT.editGroup({getAttribute:function(){return g.id}});
 var rows=Array.from(document.querySelectorAll('.feat'));
 var out=rows.map(function(r){
   var cb=r.querySelector('input[type=checkbox]'),st=r.querySelector('.feat-st');
   return {k:r.getAttribute('data-k'),on:cb?cb.checked:null,txt:st?st.textContent:''};});
 var ok=out.every(function(x){return (x.on?'مفعّل':'مقفول')===x.txt.slice(0,5)||x.txt.indexOf(x.on?'مفعّل':'مقفول')===0});
 var inhTxt=out.every(function(x){return x.txt.indexOf('زي الإعدادات')>0});
 return JSON.stringify({rows:out.length,ok:ok,inhTxt:inhTxt,sample:out});})()""")
time.sleep(0.4)
rec('G1','سطر حالة الميزة مطابق للمفتاح ومكتوب «زي الإعدادات»', r.get('rows')==3 and r.get('ok') and r.get('inhTxt'), r)

# G2: بعد التعديل بيقول «خاص بالمجموعة»
r=js(b,"""(function(){var T=window.__t;
 var cb=document.getElementById('ff_remind');
 cb.checked=false;T.ACT.featTog(cb);
 var row=document.getElementById('fr_remind');
 var st=row.querySelector('.feat-st').textContent;
 var rb=row.querySelector('[data-act=featReset]');
 var hidden=rb?rb.hidden:null;
 T.ACT.featReset(rb);
 var st2=row.querySelector('.feat-st').textContent;
 return JSON.stringify({after:st,resetBtnHidden:hidden,back:st2});})()""")
time.sleep(0.3)
rec('G2','لما المدرس يغيّر: «خاص بالمجموعة»، ولما يرجّع: «زي الإعدادات»',
    'خاص بالمجموعة' in (r.get('after') or '') and r.get('resetBtnHidden') is False and 'زي الإعدادات' in (r.get('back') or ''), r)

# G3: الرقمين في النهارده بأسماء مختلفة وواضحة
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 S.settings.payRemind=true;S.settings.payDay=1;S.settings.payRemindDays=0;
 S.groups.forEach(function(g){if(g.type!=='individual'){g.payDay=1;g.payRemindDays=0}});
 T.closeModal();T.ui.tab='today';T.render();
 var t=document.body.innerText;
 return JSON.stringify({card:t.indexOf('متأخرات طلبة النهارده')>=0,
   banner:t.indexOf('تحصيل الشهر متأخر')>=0||t.indexOf('تحصيل المجموعة متأخر')>=0,
   groupsWord:/مجموعات|المجموعة دي/.test(t)});})()""")
time.sleep(0.4)
rec('G3','كارت النهارده والبانر بأسماء نطاق مختلفة وواضحة',
    r.get('card') and r.get('banner') and r.get('groupsWord'), r)

ok=sum(1 for x in OUT if x['ok'])
print('\nTOTAL %d/%d'%(ok,len(OUT)))
json.dump(OUT,open('/workspace/qa/suite10_out.json','w'),ensure_ascii=False)
b.close()
