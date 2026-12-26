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
    OUT.append({'id':i,'name':n,'ok':bool(ok),'detail':str(d)[:300]})
    print(('PASS ' if ok else 'FAIL ')+i+' | '+n+' | '+str(d)[:240])
b=cdp.Browser(); b.viewport(360,800,2,mobile=True)
b.preload("window.HESSETI_TOURS=false;window.HESSETI_DEMO=false;try{localStorage.clear()}catch(e){}")
b.go('file://'+B+'/index.html',2.8)
b.ev("(function(){var y=document.querySelector('[data-act=\"obSkip\"]');if(y)y.click();return 1})()"); time.sleep(0.4)
b.ev("(function(){window.__t.ACT.loadDemo();var y=document.querySelector('[data-act=\"confirmYes\"]');if(y)y.click();return 1})()"); time.sleep(1.0)

# M8: migration — pre-1.3.49 state with payRemind:false must turn the reminder on once
r=js(b,"""(function(){var T=window.__t;
 var old=JSON.parse(JSON.stringify(T.getS()));
 delete old.setv; old.settings.payRemind=false;
 var m1=T.migrate(old);
 var now=T.migrate({v:1,setv:1,settings:{payRemind:false},students:[],groups:[]});
 return JSON.stringify({a:!!m1.settings.payRemind,b:!!now.settings.payRemind,sv:m1.setv})})()""")
rec('M8','نسخة قديمة (قبل 1.3.49) فيها payRemind:false → التنبيه يرجع شغال مرة واحدة، والاختيار الصريح بعد كده بيتحترم',
    isinstance(r,dict) and r.get('a') is True and r.get('b') is False, r)

# M8b: the alert actually appears on such a state (payday passed, dues exist)
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var g=S.groups.filter(function(x){return x.type!=='individual'})[0];
 if(!g)return JSON.stringify({err:'no group'});
 g.payDay=1; g.payRemind=null; S.settings.payDay=1; S.settings.payRemind=false;
 /* نضيف استحقاق متأخر على مجموعة */
 var en=S.enrollments.filter(function(e){return e.groupId===g.id})[0];
 if(!en)return JSON.stringify({err:'no enroll'});
 var m=new Date(); m.setMonth(m.getMonth()-1);
 var mm=T.ymd(m).slice(0,7);
 S.charges.push({id:'m_'+en.studentId+'_'+g.id+'_'+mm,studentId:en.studentId,groupId:g.id,sessionId:'',date:mm+'-01',month:mm,kind:'month',unit:400,minutes:0,r5:false,amount:400,status:'unpaid',desc:'اشتراك'});
 T.rebuildAllocations();
 var before=T.payReminderState();
 var old=JSON.parse(JSON.stringify(S)); delete old.setv;
 var mig=T.migrate(old); T.setS(mig); T.render();
 var after=T.payReminderState();
 return JSON.stringify({before:before?1:0,after:after?1:0,on:!!T.getS().settings.payRemind})})()""")
rec('M8b','بعد الترحيل تنبيه التحصيل بيظهر فعلًا في الشاشة', isinstance(r,dict) and r.get('before')==0 and r.get('after')==1, r)

# M9: make-up in a per-session group — free only if the missed lesson was charged
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var g=S.groups.filter(function(x){return x.type!=='individual'})[0];
 g.priceMode='session'; g.price=300; g.policy='notice'; g.noticeHours=12;
 var en=S.enrollments.filter(function(e){return e.groupId===g.id&&e.active!==false})[0];
 var stId=en.studentId;
 var d=T.ymd(new Date(Date.now()-3*86400000));
 var missed={id:'mk_miss',groupId:g.id,date:d,time:'16:00',duration:60,minutes:0,status:'held',extra:false};
 S.sessions.push(missed);
 /* غياب بإخطار كافي = مش متحسب */
 S.attendance=S.attendance.filter(function(a){return !(a.sessionId===missed.id&&a.studentId===stId)});
 S.attendance.push({id:'a_miss',sessionId:missed.id,studentId:stId,status:'a',notice:true,noticeAt:d+' 04:00',nver:'149'});
 T.syncCharge(missed,T.stById(stId));
 var baseCharge=S.charges.filter(function(c){return c.id==='c_'+missed.id+'_'+stId})[0];
 /* التعويضية */
 var mk={id:'mk_free',groupId:g.id,date:T.today(),time:'16:00',duration:60,minutes:0,status:'held',extra:true,kind:'makeup',mkStudent:stId,mkFor:missed.id};
 S.sessions.push(mk);
 S.attendance.push({id:'a_mk',sessionId:mk.id,studentId:stId,status:'p',notice:false,noticeAt:''});
 T.syncCharge(mk,T.stById(stId)); T.rebuildAllocations();
 var mkCharge=S.charges.filter(function(c){return c.id==='c_'+mk.id+'_'+stId})[0];
 /* الحالة التانية: الغياب كان متحسب */
 S.attendance=S.attendance.map(function(a){return a.id==='a_miss'?Object.assign({},a,{nchg:1}):a});
 T.syncCharge(missed,T.stById(stId));
 var mk2={id:'mk_paid',groupId:g.id,date:T.today(),time:'17:00',duration:60,minutes:0,status:'held',extra:true,kind:'makeup',mkStudent:stId,mkFor:missed.id};
 S.sessions.push(mk2);
 S.attendance.push({id:'a_mk2',sessionId:mk2.id,studentId:stId,status:'p',notice:false,noticeAt:''});
 T.syncCharge(mk2,T.stById(stId));
 var mkCharge2=S.charges.filter(function(c){return c.id==='c_'+mk2.id+'_'+stId})[0];
 return JSON.stringify({base:baseCharge?baseCharge.amount:null,freeAmt:mkCharge?mkCharge.amount:0,paidAmt:mkCharge2?mkCharge2.amount:0})})()""")
rec('M9','تعويضية بدل غياب مش متحسب = بتتحسب فلوس؛ وبدل غياب متحسب = مجانية',
    isinstance(r,dict) and r.get('base') is None and r.get('freeAmt',0)>0 and r.get('paidAmt',0)==0, r)

# M10: the make-up card names the student and is not badged «إضافية»
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 T.ui.tab='today'; T.render();
 var h=document.body.innerHTML;
 var hasMk=h.indexOf('تعويضية –')>=0;
 var bad=0;
 /* كل كارت حصة تعويضية لازم ما يكونش شايل شارة إضافية */
 var cards=document.querySelectorAll('.card.sess');
 for(var i=0;i<cards.length;i++){var t=cards[i].textContent||'';if(t.indexOf('تعويضية')>=0&&t.indexOf('إضافية')>=0)bad++}
 return JSON.stringify({mk:hasMk,bad:bad})})()""")
rec('M10','كارت التعويضية بيكتب «تعويضية» واسم الطالب، ومش شايل شارة «إضافية»',
    isinstance(r,dict) and r.get('mk') is True and r.get('bad')==0, r)

# M11: the two totals no longer share the word «عليهم»
r=js(b,"""(function(){var T=window.__t;T.ui.tab='today';T.render();
 var btns=document.querySelectorAll('[data-act="goCollect"]');
 var bt=btns.length?btns[0].textContent:'';
 var alerts=document.querySelectorAll('.alert.info');
 var al='';for(var i=0;i<alerts.length;i++){if((alerts[i].textContent||'').indexOf('عليهم')>=0||(alerts[i].textContent||'').indexOf('عليها')>=0){al=alerts[i].textContent;break}}
 return JSON.stringify({btn:bt,alert:al,btnHas:bt.indexOf('عليهم')>=0})})()""")
rec('M11','زرار التحصيل مبقاش مكتوب عليه «عليهم»؛ والتنبيه بيقول الشهر',
    isinstance(r,dict) and r.get('btnHas') is False and ('لشهر' in (r.get('alert') or '')), r)

# M12: notice-time sheet does not invent a clock time
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var g=S.groups[0];g.policy='notice';g.noticeHours=12;
 var ses=S.sessions.filter(function(x){return x.groupId===g.id})[0];
 var en=S.enrollments.filter(function(e){return e.groupId===g.id})[0];
 S.attendance=S.attendance.filter(function(a){return !(a.sessionId===ses.id&&a.studentId===en.studentId)});
 S.attendance.push({id:'at_m12',sessionId:ses.id,studentId:en.studentId,status:'a',notice:true,noticeAt:'',nver:'149',nchg:0});
 T.ACT.nopen({getAttribute:function(k){return k==='data-sid'?ses.id:(k==='data-date'?ses.date:en.studentId)}});
 var ti=document.getElementById('nt_t');
 var pre=ti?ti.value:'MISSING';
 var body=document.querySelector('.sheet')?document.querySelector('.sheet').textContent:'';
 /* نحفظ من غير وقت */
 if(ti)ti.value='';
 T.ACT.nsave({getAttribute:function(k){return k==='data-sid'?ses.id:(k==='data-date'?ses.date:en.studentId)}});
 var r2=T.attRec(ses.id,en.studentId);
 var ch=S.charges.filter(function(c){return c.id==='c_'+ses.id+'_'+en.studentId})[0];
 return JSON.stringify({pre:pre,nun:r2&&r2.nun?1:0,noticeAt:r2?r2.noticeAt:'',ch:ch?ch.amount:0})})()""")
rec('M12','شيت وقت الإخطار مبيخترعش ساعة، ولو الوقت مش معروف الغياب مش بيتحسب والغياب متسجل كده',
    isinstance(r,dict) and r.get('pre')=='' and r.get('nun')==1 and r.get('ch')==0, r)

# M13: toasts do not stack
r=js(b,"""(function(){var T=window.__t;
 for(var i=0;i<5;i++)T.toast('رسالة '+(i+1),'ok');
 var n=document.getElementById('toasts').children.length;
 return JSON.stringify({n:n})})()""")
rec('M13','التنبيهات المنبثقة مش بتتراكم فوق بعض (٢ كحد أقصى)', isinstance(r,dict) and r.get('n',9)<=2, r)

ok=sum(1 for x in OUT if x['ok'])
print('TOTAL %d/%d'%(ok,len(OUT)))
b.close()
