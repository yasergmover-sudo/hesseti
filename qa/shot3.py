import json,sys,time
sys.path.insert(0,'/workspace/qa')
import cdp
B='/workspace/qa/site-test2'
b=cdp.Browser(); b.viewport(360,800,2,mobile=True)
b.preload("window.HESSETI_TOURS=false;window.HESSETI_DEMO=false;try{localStorage.clear()}catch(e){}")
b.go('file://'+B+'/index.html',2.8)
b.ev("(function(){var y=document.querySelector('[data-act=\"obSkip\"]');if(y)y.click();return 1})()"); time.sleep(0.4)
b.ev("(function(){window.__t.ACT.loadDemo();var y=document.querySelector('[data-act=\"confirmYes\"]');if(y)y.click();return 1})()"); time.sleep(4.2)
print(b.ev("""(function(){var T=window.__t,S=T.getS();
 var g=S.groups.filter(function(x){return x.type!=='individual'})[0];
 g.priceMode='session';g.price=300;g.policy='notice';g.noticeHours=12;
 var en=S.enrollments.filter(function(e){return e.groupId===g.id&&e.active!==false})[0];
 var stId=en.studentId, d=T.ymd(new Date(Date.now()-3*86400000));
 var miss={id:'mk_miss',groupId:g.id,date:d,time:'16:00',duration:60,minutes:0,status:'held',extra:false};
 S.sessions.push(miss);
 S.attendance=S.attendance.filter(function(a){return !(a.sessionId===miss.id&&a.studentId===stId)});
 S.attendance.push({id:'a_miss',sessionId:miss.id,studentId:stId,status:'a',notice:true,noticeAt:d+' 04:00',nver:'149'});
 T.syncCharge(miss,T.stById(stId));
 var mk={id:'mk_new',groupId:g.id,date:T.today(),time:'18:00',duration:60,minutes:0,status:'held',extra:true,kind:'makeup',mkStudent:stId,mkFor:miss.id};
 S.sessions.push(mk);
 S.attendance.push({id:'a_mk',sessionId:mk.id,studentId:stId,status:'p',notice:false,noticeAt:''});
 T.syncCharge(mk,T.stById(stId));T.rebuildAllocations();T.save();
 T.ACT.att({getAttribute:function(k){return k==='data-sid'?mk.id:T.today()}});
 return 'open'})()"""))
time.sleep(0.9)
b.shot('/downloads/makeup-sheet-360.png')
print(b.ev("""(function(){var s=document.querySelector('.sheet');if(!s)return 'no sheet';return JSON.stringify({sw:s.scrollWidth,cw:s.clientWidth,txt:s.textContent.replace(/\\s+/g,' ').slice(0,240)})})()"""))
b.close()
