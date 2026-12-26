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
    print(('PASS ' if ok else 'FAIL ')+i+' | '+n+' | '+str(d)[:150])
def closem(b):
    b.ev("(function(){for(var i=0;i<8;i++){try{window.__t.ACT.closeModal()}catch(e){}}return 1})()"); time.sleep(0.25)
b=cdp.Browser(); b.viewport(360,780,2,mobile=True)
b.preload("window.HESSETI_TOURS=false;window.HESSETI_DEMO=false;window.__errs=[];window.addEventListener('error',function(e){window.__errs.push(e.message)});try{localStorage.clear()}catch(e){}")
b.go('file://'+B+'/index.html',2.8)
b.ev("(function(){var y=document.querySelector('[data-act=\"obSkip\"]');if(y)y.click();return 1})()"); time.sleep(0.5)
b.ev("(function(){window.__t.ACT.loadDemo();var y=document.querySelector('[data-act=\"confirmYes\"]');if(y)y.click();return 1})()"); time.sleep(1.0)
# مجمّع شهري بسياسية إخطار 12 ساعة
js(b,"""(function(){var S=window.__t.getS();var g=S.groups.filter(function(x){return x.type!=='individual'&&x.priceMode==='month'})[0];
 g.policy='notice';g.noticeHours=12;S.settings.noticeHours=12;S.settings.absencePolicy='notice';window.__t.render();
 return JSON.stringify({gid:g.id})})()""")
dump=b.ev("JSON.stringify(window.__t.getS())")

# D1: طالبين غابوا نفس الحصة، الاتنين ليهم تعويض
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var g=S.groups.filter(function(x){return x.type!=='individual'&&x.priceMode==='month'})[0];
 var ens=S.enrollments.filter(function(e){return e.groupId===g.id});
 var a=ens[0].studentId,c=ens[1].studentId;
 var sess=S.sessions.filter(function(z){return z.groupId===g.id&&z.status!=='cancelled'})[0];
 S.attendance=S.attendance.filter(function(x){return x.sessionId!==sess.id});
 S.attendance.push({id:'m1',sessionId:sess.id,studentId:a,status:'a',notice:false,noticeAt:''});
 S.attendance.push({id:'m2',sessionId:sess.id,studentId:c,status:'a',notice:false,noticeAt:''});
 function mk(stId){
   T.ACT.addExtra({getAttribute:function(k){return {'data-gid':g.id}[k]}});
   document.querySelector('#ex_g').value=g.id;
   var ke=document.querySelectorAll('#ex_kind [data-v]');
   for(var i=0;i<ke.length;i++){if(ke[i].getAttribute('data-v')==='makeup')ke[i].click()}
   if(document.querySelector('#ex_st'))document.querySelector('#ex_st').value=stId;
   if(document.querySelector('#ex_for'))document.querySelector('#ex_for').value=sess.id;
   document.querySelector('[data-act=saveExtra]').click();
   T.ACT.closeModal();
   return S.sessions.filter(function(x){return x.kind==='makeup'&&x.mkFor===sess.id&&x.mkStudent===stId}).length;
 }
 var n1=mk(a),n2=mk(c);
 return JSON.stringify({first:n1,second:n2,total:S.sessions.filter(function(x){return x.kind==='makeup'}).length});})()""")
time.sleep(0.4)
rec('D1','تعويضين لطالبين غابوا نفس الحصة',r.get('first')==1 and r.get('second')==1,r)
closem(b)

# D2: تعويضية لطالب واحد — الباقي بيتحسبوا عادي، والشيت فيه صاحبه بس
b.ev("window.__t.setS(JSON.parse(%s));window.__t.rebuildAllocations();window.__t.render()"%json.dumps(dump)); time.sleep(0.3)
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var g=S.groups.filter(function(x){return x.type!=='individual'&&x.priceMode==='month'})[0];
 var ens=S.enrollments.filter(function(e){return e.groupId===g.id});
 var a=ens[0].studentId,c=ens[1].studentId;
 var sess=S.sessions.filter(function(z){return z.groupId===g.id})[0];
 var mk={id:'mkA',groupId:g.id,date:T.today(),time:'18:00',duration:90,minutes:0,status:'held',extra:true,kind:'makeup',mkStudent:a,mkFor:sess.id};
 S.sessions.push(mk);
 T.ACT.att({getAttribute:function(k){return {'data-sid':mk.id,'data-date':mk.date}[k]}});
 var roster=document.querySelectorAll('.tile').length;
 S.attendance.push({id:'r1',sessionId:mk.id,studentId:a,status:'p',notice:false,noticeAt:''});
 T.syncCharge(mk,T.stById(a));
 var ca=S.charges.filter(function(x){return x.sessionId===mk.id&&x.studentId===a})[0];
 S.attendance.push({id:'r2',sessionId:mk.id,studentId:c,status:'p',notice:false,noticeAt:''});
 T.syncCharge(mk,T.stById(c));
 var cc=S.charges.filter(function(x){return x.sessionId===mk.id&&x.studentId===c})[0];
 return JSON.stringify({roster:roster,owner:ca?ca.amount:0,other:cc?cc.amount:0});})()""")
time.sleep(0.4)
rec('D2','التعويضية مجانية لصاحبها بس والباقي بيتحسب، والشيت بيخصه',r.get('roster')==1 and r.get('owner')==0 and (r.get('other') or 0)>0,r)
closem(b)

# D3: وقت الإخطار الحقيقي + منع المستقبل + تصحيح الشريحة
b.ev("window.__t.setS(JSON.parse(%s));window.__t.rebuildAllocations();window.__t.render()"%json.dumps(dump)); time.sleep(0.3)
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var g=S.groups.filter(function(x){return x.type!=='individual'&&x.priceMode==='month'})[0];
 var en=S.enrollments.filter(function(e){return e.groupId===g.id})[0];
 var sess=S.sessions.filter(function(z){return z.groupId===g.id})[0];
 S.attendance=S.attendance.filter(function(x){return x.sessionId!==sess.id});
 S.attendance.push({id:'n1',sessionId:sess.id,studentId:en.studentId,status:'a',notice:false,noticeAt:''});
 T.ACT.att({getAttribute:function(k){return {'data-sid':sess.id,'data-date':sess.date}[k]}});
 var btn=document.querySelectorAll('[data-act=notice][data-v="1"]')[0];
 if(btn)btn.click();
 var rec=S.attendance.filter(function(x){return x.sessionId===sess.id&&x.studentId===en.studentId})[0];
 var now=T.ymd(new Date());
 return JSON.stringify({session:sess.date,stored:rec.noticeAt,isToday:String(rec.noticeAt).slice(0,10)===now,nchg:rec.nchg,charged:T.absenceCharged(g,rec)});})()""")
time.sleep(0.4)
rec('D3a','وقت الإخطار بيتسجل بالتاريخ والوقت الحقيقيين مش تاريخ الحصة',bool(r.get('isToday')) and str(r.get('stored') or '')[:10]!=str(r.get('session')),r)
# تعديل الشريحة ليومين قبل → مجاني
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var g=S.groups.filter(function(x){return x.type!=='individual'&&x.priceMode==='month'})[0];
 var en=S.enrollments.filter(function(e){return e.groupId===g.id})[0];
 var sess=S.sessions.filter(function(z){return z.groupId===g.id})[0];
 var sd=T.parseDate(sess.date);sd.setDate(sd.getDate()-2);
 var ds=T.ymd(sd);
 var inp=document.createElement('div');inp.innerHTML='<input id="nt_d"><input id="nt_t">';document.body.appendChild(inp);
 document.querySelector('#nt_d').value=ds;document.querySelector('#nt_t').value='10:00';
 T.ACT.nsave({getAttribute:function(k){return {'data-sid':sess.id,'data-date':sess.date,'data-st':en.studentId}[k]}});
 var rec=S.attendance.filter(function(x){return x.sessionId===sess.id&&x.studentId===en.studentId})[0];
 return JSON.stringify({at:rec.noticeAt,nchg:rec.nchg,charged:T.absenceCharged(g,rec)});})()""")
time.sleep(0.4)
rec('D3b','تصحيح وقت الإخطار ليومين قبل → مش بيتحسب',r.get('charged')==False,r)
# منع المستقبل
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var g=S.groups.filter(function(x){return x.type!=='individual'&&x.priceMode==='month'})[0];
 var en=S.enrollments.filter(function(e){return e.groupId===g.id})[0];
 var sess=S.sessions.filter(function(z){return z.groupId===g.id})[0];
 var rec=S.attendance.filter(function(x){return x.sessionId===sess.id&&x.studentId===en.studentId})[0];
 var before=rec.noticeAt;
 var d=new Date();d.setDate(d.getDate()+3);
 document.querySelector('#nt_d').value=T.ymd(d);document.querySelector('#nt_t').value='10:00';
 T.ACT.nsave({getAttribute:function(k){return {'data-sid':sess.id,'data-date':sess.date,'data-st':en.studentId}[k]}});
 var rec2=S.attendance.filter(function(x){return x.sessionId===sess.id&&x.studentId===en.studentId})[0];
 return JSON.stringify({before:before,after:rec2.noticeAt,toast:(document.querySelector('.toast')||{}).textContent});})()""")
time.sleep(0.4)
rec('D3c','محرر وقت الإخطار بيرفض وقت في المستقبل',r.get('before')==r.get('after'),r)
closem(b)

# D6: تغيير الساعات بعد التسجيل ما بيغيّرش القرار
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var g=S.groups.filter(function(x){return x.type!=='individual'&&x.priceMode==='month'})[0];
 var en=S.enrollments.filter(function(e){return e.groupId===g.id})[0];
 var sess=S.sessions.filter(function(z){return z.groupId===g.id})[0];
 S.attendance=S.attendance.filter(function(x){return x.sessionId!==sess.id});
 S.attendance.push({id:'n2',sessionId:sess.id,studentId:en.studentId,status:'a',notice:false,noticeAt:''});
 T.ACT.att({getAttribute:function(k){return {'data-sid':sess.id,'data-date':sess.date}[k]}});
 var btn=document.querySelectorAll('[data-act=notice][data-v="1"]')[0];if(btn)btn.click();
 var rec=S.attendance.filter(function(x){return x.sessionId===sess.id&&x.studentId===en.studentId})[0];
 var before={nchg:rec.nchg,charged:T.absenceCharged(g,rec)};
 g.noticeHours=72;S.settings.noticeHours=72;
 var after={nchg:rec.nchg,charged:T.absenceCharged(g,rec)};
 return JSON.stringify({before:before,after:after});})()""")
time.sleep(0.3)
rec('D6','تغيير ساعات الإخطار بعدين ما بيعيدش حساب سجل اتكتب',r.get('before',{}).get('charged')==r.get('after',{}).get('charged') and r.get('after',{}).get('nchg') is not None,r)
closem(b)

# D7: رقم ولي أمر مشترك = ملاحظة مش بلوك + الحماية على التعديل
b.ev("window.__t.setS(JSON.parse(%s));window.__t.rebuildAllocations();window.__t.render()"%json.dumps(dump)); time.sleep(0.3)
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var g=S.groups.filter(function(x){return x.type!=='individual'})[0];
 var ex=S.students.filter(function(x){return x.active!==false})[0];
 var gd=S.guardians.filter(function(x){return x.studentId===ex.id})[0];
 if(!gd){gd={id:'gq',studentId:ex.id,name:'ولي أمر',phone:'01111112222'};S.guardians.push(gd)}
 T.ACT.addStudent({getAttribute:function(){return ''}});
 document.querySelector('#sf_name').value='أخ تاني';
 document.querySelector('#sf_pphone').value=gd.phone;
 document.querySelector('#sf_group').value=g.id;
 document.querySelector('[data-act=saveStudent]').click();
 var ovs=document.querySelectorAll('.ov');
 var saved=S.students.filter(function(x){return x.name==='أخ تاني'}).length;
 return JSON.stringify({saved:saved,ovs:ovs.length,toast:(document.querySelector('.toast')||{}).textContent});})()""")
time.sleep(0.4)
rec('D7a','رقم ولي أمر مشترك (أخوات) بيتحفظ بملاحظة مش بلوك',r.get('saved')==1 and r.get('ovs',0)==0,r)
closem(b)
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var g=S.groups.filter(function(x){return x.type!=='individual'})[0];
 var en=S.enrollments.filter(function(e){return e.groupId===g.id})[0];
 var other=S.students.filter(function(x){return x.active!==false&&x.id!==en.studentId})[0];
 var target=S.students.filter(function(x){return x.id===other.id})[0];
 var peer=S.students.filter(function(x){return x.id===en.studentId})[0];
 T.ACT.editStudent({getAttribute:function(){return target.id}});
 document.querySelector('#sf_name').value=peer.name;
 document.querySelector('[data-act=saveStudent]').click();
 var ovs=document.querySelectorAll('.ov');var top=ovs[ovs.length-1];
 return JSON.stringify({blocked:top?top.textContent.indexOf('مكرر')>=0:false,ovs:ovs.length});})()""")
time.sleep(0.4)
rec('D7b','حماية التكرار بالاسم بتشتغل على التعديل كمان',r.get('blocked'),r)
closem(b)

# D9: شيل الحضور بتنبيه + تراجع
b.ev("window.__t.setS(JSON.parse(%s));window.__t.rebuildAllocations();window.__t.render()"%json.dumps(dump)); time.sleep(0.3)
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var g=S.groups.filter(function(x){return x.type!=='individual'})[0];
 var sess=S.sessions.filter(function(z){return z.groupId===g.id})[0];
 var en=S.enrollments.filter(function(e){return e.groupId===g.id})[0];
 var el={getAttribute:function(k){return {'data-sid':sess.id,'data-date':sess.date,'data-st':en.studentId,'data-v':'p'}[k]}};
 S.attendance=S.attendance.filter(function(a){return !(a.sessionId===sess.id&&a.studentId===en.studentId)});
 T.ACT.mark(el);
 var had=S.attendance.filter(function(a){return a.sessionId===sess.id&&a.studentId===en.studentId}).length;
 T.ACT.mark(el);
 var gone=S.attendance.filter(function(a){return a.sessionId===sess.id&&a.studentId===en.studentId}).length;
 var all=Array.from(document.querySelectorAll('.toast.warn'));var t=all[all.length-1];var btn=t?t.querySelector('button'):null;
 if(btn)btn.click();
 var back=S.attendance.filter(function(a){return a.sessionId===sess.id&&a.studentId===en.studentId}).length;
 return JSON.stringify({had:had,gone:gone,undoBtn:!!btn,back:back});})()""")
time.sleep(0.5)
rec('D9','شيل تسجيل الحضور بضغطة تانية بيطلع تنبيه بتراجع',r.get('had')==1 and r.get('gone')==0 and r.get('undoBtn') and r.get('back')==1,r)
closem(b)

# D8: شريط فشل الحفظ على شاشة غير النهارده
r=js(b,"""(function(){var T=window.__t;
 window.__FAIL_SAVE=true;
 var n=document.querySelectorAll('nav button');for(var i=0;i<n.length;i++){if((n[i].textContent||'').trim()==='الطلاب')n[i].click()}
 T.save();
 return 1})()""")
time.sleep(0.45)
r=js(b,"""(function(){return JSON.stringify({fail:!!document.getElementById('saveFailBar'),tab:(document.querySelector('nav button.on')||{}).textContent})})()""")
time.sleep(0.1)
rec('D8','فشل الحفظ بيبان على شاشة تانية غير النهارده',r.get('fail'),r)
js(b,"(function(){window.__FAIL_SAVE=false;window.__t.save();return 1})()")

# جيميني: ساعة الإخطار الرقم الواحد + نافذة 7 أيام
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var g=S.groups.filter(function(x){return x.type!=='individual'&&x.priceMode==='month'})[0];
 var en=S.enrollments.filter(function(e){return e.groupId===g.id})[0];
 var sess=S.sessions.filter(function(z){return z.groupId===g.id})[0];
 S.attendance=S.attendance.filter(function(x){return x.sessionId!==sess.id});
 S.attendance.push({id:'h1',sessionId:sess.id,studentId:en.studentId,status:'a',notice:true,noticeAt:sess.date+' 9:05',nver:'147',nchg:0});
 T.ACT.att({getAttribute:function(k){return {'data-sid':sess.id,'data-date':sess.date}[k]}});
 var chip=document.querySelector('.nchip');
 var d3=T.parseDate(T.today());d3.setDate(d3.getDate()-3);
 var sid3=T.sessionKey(g.id,T.ymd(d3));T.realizeSession(sid3,T.ymd(d3));
 S.attendance=S.attendance.filter(function(a){return a.sessionId!==sid3});
 T.render();
 var ms=T.missedSessions().map(function(x){return x.date});
 var uniq=ms.filter(function(v,i){return ms.indexOf(v)===i});
 return JSON.stringify({chip:chip?chip.textContent:'',dates:uniq.length,ordered:uniq.join(',')});})()""")
time.sleep(0.4)
rec('G1','شريحة الوقت بتقرا الساعة الرقم الواحد صح (9:05)',('9:05' in (r.get('chip') or '')) or ('٩:٠٥' in (r.get('chip') or '')),r)
_o=[x for x in (r.get('ordered') or '').split(',') if x]
_uniq=len(set(_o))==len(_o)
_inwin=all(0<=(__import__('datetime').date.today()-__import__('datetime').date.fromisoformat(x)).days<=7 for x in _o)
rec('G2','نافذة 7 أيام بتتبني بالتقويم من غير تكرار',_uniq and _inwin and len(_o)==r.get('dates'),r)

ok=sum(1 for x in OUT if x['ok'])
print('\nTOTAL %d/%d'%(ok,len(OUT)))
open('/tmp/suite4.json','w').write(json.dumps(OUT,ensure_ascii=False,indent=1))
b.close()
