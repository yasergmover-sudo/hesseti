#!/usr/bin/env python3
"""يطّلع أرقام الفلوس من التطبيق نفسه على الفيكستشر الثقيل → /workspace/qa/money_app.json"""
import json, sys, time
sys.path.insert(0, '/workspace/qa')
import cdp

B = '/workspace/qa/site-test2'
import os
FX = os.environ.get('FX','/workspace/qa/fixtures/heavy-v1.json')
txt = open(FX, encoding='utf-8').read()

JS = r"""
(function(){
 var T=window.__t,S=T.getS();
 T.rebuildAllocations();
 var out={today:T.today(),students:{},settle:{},stmt:{},totals:{}};
 S.students.forEach(function(s){
   var L=T.ledger(s.id);
   out.students[s.id]={due:L.due,credit:L.credit,total:L.total,paid:L.paid,
     rows:L.rows.map(function(r){return [r.c.id,r.c.amount,r.paid,r.rem]})};
   var D=T.stmtData(s.id,'0000-00-00','9999-99-99');
   out.stmt[s.id]={open:D.open,close:D.close,charges:D.charges,payments:D.payments,nlines:D.lines.length};
 });
 var combo={};
 S.charges.forEach(function(c){combo[c.studentId+'|'+c.groupId+'|'+String(c.month)]=1});
 S.attendance.forEach(function(r){var se=T.getSessionById(r.sessionId);if(se)combo[r.studentId+'|'+se.groupId+'|'+String(se.date).slice(0,7)]=1});
 Object.keys(combo).forEach(function(k){var a=k.split('|');
   var r=T.settleInfo(a[0],a[1],a[2],false);
   out.settle[k]={price:r.price,att:r.att,paid:r.paid,value:r.value,refund:r.refund,owes:r.owes};});
 out.totals={paymentsSum:T.r2(S.payments.reduce(function(a,p){return a+(+p.amount||0)},0)),
   refundsSum:T.r2((S.refunds||[]).reduce(function(a,p){return a+(+p.amount||0)},0)),
   chargesSum:T.r2(S.charges.reduce(function(a,c){return a+(+c.amount||0)},0)),
   students:S.students.length};
 return JSON.stringify(out);
})()
"""

b = cdp.Browser(); b.viewport(360, 780, 2, mobile=True)
b.preload("window.HESSETI_TOURS=false;window.HESSETI_DEMO=false;")
b.go('file://' + B + '/index.html', 2.6)
b.ev("(function(){try{localStorage.clear()}catch(e){};localStorage.setItem('hsstub:hesseti_v1',%s);return 'seeded'})()" % json.dumps(txt))
b.send('Page.navigate', {'url': 'file://' + B + '/index.html'})
ready = None
for i in range(80):
    time.sleep(0.25)
    try:
        if b.ev("!!document.querySelector('.hero')") is True:
            ready = 1; break
    except Exception:
        pass
print('ready', ready)
t0 = time.time()
res = b.ev(JS)
print('dump_ms', round((time.time() - t0) * 1000))
open('/workspace/qa/money_app.json', 'w', encoding='utf-8').write(res)
st = b.ev("JSON.stringify(window.__t.getS())")
open('/workspace/qa/money_app_state.json', 'w', encoding='utf-8').write(st)
print('state_bytes', len(st))
print('bytes', len(res))
b.close()
