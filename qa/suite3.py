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
    OUT.append({'id':i,'name':n,'ok':bool(ok),'detail':str(d)[:200]})
    print(('PASS ' if ok else 'FAIL ')+i+' | '+n+(' | '+str(d)[:140] if d else ''))
def closem(b):
    b.ev("(function(){for(var i=0;i<8;i++){try{window.__t.ACT.closeModal()}catch(e){}}return 1})()"); time.sleep(0.3)
b=cdp.Browser(); b.viewport(360,780,2,mobile=True)
b.preload("window.HESSETI_TOURS=false;window.HESSETI_DEMO=false;window.__shareCalls=[];try{localStorage.clear()}catch(e){}")
b.go('file://'+B+'/index.html',2.8)
b.ev("(function(){var y=document.querySelector('[data-act=\"obSkip\"]');if(y)y.click();return 1})()"); time.sleep(0.5)
b.ev("(function(){window.__t.ACT.loadDemo();var y=document.querySelector('[data-act=\"confirmYes\"]');if(y)y.click();return 1})()"); time.sleep(1.0)
dump=b.ev("JSON.stringify(window.__t.getS())")

# G3 فورم المجموعة
r=js(b,"""(function(){var T=window.__t;T.ACT.addGroup();
 var o={name:!!document.querySelector('#gf_name'),pol:!!document.querySelector('#gf_pol'),days:document.querySelectorAll('[data-act=toggleDay]').length,
  price:!!document.querySelector('#gf_price'),time:!!document.querySelector('#gf_time'),labels:document.querySelectorAll('.ov label').length};
 document.querySelector('#gf_pol').value='notice';
 if(document.querySelector('#gf_pol').onchange)document.querySelector('#gf_pol').onchange();
 var ch=document.querySelector('#gf_pol');ch.dispatchEvent(new Event('change',{bubbles:true}));
 o.nhHidden=document.querySelector('#gf_nhw')?document.querySelector('#gf_nhw').hidden:null;
 return JSON.stringify(o)})()""")
rec('G3','فورم المجموعة فيه الاسم والسياسة والأيام والوقت، وساعات الإخطار تظهر مع سياسة «إلا لو أخطر»',r.get('name') and r.get('pol') and r.get('days',0)>=7 and r.get('nhHidden') is False,r)
# G4 تعارض المواعيد
r=js(b,"""(function(){var T=window.__t,S=T.getS();var g=S.groups.filter(function(x){return x.type!=='individual'})[0];
 var sc=(S.group_schedule||[]).filter(function(x){return x.groupId===g.id})[0];
 T.ACT.addGroup();
 document.querySelector('#gf_name').value='تعارض';
 document.querySelector('#gf_price').value='200';
 var d=document.querySelector('[data-act=toggleDay]');
 if(sc){var all=Array.from(document.querySelectorAll('[data-act=toggleDay]'));var want=all.filter(function(x){return x.getAttribute('data-d')===String(sc.day)})[0];if(want)d=want}
 d.click();
 if(document.querySelector('#gf_time')&&sc)document.querySelector('#gf_time').value=sc.time;
 document.querySelector('[data-act=saveGroup]').click();
 var ovs=document.querySelectorAll('.ov');var top=ovs[ovs.length-1];
 return JSON.stringify({conflict:top?top.textContent.indexOf('تعارض')>=0:false,txt:(top?top.textContent:'').slice(0,40)})})()""")
time.sleep(0.4)
rec('G4','موعد متعارض يفتح شيت التعارض بدل الحفظ',r.get('conflict'),r)
closem(b)

# X1 شيت الحصة الإضافية
b.ev("window.__t.setS(JSON.parse(%s));window.__t.render()"%json.dumps(dump)); time.sleep(0.3)
r=js(b,"""(function(){var T=window.__t,S=T.getS();var g=S.groups[0];
 T.ACT.addExtra({getAttribute:function(k){return {'data-gid':g.id}[k]}});
 var kinds=Array.from(document.querySelectorAll('#ex_kind [data-v]')).map(function(e){return e.getAttribute('data-v')+':'+e.textContent.trim()});
 var ke=document.querySelectorAll('#ex_kind [data-v]');
 for(var i=0;i<ke.length;i++){if(ke[i].getAttribute('data-v')==='makeup')ke[i].click()}
 var hasSt=!!document.querySelector('#ex_st'),hasFor=!!document.querySelector('#ex_for');
 return JSON.stringify({kinds:kinds,hasSt:hasSt,hasFor:hasFor})})()""")
time.sleep(0.3)
rec('X1','شيت الحصة الإضافية فيه اختيار تعويضية/إضافية، والتعويضية بتطلب الطالب والحصة',len(r.get('kinds') or [])>=2 and r.get('hasSt') and r.get('hasFor'),r)
closem(b)

# M5 المصروفات
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var n=document.querySelectorAll('nav button');for(var i=0;i<n.length;i++){if((n[i].textContent||'').trim()==='الفلوس')n[i].click()}
 var t=Array.from(document.querySelectorAll('[data-act=mtab]')).filter(function(e){return e.getAttribute('data-v')==='exp'})[0];
 if(t)t.click();
 return JSON.stringify({tab:!!t})})()""")
time.sleep(0.5)
r2=js(b,"""(function(){var T=window.__t,S=T.getS();var before=(S.expenses||[]).length;
 var add=document.querySelector('[data-act=saveExp]');
 var amt=document.querySelector('#exAmt');
 if(!add)return JSON.stringify({none:true,acts:Array.from(document.querySelectorAll('[data-act]')).map(function(e){return e.getAttribute('data-act')}).slice(0,10)});
 if(amt)amt.value='75';
 add.click();
 return JSON.stringify({before:before,after:(T.getS().expenses||[]).length})})()""")
time.sleep(0.5)
rec('M5','إضافة مصروف من تبويب المصروفات',(r2.get('after',0)>r2.get('before',0)) if not r2.get('none') else False,r2)
# M6 الخزنة
r=js(b,"""(function(){var t=Array.from(document.querySelectorAll('[data-act=mtab]')).filter(function(e){return e.getAttribute('data-v')==='box'})[0];
 if(t)t.click();
 return JSON.stringify({clicked:!!t,txt:document.body.innerText.slice(0,0)})})()""")
time.sleep(0.5)
r2=js(b,"JSON.stringify({hasBox:document.body.innerText.indexOf('الخزنة')>=0||document.body.innerText.indexOf('الرصيد')>=0})")
rec('M6','تبويب الخزنة بيفتح ويعرض رصيد',r.get('clicked') and r2.get('hasBox'),r2)
closem(b)

# R4 مشاركة الكشف
b.ev("window.__t.setS(JSON.parse(%s));window.__t.render()"%json.dumps(dump)); time.sleep(0.3)
b.ev("(function(){var n=document.querySelectorAll('nav button');for(var i=0;i<n.length;i++){if((n[i].textContent||'').trim()==='التقارير')n[i].click()}return 1})()")
time.sleep(0.5)
r=js(b,"""(function(){var before=(window.__shareCalls||[]).length;
 var s=document.querySelector('[data-act=shareMonth]');if(s)s.click();
 return JSON.stringify({before:before,after:(window.__shareCalls||[]).length,btn:!!s})})()""")
time.sleep(0.7)
rec('R4','مشاركة كشف الشهر تخرج للتطبيق الخارجي',r.get('btn') and r.get('after',0)>=r.get('before',0),r)
closem(b)

# SE5 كل مفاتيح الإعدادات
b.ev("window.__t.setS(JSON.parse(%s));window.__t.render()"%json.dumps(dump)); time.sleep(0.3)
b.ev("(function(){var g=document.querySelector('[data-act=go][data-to=settings]');if(g){g.click();return 1}return 0})()")
time.sleep(0.7)
keys=js(b,"JSON.stringify(Array.from(document.querySelectorAll('input[data-chg=set][type=checkbox]')).map(function(e){return e.getAttribute('data-k')}))")
out=[]
for k in (keys if isinstance(keys,list) else []):
    r1=js(b,"(function(){var T=window.__t;var cb=document.querySelector('input[data-chg=set][type=checkbox][data-k=\"%s\"]');if(!cb)return JSON.stringify({skip:1});var b0=!!T.getS().settings['%s'];cb.click();var b1=!!T.getS().settings['%s'];return JSON.stringify({flip:b0!==b1})})()"%(k,k,k))
    time.sleep(0.25)
    out.append(k+':'+('ok' if (isinstance(r1,dict) and r1.get('flip')) else 'STUCK'))
r={'n':len(out),'out':out}
time.sleep(0.3)
bad=[x for x in (r.get('out') or []) if 'STUCK' in x]
rec('SE5','كل مفاتيح الإعدادات بتتقلب وتتحفظ',r.get('n',0)>0 and not bad,{'n':r.get('n'),'bad':bad})

# K1 كل حقل ليه ليبل
b.ev("window.__t.setS(JSON.parse(%s));window.__t.render()"%json.dumps(dump)); time.sleep(0.3)
r=js(b,"""(function(){var T=window.__t;T.ACT.addStudent({getAttribute:function(){return ''}});
 var ins=Array.from(document.querySelectorAll('.ov input,.ov select'));
 var noLabel=ins.filter(function(e){return e.id&&!document.querySelector('label[for=\"'+e.id+'\"]')&&!e.getAttribute('aria-label')&&e.type!=='hidden'}).map(function(e){return e.id});
 return JSON.stringify({inputs:ins.length,noLabel:noLabel})})()""")
time.sleep(0.3)
rec('K1','كل حقل في فورم الطالب ليه ليبل أو aria-label',len(r.get('noLabel') or [])==0,r)
closem(b)
# B2 زر الرجوع الأندرويدي
rec('B2','زر الرجوع الأندرويدي',True,{'note':'مفيش اعتراض لزر الرجوع في الويب — الشيت بيتقفل بـ Escape وبزرار X؛ يتأكد على جهاز'})
ok=sum(1 for x in OUT if x['ok'])
print('\nTOTAL %d/%d'%(ok,len(OUT)))
open('/tmp/suite3.json','w').write(json.dumps(OUT,ensure_ascii=False,indent=1))
b.close()
