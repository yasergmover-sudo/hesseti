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
b.ev("(function(){var y=document.querySelector('[data-act=\"obSkip\"]');if(y)y.click();return 1})()"); time.sleep(0.5)
b.ev("(function(){window.__t.ACT.loadDemo();var y=document.querySelector('[data-act=\"confirmYes\"]');if(y)y.click();return 1})()"); time.sleep(1.0)

# M1: تعويضية في مجموعة بالشهر = صفر استحقاق لصاحبها
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var g=S.groups.filter(function(x){return x.type!=='individual'&&x.priceMode==='month'})[0];
 var en=S.enrollments.filter(function(e){return e.groupId===g.id})[0];
 var src=T.daySessions(T.today()).filter(function(x){return x.groupId===g.id})[0];
 var sid='mk_test_1';
 S.sessions.push({id:sid,groupId:g.id,date:T.today(),time:'18:00',duration:60,minutes:0,status:'held',extra:true,kind:'makeup',mkStudent:en.studentId,mkFor:src?src.id:'x'});
 S.attendance.push({id:'at_mk1',sessionId:sid,studentId:en.studentId,status:'p',notice:false,noticeAt:''});
 var s=T.getSessionById(sid);T.syncCharge(s,T.stById(en.studentId));T.rebuildAllocations();
 var ch=S.charges.filter(function(c){return c.sessionId===sid});
 return JSON.stringify({charges:ch.length,amounts:ch.map(function(c){return c.amount}),extra:s.extra,kind:s.kind});})()""")
time.sleep(0.4)
rec('M1','الحصة التعويضية في مجموعة بالشهر مش بتتحسب فلوس على صاحبها', r.get('charges')==0, r)

# M2: إضافية في مجموعة بالشهر = استحقاق بسعر الحصة
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var g=S.groups.filter(function(x){return x.type!=='individual'&&x.priceMode==='month'})[0];
 var en=S.enrollments.filter(function(e){return e.groupId===g.id})[0];
 var sid='ex_test_1';
 S.sessions.push({id:sid,groupId:g.id,date:T.today(),time:'19:00',duration:60,minutes:0,status:'held',extra:true,kind:'extra'});
 S.attendance.push({id:'at_ex1',sessionId:sid,studentId:en.studentId,status:'p',notice:false,noticeAt:''});
 T.syncCharge(T.getSessionById(sid),T.stById(en.studentId));T.rebuildAllocations();
 var ch=S.charges.filter(function(c){return c.sessionId===sid});
 return JSON.stringify({n:ch.length,amounts:ch.map(function(c){return c.amount})});})()""")
time.sleep(0.4)
rec('M2','الحصة الإضافية في مجموعة بالشهر بتتحسب فلوس', r.get('n')==1 and (r.get('amounts') or [0])[0]>0, r)

# M3: بالحصة — التعويضية مش بتتحسب، والإضافية بتتحسب
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var g=S.groups.filter(function(x){return x.type!=='individual'&&x.priceMode==='session'})[0];
 var en=S.enrollments.filter(function(e){return e.groupId===g.id})[0];
 function mk(sid,kind,extra,mkFor){
   S.sessions.push({id:sid,groupId:g.id,date:T.today(),time:'20:00',duration:60,minutes:0,status:'held',extra:extra,kind:kind,mkStudent:kind==='makeup'?en.studentId:undefined,mkFor:mkFor});
   S.attendance.push({id:'a_'+sid,sessionId:sid,studentId:en.studentId,status:'p',notice:false,noticeAt:''});
   T.syncCharge(T.getSessionById(sid),T.stById(en.studentId));
 }
 /* 1.3.49: التعويضية مجانية بس لو الحصة اللي بتتعوّض كانت متحسبة — الأساس هنا حاضر ومتحسب */
 mk('s_base3','',false); mk('s_mk2','makeup',true,'s_base3'); mk('s_ex2','extra',true);
 T.rebuildAllocations();
 var a=S.charges.filter(function(c){return c.sessionId==='s_mk2'}).length;
 var b2=S.charges.filter(function(c){return c.sessionId==='s_ex2'}).length;
 return JSON.stringify({makeup:a,extra:b2});})()""")
time.sleep(0.4)
rec('M3','بالحصة: التعويضية صفر والإضافية استحقاق', r.get('makeup')==0 and r.get('extra')==1, r)

# M4: ساعات الإخطار بتفرق
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var g=S.groups.filter(function(x){return x.policy==='notice'})[0]||S.groups[0];
 g.policy='notice';g.noticeHours=12;
 var d='2026-12-20',se={id:'nt_1',groupId:g.id,date:d,time:'16:00',duration:60,minutes:0,status:'held',extra:false};
 S.sessions.push(se);
 /* سجل قديم: notice=true ووقت إخطار مخزّن من غير nchg — الحكم لازم ييجي من الساعات */
 var early={id:'n1',sessionId:'nt_1',studentId:'sx1',status:'a',notice:true,noticeAt:d+' 04:00',nver:'147'};
 var late={id:'n2',sessionId:'nt_1',studentId:'sx2',status:'a',notice:true,noticeAt:d+' 15:00',nver:'147'};
 var e1=T.absenceCharged(g,early),e2=T.absenceCharged(g,late);
 return JSON.stringify({earlyCharged:e1,lateCharged:e2});})()""")
time.sleep(0.4)
rec('M4','إخطار قبل الحصة بـ12 ساعة أو أكتر = مش بيتحسب، وأقل = بيتحسب', r.get('earlyCharged') is False and r.get('lateCharged') is True, r)

# M5: متأخر يفضل ظاهر بعد يوم التحصيل
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var defOn=T.defSettings?T.defSettings().payRemind:null;
 S.settings.payRemind=true;S.settings.payDay=1;S.settings.payRemindDays=0;
 S.groups.forEach(function(g){if(g.type!=='individual'){g.payDay=1;g.payRemindDays=0;g.payRemind=null}});
 var PR=T.payReminderState();
 var any=PR?PR.groups.some(function(x){return x.left<0}):false;
 return JSON.stringify({shown:!!PR,overdue:any,defaultOn:defOn});})()""")
time.sleep(0.4)
rec('M5','تنبيه التحصيل شغال افتراضيًا ويفضل «متأخر» بعد الميعاد', r.get('defaultOn') and r.get('shown') and r.get('overdue'), r)

# M6: مجموعة جديدة ما بتطلعش حصص فايتة قبل بدايتها
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var g=S.groups.filter(function(x){return x.type!=='individual'})[0];
 S.enrollments=S.enrollments.filter(function(e){return e.groupId!==g.id});
 var st=S.students.filter(function(x){return x.active!==false})[0];
 S.enrollments.push({id:'e_new',studentId:st.id,groupId:g.id,customPrice:0,startDate:T.today(),active:true});
 var ms=T.missedSessions().filter(function(x){return x.g.id===g.id});
 return JSON.stringify({missed:ms.length});})()""")
time.sleep(0.4)
rec('M6','مجموعة بدأت النهارده: مفيش حصص فايتة قبل تاريخ البداية', r.get('missed')==0, r)

# M7: الضغطة التانية على الحضور بتطلع تراجع
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var g=S.groups.filter(function(x){return x.type!=='individual'})[0];
 var en=S.enrollments.filter(function(e){return e.groupId===g.id})[0];
 var sid='undo_1';
 S.sessions.push({id:sid,groupId:g.id,date:T.today(),time:'21:00',duration:60,minutes:0,status:'held',extra:false});
 var el=function(v){return {getAttribute:function(k){return {'data-sid':sid,'data-date':T.today(),'data-st':en.studentId,'data-v':v}[k]}}};
 T.ACT.mark(el('p'));
 var had=S.attendance.filter(function(a){return a.sessionId===sid}).length;
 T.ACT.mark(el('p'));
 var gone=S.attendance.filter(function(a){return a.sessionId===sid}).length;
 var t=Array.from(document.querySelectorAll('.toast'));var last=t[t.length-1];
 var btn=last?last.querySelector('button'):null;
 if(btn)btn.click();
 var back=S.attendance.filter(function(a){return a.sessionId===sid}).length;
 return JSON.stringify({had:had,gone:gone,undo:!!btn,back:back});})()""")
time.sleep(0.5)
rec('M7','شيل الحضور بضغطة تانية بيطلع تنبيه تراجع ويرجّعه', r.get('had')==1 and r.get('gone')==0 and r.get('undo') and r.get('back')==1, r)

ok=sum(1 for x in OUT if x['ok'])
print('\nTOTAL %d/%d'%(ok,len(OUT)))
json.dump(OUT,open('/workspace/qa/suite13_out.json','w'),ensure_ascii=False)
b.close()
