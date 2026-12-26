import json,sys,time
sys.path.insert(0,'/workspace/qa')
import cdp
B='/workspace/qa/site-test2'
b=cdp.Browser(); b.viewport(360,800,2,mobile=True)
b.preload("window.HESSETI_TOURS=false;window.HESSETI_DEMO=false;try{localStorage.clear()}catch(e){}")
b.go('file://'+B+'/index.html',2.8)
b.ev("(function(){var y=document.querySelector('[data-act=\"obSkip\"]');if(y)y.click();return 1})()"); time.sleep(0.5)
b.ev("(function(){window.__t.ACT.loadDemo();var y=document.querySelector('[data-act=\"confirmYes\"]');if(y)y.click();return 1})()"); time.sleep(1.0)
print(b.ev("""(function(){var T=window.__t,S=T.getS();
 var g=S.groups[0];g.policy='notice';g.noticeHours=12;
 var ses=S.sessions.filter(function(x){return x.groupId===g.id})[0];
 var en=S.enrollments.filter(function(e){return e.groupId===g.id})[0];
 S.attendance=S.attendance.filter(function(a){return !(a.sessionId===ses.id&&a.studentId===en.studentId)});
 S.attendance.push({id:'at_shot',sessionId:ses.id,studentId:en.studentId,status:'a',notice:true,noticeAt:ses.date+' 10:00',nver:'149'});
 T.ACT.nopen({getAttribute:function(k){return k==='data-sid'?ses.id:(k==='data-date'?ses.date:en.studentId)}});
 return 'ok'})()"""))
time.sleep(4.5)
print(b.ev("""(function(){var m=document.querySelector('.modal, .sheet, [class*=modal]');
 if(!m)return 'no modal';
 var o={sw:m.scrollWidth,cw:m.clientWidth,body:document.body.scrollWidth,win:innerWidth,ps:[]};
 var ps=m.querySelectorAll('p');for(var i=0;i<ps.length;i++){var r=ps[i].getBoundingClientRect();o.ps.push([Math.round(r.width),Math.round(r.height),ps[i].scrollWidth>ps[i].clientWidth+1])}
 return JSON.stringify(o)})()"""))
b.shot('/downloads/notice-sheet-360.png')
print(b.ev("""(function(){var ps=document.querySelectorAll('p');for(var i=0;i<ps.length;i++){if(ps[i].textContent.indexOf('مش عارف الوقت')>=0)return JSON.stringify({txt:ps[i].textContent.slice(0,90),h:Math.round(ps[i].getBoundingClientRect().height)})}return 'not found'})()"""))
b.close()
