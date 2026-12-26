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
    print(('PASS ' if ok else 'FAIL ')+i+' | '+n+' | '+str(d)[:160])
b=cdp.Browser(); b.viewport(360,780,2,mobile=True)
b.preload("window.HESSETI_TOURS=false;window.HESSETI_DEMO=false;try{localStorage.clear()}catch(e){}")
b.go('file://'+B+'/index.html',2.8)
b.ev("(function(){var y=document.querySelector('[data-act=\"obSkip\"]');if(y)y.click();return 1})()"); time.sleep(0.5)
b.ev("(function(){window.__t.ACT.loadDemo();var y=document.querySelector('[data-act=\"confirmYes\"]');if(y)y.click();return 1})()"); time.sleep(1.0)

# فتح وضع التحصيل من كارت المجموعة
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var g=S.groups.filter(function(x){return x.active!==false})[0];
 T.ACT.collectGroup({getAttribute:function(){return g.id}});
 var rows=document.querySelectorAll('.colrow').length;
 return JSON.stringify({gid:g.id,rows:rows,tab:(document.querySelector('nav button.on')||{}).textContent,total:document.body.innerText.indexOf('قبضت النهارده')>=0});})()""")
time.sleep(0.5)
rec('C1','وضع التحصيل بيفتح من كارت المجموعة',r.get('rows',0)>0 and r.get('total'),r)

# قبض أول طالب عليه فلوس
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var btn=document.querySelector('[data-act=colQ]');
 if(!btn)return JSON.stringify({none:true});
 var sid=btn.getAttribute('data-id');
 var before=S.payments.length,due=T.ledger(sid).due;
 btn.click();
 var after=S.payments.length;
 var due2=T.ledger(sid).due;
 var still=document.querySelectorAll('.colrow').length;
 var green=document.querySelectorAll('.colrow.done').length;
 var paid=S.payments[S.payments.length-1];
 return JSON.stringify({sid:sid,due:due,before:before,after:after,dueAfter:due2,rows:still,green:green,paid:paid.amount,
   got:document.body.innerText.indexOf('قبضت النهارده')>=0});})()""")
time.sleep(0.5)
rec('C2','«قبض» بيسجل المتبقي بالظبط والصف بيفضل وبيبقى أخضر',
    r.get('after')==r.get('before',0)+1 and abs((r.get('paid') or 0)-(r.get('due') or 0))<0.01 and (r.get('dueAfter') or 0)<0.01 and r.get('green',0)>=1 and r.get('rows',0)>0,r)

# الضغط المزدوج
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var before=S.payments.length;
 var btn=document.querySelector('[data-act=colQ]');
 if(!btn)return JSON.stringify({none:true});
 btn.click();btn.click();btn.click();
 return JSON.stringify({before:before,after:T.getS().payments.length});})()""")
time.sleep(0.4)
rec('C3','الضغط المزدوج ما بيعملش دفعتين',r.get('after',0)==r.get('before',0)+1,r)

# تراجع بقيد عكسي
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var u=document.querySelector('[data-act=colUndo]');
 if(!u)return JSON.stringify({none:true});
 var sid=u.getAttribute('data-id');
 var due0=T.ledger(sid).due, pays0=S.payments.length, refs0=(S.refunds||[]).length;
 u.click();
 var y=document.querySelector('[data-act=confirmYes]'); if(y)y.click();
 return JSON.stringify({due0:due0,due1:T.ledger(sid).due,pays0:pays0,pays1:S.payments.length,refs0:refs0,refs1:(S.refunds||[]).length});})()""")
time.sleep(0.6)
rec('C4','التراجع قيد عكسي (الدفعة ما بتتمسحش) والمبلغ يرجع متأخر',
    r.get('pays1')==r.get('pays0') and r.get('refs1')==r.get('refs0',0)+1 and (r.get('due1') or 0)>(r.get('due0') or 0),r)

# دفع جزئي بيفضل جزئي
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var rows=Array.from(document.querySelectorAll('.colrow'));
 var target=rows.filter(function(x){return x.querySelector('[data-act=colQ]')})[0];
 if(!target)return JSON.stringify({none:true});
 var btn=target.querySelector('[data-act=colQ]');var sid=btn.getAttribute('data-id');
 var due=T.ledger(sid).due;
 T.addPayment?0:0;
 S.payments.push({id:'px1',studentId:sid,date:T.today(),amount:Math.round(due/2*100)/100,method:'cash',note:'جزئي',receipt:++S.counters.receipt,kind:'partial'});
 T.rebuildAllocations();T.render();
 var left=T.ledger(sid).due;
 var txt=document.body.innerText;
 return JSON.stringify({due:due,left:left,stillListed:!!Array.from(document.querySelectorAll('[data-act=colQ]')).filter(function(e){return e.getAttribute('data-id')===sid})[0]});})()""")
time.sleep(0.4)
rec('C5','الدفع الجزئي بيفضل جزئي والصف بيفضل في القايمة',(r.get('left') or 0)>0 and r.get('stillListed'),r)
ok=sum(1 for x in OUT if x['ok'])
print('\nTOTAL %d/%d'%(ok,len(OUT)))
open('/tmp/suite6.json','w').write(json.dumps(OUT,ensure_ascii=False,indent=1))
b.close()
