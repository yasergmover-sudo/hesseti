import json, sys, time
sys.path.insert(0,'/workspace/qa')
import cdp
B='/workspace/qa/site-test2'
txt=open('/workspace/qa/fixtures/heavy-v1.json',encoding='utf-8').read()
b=cdp.Browser(); b.viewport(360,780,2,mobile=True)
b.preload("window.HESSETI_TOURS=false;window.HESSETI_DEMO=false;window.__t0=performance.now();")
b.go('file://'+B+'/index.html',2.6)
b.ev("(function(){try{localStorage.clear()}catch(e){};localStorage.setItem('hsstub:hesseti_v1',%s);return 'seeded'})()" % json.dumps(txt))
b.send('Page.navigate',{'url':'file://'+B+'/index.html'})
t0=time.time(); ready=None
for i in range(80):
    time.sleep(0.25)
    try: ok=b.ev("!!document.querySelector('.hero')")
    except Exception: ok=None
    if ok is True: ready=round((time.time()-t0)*1000); break
print('cold_ms', ready)
print('data', b.ev("JSON.stringify({st:window.__t.getS().students.length,att:window.__t.getS().attendance.length,ch:window.__t.getS().charges.length})"))
def ms(js): return b.ev("(function(){var T=window.__t,S=T.getS();var t0=performance.now();%s;return Math.round((performance.now()-t0)*10)/10})()" % js)
print('tab_students_ms', ms("var n=document.querySelectorAll('nav button');for(var i=0;i<n.length;i++){if((n[i].textContent||'').trim()==='الطلاب')n[i].click()}"))
print('tab_today_ms', ms("var n=document.querySelectorAll('nav button');for(var i=0;i<n.length;i++){if((n[i].textContent||'').trim()==='النهارده')n[i].click()}"))
print('att_open_ms', ms("var x=S.sessions.filter(function(z){return z.status!=='cancelled'})[0];T.ACT.att({getAttribute:function(k){return {'data-sid':x.id,'data-date':x.date}[k]}})"))
print('mark_ms', ms("var el=document.querySelector('[data-act=mark][data-v=p]');if(el)el.click()"))
print('save_ms', ms("T.save()"))
print('ledger_all_ms', ms("S.students.forEach(function(s){T.ledger(s.id)})"))
print('sizes', b.ev("JSON.stringify({json:JSON.stringify(window.__t.getS()).length})"))
b.close()
