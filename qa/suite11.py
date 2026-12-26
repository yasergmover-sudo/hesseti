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
    print(('PASS ' if ok else 'FAIL ')+i+' | '+n+' | '+str(d)[:260])
b=cdp.Browser(); b.viewport(360,780,2,mobile=True)
b.preload("window.HESSETI_TOURS=false;window.HESSETI_DEMO=false;try{localStorage.clear()}catch(e){}")
b.go('file://'+B+'/index.html',2.8)
b.ev("(function(){var y=document.querySelector('[data-act=\"obSkip\"]');if(y)y.click();return 1})()"); time.sleep(0.5)
b.ev("(function(){window.__t.ACT.loadDemo();var y=document.querySelector('[data-act=\"confirmYes\"]');if(y)y.click();return 1})()"); time.sleep(1.0)

# H1: التحصيل بيعرض رقمين بنطاقين + التفصيل، والمجموعتين متطابقتين
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var g=S.groups.filter(function(x){return x.active!==false&&x.type!=='individual'})[0];
 T.ACT.collectGroup({getAttribute:function(){return g.id}});
 var txt=document.body.innerText;
 var GD=T.groupDues(g.id,T.thisMonth());
 var L=T.ledger;var tot=0;S.enrollments.filter(function(e){return e.groupId===g.id}).forEach(function(e){var d=L(e.studentId).due;if(d>0)tot+=d});
 tot=Math.round(tot*100)/100;
 return JSON.stringify({monthShown:txt.indexOf('متبقي في الشهر ده')>=0,
   totalShown:txt.indexOf('إجمالي عليهم')>=0,
   groupDue:GD.due,total:tot,older:Math.round((tot-GD.due)*100)/100,
   olderWord:txt.indexOf('من شهور فاتت')>=0});})()""")
time.sleep(0.5)
rec('H1','شاشة التحصيل بتفصل «الشهر ده» عن «إجمالي عليهم» وتقول اللي من شهور فاتت',
    r.get('monthShown') and r.get('totalShown') and (r.get('older',0)>0)==r.get('olderWord'), r)

# H2: خمس صفوف المراجع — الرقمين لكل طالب
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var out=[];
 S.groups.filter(function(x){return x.active!==false}).forEach(function(g){
   var GD=T.groupDues(g.id,T.thisMonth()),gm={};
   GD.rows.forEach(function(r0){gm[r0.st.id]=r0.due});
   var rows=T.colRows(g);
   rows.forEach(function(x){
     var tot=Math.round(x.L.due*100)/100,m=Math.round((gm[x.s.id]||0)*100)/100;
     if(tot>0.001)out.push({g:g.name,st:x.s.name,total:tot,month:m,older:Math.round((tot-m)*100)/100});
   });
 });
 out.sort(function(a,b){return b.older-a.older});
 return JSON.stringify({n:out.length,sample:out.slice(0,5),mismatch:out.filter(function(x){return x.older<-0.001}).length});})()""")
time.sleep(0.4)
rec('H2','كل صف: الإجمالي = الشهر ده + شهور فاتت (مفيش سالب)',
    r.get('n',0)>0 and r.get('mismatch')==0, r)

# H3: التراجع بيرجّع الدفعة اللي اتقبضت من هنا مش آخر دفعة النهارده
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var g=S.groups.filter(function(x){return x.active!==false&&x.type!=='individual'})[0];
 T.ACT.collectGroup({getAttribute:function(){return g.id}});
 var row=document.querySelector('[data-act=colQ]');
 if(!row)return JSON.stringify({none:true});
 var sid=row.getAttribute('data-id');
 row.click();
 var p1=S.payments[S.payments.length-1];
 /* دفعة تانية النهارده لنفس الطالب بعدها */
 var p2=T.addPayment(sid,5,'cash',T.today(),'دفعة تانية');
 T.render();
 var undo=document.querySelector('[data-act=colUndo][data-id="'+sid+'"]');
 if(!undo)return JSON.stringify({noUndo:true});
 undo.click();
 var yes=document.querySelector('[data-act=confirmYes]');if(yes)yes.click();
 var rf=(S.refunds||[]).filter(function(r){return r.of});
 return JSON.stringify({p1:p1.id,p2:p2.id,reversed:rf.map(function(r){return r.of}),
   gids:rf.map(function(r){return r.groupId}),gid:g.id});})()""")
time.sleep(0.6)
rec('H3','«تراجع» بيرجّع الدفعة اللي اتقبضت من الشاشة (مش آخر دفعة النهارده)',
    r.get('reversed')==[r.get('p1')] and r.get('p2') not in (r.get('reversed') or []), r)
rec('H4','المرتجع بياخد groupId المجموعة اللي اتحصّلت منها',
    r.get('gids') and r.get('gids')[0]==r.get('gid'), r)

# H5: شرح سياسة الغياب تحت الخانة وفي شيت الشرح بنفس الكلمات
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var g=S.groups.filter(function(x){return x.active!==false})[0];
 T.ACT.editGroup({getAttribute:function(){return g.id}});
 var ex=document.getElementById('absExpl');
 var inForm=ex?ex.textContent:'';
 var lbl=document.querySelector('label[for=gf_pol]');
 var name=lbl?lbl.textContent.trim():'';
 T.ACT.helpAbs();
 var sheet=document.body.innerText;
 T.closeModal();
 T.ui.tab='settings';T.render();
 var setTxt=document.body.innerText;
 var l1='بالحصة (50 ج): لو «آدم» غاب وما أخطرش، الـ50 بتتحسب عليه.';
 var l2='بالشهر (600 ج): غياب «آدم» مش بينقص الـ600.';
 return JSON.stringify({name:name,form:inForm,sheetHas:sheet.indexOf(l1)>=0&&sheet.indexOf(l2)>=0,setHas:setTxt.indexOf(l1)>=0&&setTxt.indexOf(l2)>=0});})()""")
time.sleep(0.5)
rec('H5','الشرح تحت «سياسة الغياب» بنفس كلمات شيت الشرح وفي الإعدادات كمان',
    'سياسة الغياب' in (r.get('name') or '') and (r.get('form') or '').startswith('بالحصة') and 'بالشهر (600 ج): غياب' in (r.get('form') or '') and r.get('sheetHas') and r.get('setHas'), r)

ok=sum(1 for x in OUT if x['ok'])
print('\nTOTAL %d/%d'%(ok,len(OUT)))
json.dump(OUT,open('/workspace/qa/suite11_out.json','w'),ensure_ascii=False)
b.close()
