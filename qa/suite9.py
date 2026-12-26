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

# P1: مفيش input نوعه date/time في أي شيت، والمنتقي عربي
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var g=S.groups.filter(function(x){return x.active!==false})[0];
 T.ACT.editGroup({getAttribute:function(){return g.id}});
 var native=document.querySelectorAll('#modalRoot input[type=date],#modalRoot input[type=time]').length;
 var inp=document.getElementById('gf_time');
 (inp.__btn||inp).click();
 var pk=document.querySelector('.apick');
 var months=document.querySelector('.apick .ahead');
 var hh=document.querySelectorAll('.apick [data-h]').length;
 return JSON.stringify({native:native,picker:!!pk,title:months?months.textContent.trim():'',hours:hh,val:inp?inp.value:''});})()""")
time.sleep(0.4)
rec('P1','حقل الوقت بقى منتقي عربي (24 ساعة) مش منتقي النظام', r.get('native')==0 and r.get('picker') and r.get('hours')==24, r)

# P2: اختيار وقت بيغيّر القيمة
r=js(b,"""(function(){var T=window.__t;
 var btns=document.querySelectorAll('.apick [data-h]');
 if(!btns.length)return JSON.stringify({none:true});
 btns[20].click();
 var mbtn=document.querySelectorAll('.apick [data-mi]');
 if(mbtn.length)mbtn[3].click();
 var inp=document.getElementById('gf_time');
 return JSON.stringify({val:inp.value,closed:!document.querySelector('.apick')});})()""")
time.sleep(0.3)
rec('P2','اختيار الساعة والدقيقة بيتكتب في الخانة بالصيغة الصح', bool(r.get('val')) and ':' in (r.get('val') or ''), r)

# P3: منتقي التاريخ بالعربي
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var inp=document.getElementById('nt_d');
 if(!inp){T.ACT.payFor({getAttribute:function(){return S.students[0].id}});
   inp=document.getElementById('payDate');}
 if(!inp)return JSON.stringify({none:true});
 (inp.__btn||inp).click();
 var pk=document.querySelector('.apick');
 var nav=pk?pk.querySelector('.anav b'):null;
 var days=pk?pk.querySelectorAll('[data-d]').length:0;
 var lbl=nav?nav.textContent.trim():'';
 return JSON.stringify({picker:!!pk,month:lbl,days:days});})()""")
time.sleep(0.4)
rec('P3','منتقي التاريخ عربي: اسم الشهر عربي وأيام الشهر', r.get('picker') and r.get('days',0)>=28 and any(x in (r.get('month') or '') for x in ['يناير','فبراير','مارس','أبريل','مايو','يونيو','يوليو','أغسطس','سبتمبر','أكتوبر','نوفمبر','ديسمبر']), r)
b.ev("(function(){var x=document.querySelector('.apick .ahead [data-x]');if(x)x.click();var c=document.querySelector('[data-act=closeModal]');return 1})()")

# P4: زر الرجوع يقفل الشيت
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 T.closeModal();
 T.openModal('اختبار',function(){return '<p>اختبار</p>'});
 var open1=!!document.querySelector('#modalRoot .sheet');if(!open1)open1=(document.querySelectorAll('#modalRoot .ov').length>0);
 var h1=window.HessetiBack?window.HessetiBack():false;
 var open2=(document.querySelectorAll('#modalRoot .ov').length>0);
 return JSON.stringify({open1:open1,handled:h1,open2:open2});})()""")
time.sleep(0.4)
rec('P4','زر الرجوع الأندرويدي بيقفل الشيت المفتوح بدل ما يخرج من التطبيق', r.get('open1') and r.get('handled') and not r.get('open2'), r)

# P5: الفيد الشامل اتشال (تاب واحد بس عليه tab-in)
r=js(b,"""(function(){var T=window.__t;
 var a=document.querySelectorAll('.screen-in.tab-in').length;
 T.ui.tab='students';T.render();
 var b1=document.querySelectorAll('.screen-in.tab-in').length;
 T.render();
 var c=document.querySelectorAll('.screen-in.tab-in').length;
 var pill=!!document.querySelector('.navpill');
 return JSON.stringify({initial:a,onChange:b1,noChange:c,pill:pill});})()""")
time.sleep(0.3)
rec('P5','الفيد بس عند تغيير التاب + شريط متحرك تحت التاب', r.get('onChange')==1 and r.get('noChange')==0 and r.get('pill'), r)

# P6: احترام تقليل الحركة
r=js(b,"""(function(){var css=Array.from(document.querySelectorAll('style')).map(function(s){return s.textContent}).join('\\n');
 return JSON.stringify({rm:css.indexOf('prefers-reduced-motion')>=0});})()""")
time.sleep(0.2)
rec('P6','في احترام لإعداد «تقليل الحركة»', r.get('rm'), r)

ok=sum(1 for x in OUT if x['ok'])
print('\nTOTAL %d/%d'%(ok,len(OUT)))
json.dump(OUT,open('/workspace/qa/suite9_out.json','w'),ensure_ascii=False)
b.close()
