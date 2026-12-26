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
    OUT.append({'id':i,'name':n,'ok':bool(ok),'detail':str(d)[:220]})
    print(('PASS ' if ok else 'FAIL ')+i+' | '+n+' | '+str(d)[:170])
b=cdp.Browser(); b.viewport(360,780,2,mobile=True)
b.preload("window.HESSETI_TOURS=false;window.HESSETI_DEMO=false;try{localStorage.clear()}catch(e){}")
b.go('file://'+B+'/index.html',2.8)
b.ev("(function(){var y=document.querySelector('[data-act=\"obSkip\"]');if(y)y.click();return 1})()"); time.sleep(0.5)
b.ev("(function(){window.__t.ACT.loadDemo();var y=document.querySelector('[data-act=\"confirmYes\"]');if(y)y.click();return 1})()"); time.sleep(1.0)

# المفتاح مقفول افتراضيًا
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 T.ACT.addGroup();
 var hints=document.querySelectorAll('.fhint').length;
 var helpBtn=!!document.querySelector('[data-act=helpAbs]');
 return JSON.stringify({defaultOff:!S.settings.fieldHelp,hints:hints,helpBtn:helpBtn});})()""")
time.sleep(0.3)
rec('H1','المفتاح مقفول افتراضيًا: مفيش شرح ولا زرار «؟»',r.get('defaultOff') and r.get('hints')==0 and not r.get('helpBtn'),r)

# تشغيل المفتاح → خمس سطور + زرار الشرح
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 for(var i=0;i<6;i++){try{T.ACT.closeModal()}catch(e){}}
 S.settings.fieldHelp=true;T.render();
 T.ACT.addGroup();
 var hints=Array.from(document.querySelectorAll('.fhint .fq')).map(function(e){return e.textContent});
 var oneLine=hints.map(function(_,i){var e=document.querySelectorAll('.fhint .fq')[i];return e.scrollWidth<=e.clientWidth+1});
 var helpBtn=!!document.querySelector('[data-act=helpAbs]');
 var ex=Array.from(document.querySelectorAll('.fhint .fx')).map(function(e){return e.textContent.slice(0,30)});
 return JSON.stringify({n:hints.length,oneLine:oneLine,helpBtn:helpBtn,first:hints[0],ex1:ex[0]});})()""")
time.sleep(0.3)
rec('H2','المفتاح شغال: خمس سطور شرح كلها في سطر واحد على 360',r.get('n')==5 and all(r.get('oneLine') or []) and r.get('helpBtn'),r)

# نص شيت «لو الطالب غاب» بالبلوكين
r=js(b,"""(function(){var T=window.__t;
 var btn=document.querySelector('[data-act=helpAbs]');if(!btn)return JSON.stringify({none:true});
 btn.click();
 var ovs=document.querySelectorAll('.ov');var top=ovs[ovs.length-1];
 var t=top?top.innerText:'';
 return JSON.stringify({hasTwo:t.indexOf('بالحصة')>=0&&t.indexOf('بالشهر')>=0,
   line:t.indexOf('بالحصة (50 ج): لو «آدم» غاب وما أخطرش، الـ50 بتتحسب عليه.')>=0,
   a:t.indexOf('ما أخطرتكش')>=0, b:t.indexOf('مش بتاخد حاجة')>=0, c:t.indexOf('مش بينقص')>=0});})()""")
time.sleep(0.4)
rec('H3','شيت «لو الطالب غاب» فيه البلوكين والنصوص المعتمدة',r.get('hasTwo') and r.get('line') and r.get('a') and r.get('b') and r.get('c'),r)
ok=sum(1 for x in OUT if x['ok'])
print('\nTOTAL %d/%d'%(ok,len(OUT)))
open('/tmp/suite7.json','w').write(json.dumps(OUT,ensure_ascii=False,indent=1))
b.close()
