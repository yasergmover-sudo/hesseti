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

# --- A) تنبيه يوم الدفع: متأخر يفضل ظاهر ---
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 S.settings.payRemind=true;S.settings.payDay=1;S.settings.payRemindDays=0;
 var g=S.groups.filter(function(x){return x.active!==false&&x.type!=='individual'})[0];
 g.payDay=1;g.payRemindDays=0;
 /* خلي الشهر ده عليه فلوس: اشيل الدفعات اللي عليه */
 S.payments=S.payments.filter(function(p){return p.studentId!=='__none__'});
 var D=T.groupDues(g.id,T.thisMonth());
 var PR=T.payReminderState();
 var g0=PR&&PR.groups.filter(function(x){return x.g.id===g.id})[0];
 T.render();
 var txt=document.body.innerText;
 return JSON.stringify({due:D.due,shown:!!g0,left:g0?g0.left:null,
   over:/متأخر/.test(txt),has:PR?PR.groups.length:0});})()""")
time.sleep(0.4)
rec('F1','يوم التحصيل اللي عدّ بيفضل ظاهر «متأخر» لحد ما المجموعة تدفع',
    (r.get('due') or 0)>0 and r.get('shown') and (r.get('left') or 0)<0 and r.get('over'), r)

# --- B) بعد السداد يختفي ---
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var g=S.groups.filter(function(x){return x.active!==false&&x.type!=='individual'})[0];
 var rows=S.students.filter(function(s){return s.active!==false}).map(function(s){return {s:s,L:T.ledger(s.id)}}).filter(function(x){return x.L.due>0});
 /* نسدد كل المستحق للشهر ده للمجموعة دي */
 var m=T.thisMonth(),n=0;
 S.enrollments.filter(function(e){return e.groupId===g.id}).forEach(function(e){
   var L=T.ledger(e.studentId);
   if(L.due>0){n++;T.addPayment(e.studentId,L.due,'cash',T.today(),'')}
 });
 T.rebuildAllocations();T.render();
 var PR=T.payReminderState();
 var g0=PR&&PR.groups.filter(function(x){return x.g.id===g.id})[0];
 return JSON.stringify({paid:n,shown:!!g0});})()""")
time.sleep(0.4)
rec('F2','لما المجموعة تدفع التنبيه المتأخر يختفي', r.get('paid',0)>0 and not r.get('shown'), r)

# --- C) «بدأت الحصة» يدوي ---
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var d=T.today();
 var g=S.groups.filter(function(x){return x.active!==false&&x.type!=='individual'})[0];
 var wd=new Date().getDay();
 if(!S.group_schedule.some(function(x){return x.groupId===g.id&&x.day===wd}))S.group_schedule.push({id:'scToday',groupId:g.id,day:wd,time:'16:00'});
 var cand=T.daySessions(d).filter(function(x){var gg=T.gById(x.groupId);return gg&&gg.type!=='individual'});
 if(cand.length)g=T.gById(cand[0].groupId);
 g.startMode='manual';
 var ds=T.daySessions(d).filter(function(x){return x.groupId===g.id})[0];
 if(!ds){g.startMode='auto';return JSON.stringify({skip:'no session today'})}
 var sid=ds.id;
 /* محاولة تسجيل حضور قبل البدء */
 var blocked=T.realizeSession(sid,d)===null;
 var en=S.enrollments.filter(function(e){return e.groupId===g.id})[0];
 T.ACT.mark({getAttribute:function(k){return {'data-sid':sid,'data-date':d,'data-st':en.studentId,'data-v':'p'}[k]}});
 var recsBefore=S.attendance.filter(function(a){return a.sessionId===sid}).length;
 T.ACT.startSess({getAttribute:function(k){return {'data-sid':sid,'data-date':d}[k]}});
 var s2=T.getSessionById(sid);
 T.ACT.mark({getAttribute:function(k){return {'data-sid':sid,'data-date':d,'data-st':en.studentId,'data-v':'p'}[k]}});
 var recsAfter=S.attendance.filter(function(a){return a.sessionId===sid}).length;
 return JSON.stringify({blocked:blocked,recsBefore:recsBefore,started:s2?!!s2.started:false,recsAfter:recsAfter});})()""")
time.sleep(0.5)
rec('F3','الوضع اليدوي: الحصة ما بتتسجلش قبل «بدأت الحصة» وبتتسجل بعدها',
    r.get('blocked') and r.get('recsBefore')==0 and r.get('started') and r.get('recsAfter',0)>0, r)

# --- D) المفاتيح الأربعة + زي الإعدادات ---
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var g=S.groups.filter(function(x){return x.active!==false&&x.type!=='individual'})[0];
 S.settings.payRemind=true;S.settings.remindMin=15;S.settings.alertAfter=3;S.settings.absencePolicy='charged';
 g.payRemind=null;g.remindMin=null;g.alertAfter=null;g.policy='default';
 T.ACT.editGroup({getAttribute:function(){return g.id}});
 var rows=document.querySelectorAll('.feat').length;
 var det=document.querySelector('details.det summary');
 var counter=det?det.textContent:'';
 var inhAll=Array.from(document.querySelectorAll('.feat')).every(function(x){return x.getAttribute('data-inh')==='1'});
 var polSel=document.getElementById('gf_pol');
 var polLabel=polSel?polSel.options[polSel.selectedIndex].textContent:'';
 return JSON.stringify({rows:rows,counter:counter.replace(/\\s+/g,' ').trim(),inhAll:inhAll,polLabel:polLabel});})()""")
time.sleep(0.5)
rec('F4','فورم المجموعة فيه أربع ميزات وكلها «زي الإعدادات» افتراضيًا',
    r.get('rows')==3 and r.get('polLabel') and r.get('inhAll') and 'من 4' in (r.get('counter') or ''), r)

# --- E) تعديل مفتاح واحد وحفظه ثم الرجوع للافتراضي ---
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var g=S.groups.filter(function(x){return x.active!==false&&x.type!=='individual'})[0];
 var cb=document.getElementById('ff_payRemind');
 cb.checked=false;T.ACT.featTog(cb);
 T.ACT.saveGroup();
 var g2=T.gById(g.id);
 var after=g2.payRemind;
 var inherited=T.payRemindOn(g2);
 T.ACT.editGroup({getAttribute:function(){return g.id}});
 var rb=document.querySelector('[data-act="featReset"][data-k="payRemind"]');
 if(rb)T.ACT.featReset(rb);
 T.ACT.saveGroup();
 var g3=T.gById(g.id);
 return JSON.stringify({saved:after,effective:inherited,afterReset:g3.payRemind});})()""")
time.sleep(0.6)
rec('F5','المفتاح بيتحفظ لكل مجموعة، و«زي الإعدادات» بيرجّعه null',
    r.get('saved') is False and r.get('effective') is False and r.get('afterReset') is None, r)

# --- F) عنوان «افتراضيات المجموعات الجديدة» في الإعدادات ---
r=js(b,"""(function(){var T=window.__t;
 T.ui.tab='settings';T.render();
 var t=document.body.innerText;
 return JSON.stringify({has:t.indexOf('افتراضيات المجموعات الجديدة')>=0,
   title:t.indexOf('تنبيه التحصيل')>=0});})()""")
time.sleep(0.4)
rec('F6','الإعدادات فيها عنوان «افتراضيات المجموعات الجديدة»', r.get('has') and r.get('title'), r)

ok=sum(1 for x in OUT if x['ok'])
print('\nTOTAL %d/%d'%(ok,len(OUT)))
json.dump(OUT,open('/workspace/qa/suite8_out.json','w'),ensure_ascii=False)
b.close()
