#!/usr/bin/env python3
"""ريجريشن 1.3.47: نفس البيانات على الكود القديم والجديد — لازم كل الأرصدة تتطابق + استعادة نسخة."""
import io, json, os, shutil, sys, time, subprocess
sys.path.insert(0, '/workspace/qa')
import cdp

OLD = '/workspace/qa/site-old'
NEW = '/workspace/qa/site-test'

HOOK = ("\nwindow.__t={getS:function(){return S},setS:function(v){S=v},save:save,"
        "ledger:ledger,settleInfo:settleInfo,rebuildAllocations:rebuildAllocations,"
        "getBackups:getBackups,enrollsOfStudent:enrollsOfStudent,gById:gById,stById:stById,"
        "thisMonth:thisMonth,ACT:ACT,render:render,ui:ui,r2:r2,applyTheme:applyTheme,"
        "refreshAll:refreshAll,migrate:migrate,absenceCharged:absenceCharged,getSessionById:getSessionById,charges:function(){return S.charges},"
        "payments:function(){return S.payments}};\n")


def build_new():
    shutil.rmtree(NEW, ignore_errors=True)
    shutil.copytree('/workspace/qa/site', NEW)
    html = io.open('/workspace/hesseti/app/assets/index.html', encoding='utf-8').read()
    q = os.path.join(NEW, 'index.html')
    i = html.rindex('})();')
    io.open(q, 'w', encoding='utf-8').write(html[:i] + HOOK + html[i:])
    print('site-new built from working tree')


def build_old():
    shutil.rmtree(OLD, ignore_errors=True)
    shutil.copytree('/workspace/qa/site', OLD)
    html = subprocess.check_output(['git', '-C', '/workspace/hesseti', 'show',
                                    'HEAD:app/assets/index.html']).decode('utf-8')
    io.open(os.path.join(OLD, 'index.html'), 'w', encoding='utf-8').write(html)
    p = os.path.join(OLD, 'index.html')
    s = io.open(p, encoding='utf-8').read()
    i = s.rindex('})();')
    io.open(p, 'w', encoding='utf-8').write(s[:i] + HOOK + s[i:])
    print('site-old built from HEAD')


SNAP = r"""
(function(){
  var T=window.__t,S=T.getS();
  T.rebuildAllocations();
  var st=[],tc=0,tp=0;
  S.students.forEach(function(x){
    if(x.active===false)return;
    var d=T.ledger(x.id).due;
    st.push({id:x.id,due:Math.round(d*100)/100});
  });
  S.charges.forEach(function(c){tc+=+c.amount||0});
  S.payments.forEach(function(p){tp+=+p.amount||0});
  var sets=[];
  S.enrollments.forEach(function(e){
    var g=T.gById(e.groupId);if(!g)return;
    var m=T.thisMonth();
    var s=T.settleInfo(e.studentId,e.groupId,m);
    sets.push({st:e.studentId,g:e.groupId,m:m,price:s.price,att:s.att,value:s.value,paid:s.paid,owes:s.owes,refund:s.refund});
  });
  var dbg=[];
  S.attendance.forEach(function(r){
    var se=T.getSessionById(r.sessionId);if(!se)return;
    var g=T.gById(se.groupId);if(!g)return;
    if(String(se.date||'').slice(0,7)!==T.thisMonth())return;
    dbg.push({st:r.studentId,g:se.groupId,sid:se.id,date:se.date,status:r.status,notice:!!r.notice,noticeAt:r.noticeAt||'',extra:!!se.extra,canc:se.status==='cancelled',ch:T.absenceCharged(g,r)});
  });
  return JSON.stringify({dbg:dbg,students:st,charges:Math.round(tc*100)/100,payments:Math.round(tp*100)/100,
    count:{students:S.students.length,charges:S.charges.length,payments:S.payments.length,att:S.attendance.length,sessions:S.sessions.length},
    settle:sets});
})()
"""


SHIFT_JS = ("(function(){var R=Date,S=%d;function F(){if(arguments.length===0)return new R(R.now()+S);"
            "if(arguments.length===1)return new R(arguments[0]);"
            "return new R(arguments[0],arguments[1],arguments[2]||1,arguments[3]||0,arguments[4]||0,arguments[5]||0,arguments[6]||0)}"
            "F.now=function(){return R.now()+S};F.prototype=R.prototype;window.Date=F;})();")


def browser():
    b = cdp.Browser()
    b.viewport(390, 780, 2, mobile=True)
    # تاريخ التوليد مثبّت عشان الريجريشن يبقى قابل للتكرار في أي وقت
    fixed = os.environ.get('FIXED_LOCAL', '2026-12-24T23:50:00')
    try:
        import datetime as _dt
        ft = _dt.datetime.strptime(fixed, '%Y-%m-%dT%H:%M:%S')
        fixed_ms = int(ft.timestamp() * 1000)
    except Exception:
        fixed_ms = None
    shift = int(os.environ.get('DATE_SHIFT_MS', str(fixed_ms - int(time.time() * 1000)) if fixed_ms else '0'))
    pre = "window.HESSETI_TOURS=false;window.HESSETI_DEMO=false;try{localStorage.clear()}catch(e){}"
    if shift:
        pre = (SHIFT_JS % shift) + pre
    b.preload(pre)
    return b


def open_app(b, path):
    b.go('file://' + path + '/index.html', 2.6)
    b.click_text('تخطّي')
    time.sleep(0.6)
    b.ev("(function(){var o=document.querySelector('.ov');if(o){var c=o.querySelector('[data-act=\"close\"],.x');if(c)c.click()}return 1})()")
    time.sleep(0.4)


def main():
    build_old()
    build_new()

    b = browser(); open_app(b, OLD)
    print('demo:', b.ev("(function(){try{window.__t.ACT.loadDemo();var y=document.querySelector('[data-act=\"confirmYes\"]');if(y){y.click();return 'confirmed'}return 'no confirm'}catch(e){return 'ERR '+e.message}})()"))
    time.sleep(1.0)
    old_snap = b.ev(SNAP)
    dump = b.ev("JSON.stringify(window.__t.getS())")
    io.open('/workspace/qa/reg_dump.json', 'w', encoding='utf-8').write(dump)
    import hashlib
    print('SNAPSHOT /workspace/qa/reg_dump.json sha256=%s' % hashlib.sha256(dump.encode('utf-8')).hexdigest())
    print('OLD snapshot:', old_snap[:200], '...')
    b.close()

    b = browser(); open_app(b, NEW)
    print('load:', b.ev("(function(){try{window.__t.setS(JSON.parse(%s));window.__t.rebuildAllocations();window.__t.render();return 'ok'}catch(e){return 'ERR '+e.message}})()"
                        % json.dumps(dump)))
    time.sleep(0.6)
    new_snap = b.ev(SNAP)
    print('NEW snapshot:', new_snap[:200], '...')

    a = json.loads(old_snap); c = json.loads(new_snap)
    same_st = a['students'] == c['students']
    same_money = (a['charges'], a['payments']) == (c['charges'], c['payments'])
    same_settle = a['settle'] == c['settle']
    print('MATCH students:', same_st, '| money:', same_money, '| settle:', same_settle)
    if not same_st:
        diff = [(x, y) for x, y in zip(a['students'], c['students']) if x != y]
        print('DIFF students:', diff[:10])
    if not same_settle:
        cm = {(x['st'], x['g']): x for x in c['settle']}
        for x in a['settle']:
            y = cm.get((x['st'], x['g']))
            if y != x:
                print('DIFF settle st=%s g=%s OLD=%s NEW=%s' % (x['st'], x['g'], json.dumps(x), json.dumps(y)))

    # نسخة احتياطية + استعادة على الكود الجديد
    print('backup:', b.ev("(function(){try{window.__t.ACT.backupNow();var b=window.__t.getBackups();return JSON.stringify({n:b.length,date:b[b.length-1]&&b[b.length-1].date})}catch(e){return 'ERR '+e.message}})()"))
    time.sleep(0.5)
    print('restore:', b.ev("""(function(){try{
      var b=window.__t.getBackups();var d=b[b.length-1].date;
      window.__t.ACT.restoreBackup({getAttribute:function(){return d}});
      var y=document.querySelector('[data-act="confirmYes"]');if(y){y.click();return 'clicked'}
      return 'no confirm button';
    }catch(e){return 'ERR '+e.message}})()"""))
    time.sleep(0.8)
    after = b.ev(SNAP)
    d = json.loads(after)
    print('AFTER RESTORE match:', d['students'] == a['students'], '| money:', (d['charges'], d['payments']) == (a['charges'], a['payments']))
    b.close()

    db = {d['sid'] + d['st']: d for d in a['dbg']}
    dc = {d['sid'] + d['st']: d for d in c['dbg']}
    flips = [(db[k], dc[k]) for k in db if k in dc and db[k] != dc[k]]
    print('DBG rows old=%d new=%d flips=%d' % (len(a['dbg']), len(c['dbg']), len(flips)))
    for x, y in flips[:6]:
        print('FLIP OLD=%s NEW=%s' % (json.dumps(x, ensure_ascii=False), json.dumps(y, ensure_ascii=False)))
    print('SUMMARY', json.dumps({'same_students': same_st, 'same_money': same_money,
                                 'same_settle': same_settle, 'restore_ok': d['students'] == a['students'],
                                 'old': a['count'], 'new': c['count'],
                                 'charges': a['charges'], 'payments': a['payments'],
                                 'n_students': len(a['students'])}))


if __name__ == '__main__':
    main()
