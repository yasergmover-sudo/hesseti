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

# 1) «الكل حاضر» في حصة تعويضية لمجموعة شهرية
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var g=S.groups.filter(function(x){return x.type!=='individual'&&x.priceMode==='month'})[0];
 var ens=S.enrollments.filter(function(e){return e.groupId===g.id});
 var owner=ens[0].studentId, others=ens.slice(1).map(function(e){return e.studentId});
 var sess=S.sessions.filter(function(z){return z.groupId===g.id})[0];
 var mk={id:'mkZ',groupId:g.id,date:T.today(),time:'18:00',duration:90,minutes:0,status:'held',extra:true,kind:'makeup',mkStudent:owner,mkFor:sess.id};
 S.sessions.push(mk);
 var before=S.charges.filter(function(c){return c.sessionId===mk.id}).length;
 T.ACT.att({getAttribute:function(k){return {'data-sid':mk.id,'data-date':mk.date}[k]}});
 var tiles=document.querySelectorAll('.tile').length;
 document.querySelector('[data-act=markAll]').click();
 var after=S.charges.filter(function(c){return c.sessionId===mk.id});
 var marked=S.attendance.filter(function(a){return a.sessionId===mk.id}).map(function(a){return a.studentId});
 return JSON.stringify({tiles:tiles,before:before,after:after.length,amounts:after.map(function(c){return c.amount}),
  marked:marked,owner:owner,others:others,onlyOwner:marked.length===1&&marked[0]===owner});})()""")
time.sleep(0.5)
rec('R1','«الكل حاضر» في التعويضية بيأثر على صاحبها بس ومحدش تاني بيتحسب',
    r.get('tiles')==1 and r.get('onlyOwner') and r.get('after')==0,r)

# 2) D5: بيانات ناقصة = محسوب
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var g=S.groups.filter(function(x){return x.type!=='individual'&&x.priceMode==='month'})[0];
 g.policy='notice';g.noticeHours=12;
 var recMissing={id:'c1',sessionId:'nope',studentId:'x',status:'a',notice:true,noticeAt:'2026-12-01 10:00',nver:'147'};
 var c1=T.absenceCharged(g,recMissing);
 var recNoTs={id:'c2',sessionId:'nope2',studentId:'x',status:'a',notice:true,noticeAt:'',nver:'147'};
 var c2=T.absenceCharged(g,recNoTs);
 var sess=S.sessions.filter(function(z){return z.groupId===g.id})[0];
 var recBadTime={id:'c3',sessionId:sess.id,studentId:'x',status:'a',notice:true,noticeAt:'xx yy',nver:'147'};
 var c3=T.absenceCharged(g,recBadTime);
 var legacy={id:'c4',sessionId:'nope',studentId:'x',status:'a',notice:true,noticeAt:'',nver:''};
 var c4=T.absenceCharged(g,legacy);
 return JSON.stringify({missingSession:c1,noTimestamp:c2,badTimestamp:c3,legacy:c4});})()""")
time.sleep(0.3)
rec('R2','بيانات ناقصة/تالفة = محسوب (مش مجاني بصمت) والسجل القديم زي ما هو',
    r.get('missingSession') is True and r.get('noTimestamp') is True and r.get('badTimestamp') is True and r.get('legacy') is False, r)

# 3) التعويضية في مجموعة بالحصة: «الكل حاضر» = صفر استحقاق ومحدش تاني
b.ev("(function(){for(var i=0;i<8;i++){try{window.__t.ACT.closeModal()}catch(e){}}return 1})()"); time.sleep(0.3)
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var g=S.groups.filter(function(x){return x.priceMode==='session'})[0];
 var ens=S.enrollments.filter(function(e){return e.groupId===g.id});
 var owner=ens[0].studentId;
 var sess=S.sessions.filter(function(z){return z.groupId===g.id})[0];
 var mk={id:'mkY',groupId:g.id,date:T.today(),time:'19:00',duration:60,minutes:0,status:'held',extra:true,kind:'makeup',mkStudent:owner,mkFor:sess.id};
 S.sessions.push(mk);
 T.ACT.att({getAttribute:function(k){return {'data-sid':mk.id,'data-date':mk.date}[k]}});
 var tiles=document.querySelectorAll('.tile').length;
 document.querySelector('[data-act=markAll]').click();
 var ch=S.charges.filter(function(c){return c.sessionId===mk.id});
 return JSON.stringify({tiles:tiles,charges:ch.length,amounts:ch.map(function(c){return c.amount}),students:ch.map(function(c){return c.studentId}),owner:owner});})()""")
time.sleep(0.4)
rec('R3','التعويضية في مجموعة بالحصة: صفر استحقاق لصاحبها ومحدش تاني اتسجل',r.get('tiles')==1 and r.get('charges')==0,r)
ok=sum(1 for x in OUT if x['ok'])
print('\nTOTAL %d/%d'%(ok,len(OUT)))
open('/tmp/suite5.json','w').write(json.dumps(OUT,ensure_ascii=False,indent=1))
b.close()
