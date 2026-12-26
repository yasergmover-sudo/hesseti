#!/usr/bin/env python3
"""دفعة 1 من مراجعة 1.3.47: النهارده + شيت الحضور + الإضافي/التعويض + كارت اللي ما اتسجلش."""
import json, sys, time
sys.path.insert(0, '/workspace/qa')
import cdp

B = '/workspace/qa/site-test2'
OUT = []


def js(b, e):
    r = b.ev(e)
    if isinstance(r, dict) and '__error' in r:
        return {'__error': r['__error']}
    try:
        return json.loads(r)
    except Exception:
        return r


def rec(cid, name, ok, detail=''):
    OUT.append({'id': cid, 'name': name, 'ok': bool(ok), 'detail': str(detail)[:200]})
    print(('PASS ' if ok else 'FAIL ') + cid + ' | ' + name + (' | ' + str(detail)[:140] if detail else ''))


def rest(b, dump):
    b.ev("(function(){for(var i=0;i<8;i++){try{window.__t.ACT.closeModal()}catch(e){}}return 1})()")
    b.ev("window.__t.setS(JSON.parse(%s));window.__t.rebuildAllocations();window.__t.render();window.__errs=[]" % json.dumps(dump))
    time.sleep(0.3)


def main():
    b = cdp.Browser(); b.viewport(360, 780, 2, mobile=True)
    b.preload("window.HESSETI_TOURS=false;window.HESSETI_DEMO=false;try{localStorage.clear()}catch(e){}")
    b.go('file://' + B + '/index.html', 2.8)
    b.ev("(function(){var y=document.querySelector('[data-act=\"obSkip\"]');if(y)y.click();return 1})()")
    time.sleep(0.5)
    b.ev("(function(){window.__t.ACT.loadDemo();var y=document.querySelector('[data-act=\"confirmYes\"]');if(y)y.click();return 1})()")
    time.sleep(1.0)
    # مجمّع بسياسة «إلا لو أخطر» عشان شرائح الإخطار
    js(b, """(function(){var S=window.__t.getS();
      var g=S.groups.filter(function(x){return x.type!=='individual'&&x.priceMode==='month'})[0];
      g.policy='notice';g.noticeHours=12;S.settings.absencePolicy='notice';S.settings.noticeHours=12;
      window.__t.render();return JSON.stringify({gid:g.id});})()""")
    dump0 = b.ev("JSON.stringify(window.__t.getS())")

    # T1
    t = js(b, "JSON.stringify({hero:document.body.innerText.indexOf('حركة النهارده')>=0,old:document.body.innerText.indexOf('خزنة النهارده')>=0})")
    rec('T1', 'هيرو النهارده = حركة النهارده', t.get('hero') and not t.get('old'), t)

    # T2
    s = js(b, """(function(){var S=window.__t.getS();
      var x=S.sessions.filter(function(z){var g=window.__t.gById(z.groupId);return g&&g.policy==='notice'&&z.status!=='cancelled'})[0];
      window.__t.ACT.att({getAttribute:function(k){return {'data-sid':x.id,'data-date':x.date}[k]}});
      return JSON.stringify({sid:x.id,date:x.date,gid:x.groupId,ov:!!document.querySelector('.ov'),
        title:(document.querySelector('.ov h2,.ov .mtitle')||{}).textContent});})()""")
    rec('T2', 'كبس على حصة يفتح شيت الحضور', s.get('ov') and 'الحضور' in (s.get('title') or ''), s)

    # T3
    b.ev("(function(){document.querySelector('[data-act=markAll]').click();return 1})()")
    time.sleep(0.4)
    r = js(b, """(function(){var S=window.__t.getS(),sid=%s;
      var rows=S.attendance.filter(function(a){return a.sessionId===sid});
      return JSON.stringify({n:rows.length,p:rows.filter(function(a){return a.status==='p'}).length});})()""" % json.dumps(s['sid']))
    rec('T3', '«الكل حاضر» يسجل الكل حاضر', r.get('n', 0) > 0 and r.get('n') == r.get('p'), r)

    # T4 غياب
    b.ev("(function(){document.querySelectorAll('[data-act=mark][data-v=a]')[0].click();return 1})()")
    time.sleep(0.4)
    r = js(b, """JSON.stringify({abs:document.querySelectorAll('.tile.a').length,
      seg:!!document.querySelector('.seg .nchip'),chip:(document.querySelector('.nchip')||{}).textContent,
      dashed:document.querySelector('.nchip')?!document.querySelector('.nchip').classList.contains('on'):false})""")
    rec('T4', 'غياب يظهر شرائح أخطر/من غير إخطار + شريحة الوقت', r.get('abs', 0) >= 1 and r.get('seg'), r)

    rec('T5', 'شريحة «اتبلغ إمتى؟» متقطعة قبل التسجيل', 'اتبلغ' in (r.get('chip') or '') and r.get('dashed'), r.get('chip'))

    # T6 محرر
    b.ev("(function(){document.querySelector('.nchip').click();return 1})()")
    time.sleep(0.45)
    r = js(b, """JSON.stringify({ov:!!document.querySelector('.ov'),t:(document.querySelector('.ov h2,.ov .mtitle')||{}).textContent,
      d:(document.querySelector('#nt_d')||{}).value,tm:(document.querySelector('#nt_t')||{}).value,
      hint:document.body.innerText.indexOf('ساعة')>=0})""")
    rec('T6', 'محرر وقت الإخطار يفتح بتاريخ الحصة', r.get('ov') and r.get('d') == s['date'], r)

    # T7 حفظ
    b.ev("(function(){document.querySelector('#nt_d').value=%s;document.querySelector('#nt_t').value='18:30';document.querySelector('[data-act=nsave]').click();return 1})()" % json.dumps(s['date']))
    time.sleep(0.5)
    r = js(b, """(function(){var S=window.__t.getS(),sid=%s;
      var a=S.attendance.filter(function(x){return x.sessionId===sid&&x.status==='a'})[0];
      return JSON.stringify({at:a?a.noticeAt:'',nver:a?a.nver:'',chip:(document.querySelector('.nchip')||{}).textContent,
        on:document.querySelector('.nchip')?document.querySelector('.nchip').classList.contains('on'):false});})()""" % json.dumps(s['sid']))
    rec('T7', 'حفظ الوقت يخزنه بتاريخ الحصة ويظهر في الشريحة', (r.get('at') or '').startswith(s['date']) and r.get('nver') == '147' and r.get('on'), r)

    # T8 إلغاء الحصة
    b.ev("(function(){var y=document.querySelector('.ov [data-act=cancelSess]')||document.querySelector('[data-act=cancelSess]');y.click();return 1})()")
    time.sleep(0.5)
    b.ev("(function(){var p=document.querySelector('.ov [data-act=ccPick]');if(p){p.click();return 1}return 0})()")
    time.sleep(0.45)
    b.ev("(function(){var g=document.querySelector('.ov [data-act=ccGo]');if(g){g.click();return 1}return 0})()")
    time.sleep(0.6)
    r = js(b, """(function(){var S=window.__t.getS(),x=window.__t.getSessionById(%s);
      return JSON.stringify({st:x?x.status:'',alert:!!document.querySelector('.alert'),
        ch:S.charges.filter(function(c){return c.sessionId===x.id}).length});})()""" % json.dumps(s['sid']))
    rec('T8', '«إلغاء الحصة» يلغيها ويمنع أي استحقاق', r.get('st') == 'cancelled' and r.get('ch') == 0, r)

    # T9 استرجاع
    b.ev("(function(){var y=document.querySelector('.ov [data-act=restoreSess]')||document.querySelector('[data-act=restoreSess]');if(y){y.click();return 1}return 0})()")
    time.sleep(0.45)
    b.ev("(function(){var y=document.querySelector('[data-act=confirmYes]');if(y){y.click();return 1}return 0})()")
    time.sleep(0.45)
    r = js(b, """(function(){var x=window.__t.getSessionById(%s);return JSON.stringify({st:x?x.status:''});})()""" % json.dumps(s['sid']))
    rec('T9', 'استرجاع الحصة يرجّعها', r.get('st') != 'cancelled', r)

    # T10 طالب سريع
    rest(b, dump0)
    b.ev("(function(){window.__t.ACT.att({getAttribute:function(k){return {'data-sid':%s,'data-date':%s}[k]}})})()" % (json.dumps(s['sid']), json.dumps(s['date'])))
    time.sleep(0.4)
    b.ev("(function(){var y=document.querySelector('.ov [data-act=addStudent]');if(y){y.click();return 1}return 0})()")
    time.sleep(0.45)
    r = js(b, """JSON.stringify({ov:!!document.querySelector('.ov'),g:(document.querySelector('#sf_group')||{}).value})""")
    rec('T10', '«+ طالب سريع» يفتح الفورم بالمجموعة مختارة', r.get('ov') and r.get('g') == s.get('gid'), r)

    # T11 تم
    b.ev("(function(){for(var i=0;i<6;i++){try{window.__t.ACT.closeModal()}catch(e){}}return 1})()")
    time.sleep(0.45)
    b.ev("(function(){window.__t.ACT.att({getAttribute:function(k){return {'data-sid':%s,'data-date':%s}[k]}})})()" % (json.dumps(s['sid']), json.dumps(s['date'])))
    time.sleep(0.45)
    r = js(b, "(function(){var n0=document.querySelectorAll('.ov').length;var a=Array.from(document.querySelectorAll('[data-act=closeModal]')).filter(function(e){return (e.textContent||'').trim()==='تم'});if(a.length)a[0].click();return JSON.stringify({before:n0,after:document.querySelectorAll('.ov').length})})()")
    time.sleep(0.45)
    rec('T11', '«تم» يقفل شيت الحضور', r.get('before') == 1 and r.get('after') == 0, r)

    # T12 إضافية مدفوعة
    rest(b, dump0)
    js(b, """(function(){var T=window.__t,S=T.getS();
      var g=S.groups.filter(function(x){return x.priceMode==='month'})[0];
      T.ACT.addExtra({getAttribute:function(k){return {'data-gid':g.id}[k]}});
      document.querySelector('#ex_g').value=g.id;
      var ke=document.querySelectorAll('#ex_kind [data-v]');
      for(var i=0;i<ke.length;i++){if(ke[i].getAttribute('data-v')==='extra')ke[i].click()}
      document.querySelector('[data-act=saveExtra]').click();return 1})()""")
    time.sleep(0.6)
    r = js(b, """(function(){var T=window.__t,S=T.getS();
      var x=S.sessions.filter(function(z){return z.extra}).slice(-1)[0];
      if(!x)return JSON.stringify({none:true});
      var first=S.enrollments.filter(function(e){return e.groupId===x.groupId})[0];
      var a=T.attRec(x.id,first.studentId);
      if(!a){S.attendance.push({id:'qa1',sessionId:x.id,studentId:first.studentId,status:'p',notice:false,noticeAt:''})}else a.status='p';
      T.syncCharge(x,T.stById(first.studentId));
      var c=S.charges.filter(function(cc){return cc.sessionId===x.id})[0];
      return JSON.stringify({kind:x.kind,charge:c?c.amount:0});})()""")
    rec('T12', 'حصة إضافية مدفوعة = سعر الحصة', r.get('kind') == 'extra' and (r.get('charge') or 0) > 0, r)

    # T13 تعويضية
    rest(b, dump0)
    js(b, """(function(){var T=window.__t,S=T.getS();
      var g=S.groups.filter(function(x){return x.priceMode==='month'})[0];
      var en=S.enrollments.filter(function(e){return e.groupId===g.id})[0];
      var abs=S.attendance.filter(function(a){return a.status==='a'&&a.studentId===en.studentId})[0];
      T.ACT.addExtra({getAttribute:function(k){return {'data-gid':g.id}[k]}});
      document.querySelector('#ex_g').value=g.id;
      var ke=document.querySelectorAll('#ex_kind [data-v]');
      for(var i=0;i<ke.length;i++){if(ke[i].getAttribute('data-v')==='makeup')ke[i].click()}
      if(document.querySelector('#ex_st'))document.querySelector('#ex_st').value=en.studentId;
      if(document.querySelector('#ex_for')&&abs)document.querySelector('#ex_for').value=abs.sessionId;
      document.querySelector('[data-act=saveExtra]').click();return 1})()""")
    time.sleep(0.6)
    r = js(b, """(function(){var T=window.__t,S=T.getS();
      var x=S.sessions.filter(function(z){return z.extra&&z.kind==='makeup'}).slice(-1)[0];
      if(!x)return JSON.stringify({none:true});
      var a=T.attRec(x.id,x.mkStudent);
      if(!a){S.attendance.push({id:'qa2',sessionId:x.id,studentId:x.mkStudent,status:'p',notice:false,noticeAt:''})}else a.status='p';
      T.syncCharge(x,T.stById(x.mkStudent));
      var c=S.charges.filter(function(cc){return cc.sessionId===x.id})[0];
      return JSON.stringify({charge:c?c.amount:0,mkFor:x.mkFor});})()""")
    rec('T13', 'حصة تعويضية = صفر ومربوطة بحصة فايتة', r.get('charge') == 0 and (r.get('mkFor') or ''), r)

    # T14 كارت اللي ما اتسجلش
    rest(b, dump0)
    r = js(b, """(function(){var T=window.__t,S=T.getS();
      var g=S.groups.filter(function(z){return z.priceMode==='session'})[0];
      var d='',sid='';
      for(var k=2;k<=7;k++){
        var dd=window.__t.ymd(new Date(Date.now()-k*86400000));
        var cand=T.sessionKey(g.id,dd);
        if(T.daySessions(dd).filter(function(x){return x.id===cand})[0]){d=dd;sid=cand;break}
      }
      T.realizeSession(sid,d);
      S.attendance=S.attendance.filter(function(a){return a.sessionId!==sid});
      T.render();
      var ms=T.missedSessions();
      var secs=Array.from(document.querySelectorAll('.sec h2')).filter(function(h){return (h.textContent||'').indexOf('ما اتسجلتش')>=0});
      var card=secs.length?secs[0].parentElement.nextElementSibling:null;
      var btn=card?card.querySelector('[data-act=att]'):null;
      var want=ms.length?ms[0].date:'';
      var date=btn?btn.getAttribute('data-date'):'';
      if(btn)btn.click();
      var sheetOpen=!!document.querySelector('[data-act=markAll]');
      var before=S.charges.filter(function(c){return c.sessionId===sid}).length;
      if(sheetOpen)document.querySelector('[data-act=markAll]').click();
      var after=S.charges.filter(function(c){return c.sessionId===sid}).map(function(c){return c.amount});
      var rows=S.attendance.filter(function(a){return a.sessionId===sid}).length;
      var left=T.missedSessions().length;
      return JSON.stringify({n:ms.length,want:want,date:date,sheetOpen:sheetOpen,before:before,after:after,rows:rows,left:left});})()""")
    time.sleep(0.5)
    rec('T14', 'كارت «حصص لسه ما اتسجلتش» يفتح التاريخ الصح', r.get('n', 0) > 0 and r.get('date') == r.get('want') and r.get('sheetOpen'), r)
    rec('T15', 'تسجيل حصة فايتة = استحقاق واحد لكل طالب وتختفي من الكارت', r.get('rows', 0) > 0 and len(r.get('after') or []) == r.get('rows') and r.get('left') == 0, r)

    # T16 الحالة الفاضية
    rest(b, dump0)
    r = js(b, """(function(){var T=window.__t,S=T.getS();
      var ms=T.missedSessions();
      ms.forEach(function(m){
        var x=S.sessions.filter(function(z){return z.date===m.date&&z.groupId===m.g.id})[0];
        if(!x)return;
        T.rosterOf(x).forEach(function(st){
          var a=T.attRec(x.id,st.id);
          if(!a)S.attendance.push({id:'e'+Math.random(),sessionId:x.id,studentId:st.id,status:'p',notice:false,noticeAt:''});
          else a.status='p';
        });
      });
      T.render();
      return JSON.stringify({missed:T.missedSessions().length,empty:document.body.innerText.indexOf('متسجلة')>=0});})()""")
    rec('T16', 'الحالة الفاضية للكارت تظهر لما مفيش حصص فايتة', r.get('missed') == 0 and r.get('empty'), r)

    b.close()
    ok = sum(1 for x in OUT if x['ok'])
    print('\nTOTAL %d/%d' % (ok, len(OUT)))
    open('/tmp/suite1.json', 'w').write(json.dumps(OUT, ensure_ascii=False, indent=1))


main()
