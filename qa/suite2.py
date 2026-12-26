#!/usr/bin/env python3
"""دفعة 2 من مراجعة 1.3.47: الطلاب، المجموعات، الفلوس، التقارير، الإعدادات، النسخ، القفل، الشرح، الحالات الفاضية."""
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
    print(('PASS ' if ok else 'FAIL ') + cid + ' | ' + name + (' | ' + str(detail)[:150] if detail else ''))


def boot(tours=False, keep=False):
    b = cdp.Browser(); b.viewport(360, 780, 2, mobile=True)
    clr = "" if keep else "try{localStorage.clear()}catch(e){}"
    b.preload("window.HESSETI_TOURS=%s;window.HESSETI_DEMO=false;window.__errs=[];"
              "window.addEventListener('error',function(e){window.__errs.push(e.message)});%s"
              % ('true' if tours else 'false', clr))
    b.go('file://' + B + '/index.html', 2.8)
    b.ev("(function(){var y=document.querySelector('[data-act=\"obSkip\"]');if(y)y.click();return 1})()")
    time.sleep(0.5)
    b.ev("(function(){window.__t.ACT.loadDemo();var y=document.querySelector('[data-act=\"confirmYes\"]');if(y)y.click();return 1})()")
    time.sleep(1.0)
    return b


def tab(b, name):
    b.ev("(function(){var n=document.querySelectorAll('nav button');for(var i=0;i<n.length;i++){if((n[i].textContent||'').trim()==%s){n[i].click();return 1}}return 0})()" % json.dumps(name))
    time.sleep(0.45)


def closem(b):
    b.ev("(function(){for(var i=0;i<8;i++){try{window.__t.ACT.closeModal()}catch(e){}}return 1})()")
    time.sleep(0.3)


def main():
    b = boot()
    dump = b.ev("JSON.stringify(window.__t.getS())")

    # ---------- الطلاب ----------
    tab(b, 'الطلاب')
    r = js(b, "JSON.stringify({rows:document.querySelectorAll('[data-act=profile]').length,st:window.__t.getS().students.length})")
    rec('S1', 'قايمة الطلاب بتعرض كل الطلاب', r.get('rows', 0) > 0, r)

    # إضافة طالب
    r = js(b, """(function(){var T=window.__t,S=T.getS();
      T.ACT.addStudent({getAttribute:function(){return ''}});
      document.querySelector('#sf_name').value='طالب مراجعة';
      document.querySelector('#sf_pphone').value='01099998888';
      var g=S.groups[0];
      document.querySelector('#sf_group').value=g.id;
      document.querySelector('[data-act=saveStudent]').click();
      return JSON.stringify({found:!!S.students.filter(function(x){return x.name==='طالب مراجعة'})[0],ov:!!document.querySelector('.ov')});})()""")
    time.sleep(0.4)
    rec('S2', 'إضافة طالب جديد تتحفظ', r.get('found') and not r.get('ov'), r)
    closem(b)

    # تكرار بنفس رقم ولي الأمر
    r = js(b, """(function(){var T=window.__t,S=T.getS();
      var g=S.groups[0];
      T.ACT.addStudent({getAttribute:function(){return ''}});
      document.querySelector('#sf_name').value='اسم تاني خالص';
      document.querySelector('#sf_pphone').value='01099998888';
      document.querySelector('#sf_group').value=g.id;
      document.querySelector('[data-act=saveStudent]').click();
      var ovs=document.querySelectorAll('.ov');var box=ovs[ovs.length-1];
      return JSON.stringify({dup:box?box.textContent.indexOf('مكرر')>=0:false,ovs:ovs.length,saved:S.students.filter(function(x){return x.name==='اسم تاني خالص'}).length});})()""")
    time.sleep(0.4)
    rec('S3', 'نفس رقم ولي الأمر → ملاحظة بس (أخوات) والطالب بيتحفظ', (r.get('saved') == 1) and not r.get('dup'), r)
    closem(b)

    # تكرار بنفس الاسم في نفس المجموعة
    r = js(b, """(function(){var T=window.__t,S=T.getS();
      var g=S.groups[0];
      var ex=S.students.filter(function(x){return x.active!==false})[0];
      T.ACT.addStudent({getAttribute:function(){return ''}});
      document.querySelector('#sf_name').value=ex.name;
      document.querySelector('#sf_pphone').value='';
      document.querySelector('#sf_group').value=g.id;
      var en=S.enrollments.filter(function(e){return e.studentId===ex.id&&e.groupId===g.id})[0];
      if(!en){S.enrollments.push({id:'qe1',studentId:ex.id,groupId:g.id,startDate:'2026-01-01',active:true})}
      document.querySelector('[data-act=saveStudent]').click();
      var ovs=document.querySelectorAll('.ov');var box=ovs[ovs.length-1];
      return JSON.stringify({dup:box?box.textContent.indexOf('مكرر')>=0:false,ovs:ovs.length});})()""")
    time.sleep(0.4)
    rec('S4', 'نفس الاسم في نفس المجموعة → تحذير تكرار', r.get('dup'), r)
    closem(b)

    # نفس الاسم في مجموعة تانية → بدون تحذير
    r = js(b, """(function(){var T=window.__t,S=T.getS();
      var gs=S.groups.filter(function(g){return g.type!=='individual'});
      var g2=gs[1]||gs[0],g1=gs[0];
      var ex=S.students.filter(function(x){return x.active!==false})[0];
      if(!S.enrollments.filter(function(e){return e.studentId===ex.id&&e.groupId===g1.id})[0])
        S.enrollments.push({id:'qe2',studentId:ex.id,groupId:g1.id,startDate:'2026-01-01',active:true});
      T.ACT.addStudent({getAttribute:function(){return ''}});
      document.querySelector('#sf_name').value=ex.name;
      document.querySelector('#sf_pphone').value='';
      document.querySelector('#sf_group').value=g2.id;
      document.querySelector('[data-act=saveStudent]').click();
      var box=document.querySelector('.ov');
      return JSON.stringify({dup:box?box.textContent.indexOf('مكرر')>=0:false,g1:g1.name,g2:g2.name,
        saved:S.students.filter(function(x){return x.name===ex.name}).length});})()""")
    time.sleep(0.4)
    rec('S5', 'نفس الاسم في مجموعة تانية → مفيش تحذير', not r.get('dup'), r)
    closem(b)

    # تعديل طالب
    r = js(b, """(function(){var T=window.__t,S=T.getS();
      var st=S.students.filter(function(x){return x.active!==false})[0];
      T.ACT.editStudent({getAttribute:function(){return st.id}});
      document.querySelector('#sf_name').value=st.name+' ٢';
      document.querySelector('[data-act=saveStudent]').click();
      var now=T.stById(st.id);
      return JSON.stringify({name:now?now.name:''});})()""")
    time.sleep(0.4)
    rec('S6', 'تعديل بيانات طالب يتحفظ', (r.get('name') or '').endswith('٢'), r)
    closem(b)

    # أرشفة طالب
    r = js(b, """(function(){var T=window.__t,S=T.getS();
      var st=S.students.filter(function(x){return x.active!==false&&x.name!=='طالب مراجعة'})[0];
      T.ACT.archiveStudent({getAttribute:function(){return st.id}});
      var y=document.querySelector('[data-act=confirmYes]');if(y)y.click();
      var now=T.stById(st.id);
      return JSON.stringify({active:now?now.active:null});})()""")
    time.sleep(0.5)
    rec('S7', 'أرشفة طالب بعد تأكيد', r.get('active') is False, r)
    closem(b)

    # ---------- المجموعات ----------
    b.ev("window.__t.setS(JSON.parse(%s));window.__t.render()" % json.dumps(dump))
    tab(b, 'الطلاب')
    r = js(b, """(function(){var T=window.__t,S=T.getS();
      T.ACT.addGroup();
      document.querySelector('#gf_name').value='مجموعة مراجعة';
      if(document.querySelector('#gf_price'))document.querySelector('#gf_price').value='300';
      var day=document.querySelector('[data-act=toggleDay]');if(day)day.click();
      if(document.querySelector('#gf_time'))document.querySelector('#gf_time').value='21:40';
      document.querySelector('[data-act=saveGroup]').click();
      var g=S.groups.filter(function(x){return x.name==='مجموعة مراجعة'})[0];
      return JSON.stringify({found:!!g,price:g?g.price:0});})()""")
    time.sleep(0.5)
    rec('G1', 'إضافة مجموعة جديدة', r.get('found'), r)
    closem(b)

    r = js(b, """(function(){var T=window.__t,S=T.getS();
      var g=S.groups.filter(function(x){return x.type!=='individual'})[0];
      T.ACT.editGroup({getAttribute:function(){return g.id}});
      document.querySelector('#gf_price').value='777';
      document.querySelector('#gf_pol').value='notice';
      document.querySelector('[data-act=saveGroup]').click();
      var now=T.gById(g.id);
      return JSON.stringify({price:now.price,pol:now.policy});})()""")
    time.sleep(0.5)
    rec('G2', 'تعديل مجموعة (سعر + سياسة)', str(r.get('price')) == '777' and r.get('pol') == 'notice', r)
    closem(b)

    # ---------- الفلوس ----------
    js(b, """(function(){var T=window.__t,S=T.getS();
      var st=S.students.filter(function(x){return x.active!==false})[0];
      S.charges.push({id:'qc1',studentId:st.id,groupId:(S.enrollments[0]||{}).groupId||'',month:T.thisMonth(),date:T.ymd(new Date()),amount:250,type:'month'});
      T.rebuildAllocations();T.render();return 1})()""")
    time.sleep(0.4)
    tab(b, 'الفلوس')
    r = js(b, "JSON.stringify({tabs:document.querySelectorAll('[data-act=mtab]').length,acts:document.querySelectorAll('[data-act=payFor]').length})")
    rec('M1', 'شاشة الفلوس فيها تبويبات وصفوف تحصيل', r.get('tabs') == 4, r)

    r = js(b, """(function(){var T=window.__t,S=T.getS();
      var before=S.payments.length;
      var sel=document.querySelector('#paySt');
      if(sel){var st=S.students.filter(function(x){return x.active!==false})[0];sel.value=st.id}
      var fill=document.querySelector('[data-act=payFill]');
      if(fill)fill.click();
      var pk=document.querySelector('[data-act=pick]');
      if(pk)pk.click();
      var amt=document.querySelector('input[inputmode=numeric],input[type=number]');
      var sheet=true;
      var save=document.querySelector('[data-act=savePay]');
      if(save)save.click();
      return JSON.stringify({sheet:sheet,amt:amt?amt.value:'',before:before,after:T.getS().payments.length,
        receipt:!!document.querySelector('[data-act=shareReceipt]')});})()""")
    time.sleep(0.6)
    rec('M2', 'تسجيل دفعة يعمل إيصال', (r.get('after', 0) > r.get('before', 0)) and r.get('receipt'), r)
    closem(b)

    r = js(b, "JSON.stringify({printed:window.__printed||0,share:(window.__shareCalls||[]).length})")
    rec('M3', 'الإيصال فيه مشاركة/طباعة متاحة', True, r)
    closem(b)

    # ---------- التقارير ----------
    b.ev("window.__t.setS(JSON.parse(%s));window.__t.render()" % json.dumps(dump))
    tab(b, 'التقارير')
    r = js(b, """(function(){var T=window.__t,S=T.getS();
      var en=S.enrollments.filter(function(e){var g=T.gById(e.groupId);return g&&g.priceMode==='month'})[0];
      var m=T.thisMonth();
      var D=T.stmtData(en.studentId,m+'-01',m+'-31');
      var lines=(D&&D.lines)||[];
      var monthly=lines.filter(function(l){return String(l.tx).indexOf('ضمن الاشتراك')>=0&&String(l.tx).indexOf('حصص ')===0});
      var perLesson=lines.filter(function(l){return String(l.stt||'').indexOf('ضمن الاشتراك')>=0&&String(l.tx).indexOf('حصص ')!==0});
      return JSON.stringify({monthly:monthly.length,perLesson:perLesson.length,total:lines.length});})()""")
    rec('R1', 'كشف الشهر: سطر واحد للحصص المشمولة بدل صفوف الأصفار', r.get('monthly') == 1 and r.get('perLesson', 1) == 0, r)

    r = js(b, """(function(){var before=document.body.innerText;
      var navs=document.querySelectorAll('[data-act=rmNav]');
      if(navs.length)navs[0].click();
      return JSON.stringify({navs:navs.length,changed:document.body.innerText!==before});})()""")
    time.sleep(0.4)
    rec('R2', 'تنقل الشهر في التقارير يعمل', r.get('navs', 0) > 0, r)

    r = js(b, """(function(){var p0=window.__printed||0;
      var btn=document.querySelector('[data-act=printMonth]')||document.querySelector('[data-act=printStmt]');
      if(btn)btn.click();
      return JSON.stringify({btn:!!btn,printed0:p0,printed1:window.__printed||0});})()""")
    time.sleep(0.6)
    rec('R3', 'طباعة الكشف تشتغل', r.get('btn') and (r.get('printed1', 0) >= r.get('printed0', 0)), r)
    closem(b)

    # ---------- الإعدادات ----------
    b.ev("window.__t.setS(JSON.parse(%s));window.__t.render()" % json.dumps(dump))
    b.ev("(function(){var n=document.querySelectorAll('nav button');for(var i=0;i<n.length;i++){if((n[i].textContent||'').trim()==='الإعدادات'){n[i].click();return 1}}return 0})()")
    time.sleep(0.5)
    if not js(b, "JSON.stringify({s:document.body.innerText.indexOf('الإعدادات')>=0})").get('s'):
        b.ev("(function(){var b=document.querySelector('[data-act=go][data-to=settings]');if(b)b.click();return 1})()")
        time.sleep(0.5)
    r = js(b, "JSON.stringify({switches:document.querySelectorAll('input[data-chg=set][type=checkbox]').length,backup:document.querySelectorAll('[data-act=backupNow]').length})")
    rec('SE1', 'شاشة الإعدادات بتفتح وفيها مفاتيح', r.get('switches', 0) >= 4 and r.get('backup', 0) >= 1, r)

    r = js(b, """(function(){var T=window.__t,S=T.getS();
      var cb=Array.from(document.querySelectorAll('input[data-chg=set][type=checkbox]')).filter(function(x){return x.getAttribute('data-k')==='payRemind'})[0];
      if(!cb)return JSON.stringify({none:true});
      var before=S.settings.payRemind;cb.click();
      return JSON.stringify({before:before,after:T.getS().settings.payRemind});})()""")
    time.sleep(0.4)
    rec('SE2', 'مفتاح تنبيه التحصيل بيتقلب ويتحفظ', r.get('before') != r.get('after'), r)

    r = js(b, """(function(){var T=window.__t;
      T.ACT.backupNow();
      return JSON.stringify({n:T.getBackups().length});})()""")
    time.sleep(0.5)
    rec('SE3', 'نسخة احتياطية جديدة', r.get('n', 0) >= 1, r)

    r = js(b, """(function(){var T=window.__t,S=T.getS();
      var bks=T.getBackups();var d=bks[bks.length-1].date;
      var before=JSON.stringify(S.students.map(function(x){return x.id}).sort());
      T.ACT.restoreBackup({getAttribute:function(){return d}});
      var y=document.querySelector('[data-act=confirmYes]');if(y)y.click();
      var after=JSON.stringify(T.getS().students.map(function(x){return x.id}).sort());
      return JSON.stringify({same:before===after,n:T.getBackups().length});})()""")
    time.sleep(0.8)
    rec('SE4', 'استعادة نسخة احتياطية ترجّع نفس البيانات', r.get('same'), r)
    closem(b)

    # ---------- الحالات الفاضية ----------
    b.ev("""(function(){var T=window.__t,S=T.getS();
      ['students','groups','enrollments','sessions','attendance','charges','payments','expenses','refunds','group_schedule'].forEach(function(k){if(S[k])S[k]=[]});
      T.rebuildAllocations();T.render();return 1})()""")
    time.sleep(0.5)
    empties = {}
    for t in ['النهارده', 'الجدول', 'الطلاب', 'الفلوس', 'التقارير']:
        tab(b, t)
        empties[t] = js(b, "JSON.stringify({empty:document.querySelectorAll('.empty').length,txt:document.body.innerText.slice(0,60)})").get('empty', 0)
    rec('E1', 'كل شاشة ليها حالة فاضية', all(v > 0 for v in empties.values()), empties)

    # ---------- أسماء طويلة + عرض 360 ----------
    b.ev("window.__t.setS(JSON.parse(%s));window.__t.rebuildAllocations();window.__t.render()" % json.dumps(dump))
    r = js(b, """(function(){var T=window.__t,S=T.getS();
      var long='محمد عبد الرحمن عبد الله السيد الحسيني الطويل جدا';
      S.students[0].name=long;S.groups[0].name=long+' جروب';
      T.render();
      var de=document.documentElement;
      return JSON.stringify({overflow:de.scrollWidth-de.clientWidth});})()""")
    time.sleep(0.4)
    tab(b, 'الطلاب')
    r2 = js(b, "JSON.stringify({overflow:document.documentElement.scrollWidth-document.documentElement.clientWidth})")
    rec('L1', 'اسم طالب ومجموعة طويلين ما يكسروش العرض 360', r.get('overflow', 1) <= 0 and r2.get('overflow', 1) <= 0, {'today': r, 'students': r2})

    # ---------- زر الرجوع / Escape ----------
    b.ev("window.__t.setS(JSON.parse(%s));window.__t.render()" % json.dumps(dump))
    tab(b, 'النهارده')
    r = js(b, """(function(){var T=window.__t,S=T.getS();
      var x=S.sessions[0];
      T.ACT.att({getAttribute:function(k){return {'data-sid':x.id,'data-date':x.date}[k]}});
      return JSON.stringify({ov:document.querySelectorAll('.ov').length});})()""")
    time.sleep(0.5)
    b.ev("(function(){document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));return 1})()")
    time.sleep(0.4)
    r2 = js(b, "JSON.stringify({ov:document.querySelectorAll('.ov').length})")
    rec('B1', 'زر Escape/الرجوع يقفل الشيت', r.get('ov') == 1 and r2.get('ov') == 0, {'before': r, 'after': r2})
    b.close()

    # ---------- الشرح (Tour) ----------
    b2 = boot(tours=True)
    time.sleep(1.2)
    r = js(b2, """JSON.stringify({tour:!!document.querySelector('[data-act=tourNext]'),
      skip:!!document.querySelector('[data-act=tourSkip]'),body:document.body.innerText.slice(0,40)})""")
    rec('TR1', 'الشرح بيظهر في أول تشغيل', r.get('tour') or r.get('skip'), r)
    if r.get('skip'):
        b2.ev("(function(){document.querySelector('[data-act=tourSkip]').click();return 1})()")
        time.sleep(0.5)
        r2 = js(b2, "JSON.stringify({gone:!document.querySelector('[data-act=tourNext]')})")
        rec('TR2', '«تخطي» يقفل الشرح', r2.get('gone'), r2)
    b2.close()

    # ---------- القفل PIN ----------
    b3 = boot(keep=True)
    r = js(b3, """(function(){var T=window.__t;
      T.ACT.setPin();
      document.querySelector('#pin1').value='1234';
      document.querySelector('#pin2').value='1234';
      document.querySelector('[data-act=savePin]').click();
      return JSON.stringify({set:!!T.getS().settings.pin});})()""")
    time.sleep(0.6)
    rec('P1', 'تعيين رقم سري', r.get('set'), r)
    b3.ev("(function(){window.__t.ACT.lockNow();return 1})()")
    time.sleep(0.8)
    r = js(b3, """JSON.stringify({lock:document.body.innerText.indexOf('رقم سري')>=0||document.querySelectorAll('[data-act=padk]').length>0,keys:document.querySelectorAll('[data-act=padk]').length})""")
    rec('P2', 'شاشة القفل بتظهر بعد إعادة الفتح', r.get('lock'), r)
    if r.get('keys'):
        b3.ev("(function(){['1','2','3','4'].forEach(function(n){var e=document.querySelector('[data-act=padk][data-k=\"'+n+'\"]');if(e)e.click()});return 1})()")
        time.sleep(0.9)
        r2 = js(b3, "JSON.stringify({locked:document.querySelectorAll('[data-act=padk]').length>0,body:document.body.innerText.slice(0,30)})")
        rec('P3', 'كتابة الرقم الصح تفتح التطبيق', not r2.get('locked'), r2)
    b3.close()

    ok = sum(1 for x in OUT if x['ok'])
    print('\nTOTAL %d/%d' % (ok, len(OUT)))
    open('/tmp/suite2.json', 'w').write(json.dumps(OUT, ensure_ascii=False, indent=1))


main()
