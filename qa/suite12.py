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
    OUT.append({'id':i,'name':n,'ok':bool(ok),'detail':str(d)[:320]})
    print(('PASS ' if ok else 'FAIL ')+i+' | '+n+' | '+str(d)[:280])
b=cdp.Browser(); b.viewport(360,780,2,mobile=True)
b.preload("window.HESSETI_TOURS=false;window.HESSETI_DEMO=false;try{localStorage.clear()}catch(e){}")
b.go('file://'+B+'/index.html',2.8)
b.ev("(function(){var y=document.querySelector('[data-act=\"obSkip\"]');if(y)y.click();return 1})()"); time.sleep(0.5)
b.ev("(function(){window.__t.ACT.loadDemo();var y=document.querySelector('[data-act=\"confirmYes\"]');if(y)y.click();return 1})()"); time.sleep(1.0)

# I1: طالب في مجموعتين — التفصيل بيقول كل جزء في مكانه
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var g0=S.groups.filter(function(x){return x.name.indexOf('فيزياء')>=0})[0];
 var g1=S.groups.filter(function(x){return x.name.indexOf('كيمياء')>=0})[0];
 var st=S.students.filter(function(x){return x.name.indexOf('كريم')>=0})[0];
 S.enrollments.push({id:'e_two',studentId:st.id,groupId:g1.id,customPrice:0,startDate:'2026-11-01',active:true});
 S.charges.push({id:'m_two_'+st.id,g0:0,studentId:st.id,groupId:g1.id,sessionId:'',date:'2026-12-01',month:'2026-12',kind:'month',unit:100,minutes:0,r5:false,amount:100,status:'unpaid',desc:'اشتراك شهري – '+g1.name});
 T.rebuildAllocations();
 T.ACT.collectGroup({getAttribute:function(){return g0.id}});
 var txt=document.body.innerText;
 var SP=T.splitDue(st.id,g0.id);
 var row=Array.from(document.querySelectorAll('.colrow')).filter(function(x){return x.textContent.indexOf('كريم')>=0})[0];
 var rowTxt=row?row.textContent:'';
 return JSON.stringify({month:SP.month,older:SP.older,other:SP.other,total:SP.total,
   rowHasOlder:rowTxt.indexOf('من شهور فاتت')>=0,rowHasOther:rowTxt.indexOf('من مجموعات تانية')>=0,
   rowTxt:rowTxt.slice(0,160),hdr:txt.indexOf('من مجموعات تانية')>=0});})()""")
time.sleep(0.5)
rec('I1','طالب في مجموعتين: «من شهور فاتت» للمجموعة دي و«من مجموعات تانية» للتانية',
    r.get('other')==100 and r.get('rowHasOther') and r.get('hdr') and abs((r.get('month',0)+r.get('older',0)+r.get('other',0))-r.get('total',0))<0.01, r)

# I2: تقرير الشهر — المحصّل ناقص «قفل شهور فاتت» = مجموع كروت المجموعات
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 var m=T.thisMonth(),R=T.monthReport(m);
 var cards=0;S.groups.forEach(function(g){cards+=T.groupDues(g.id,m).paid});
 cards=Math.round(cards*100)/100;
 return JSON.stringify({collected:R.collected,older:R.collectedOlder,cards:cards,
   diff:Math.round((R.collected-R.collectedOlder-cards)*100)/100});})()""")
time.sleep(0.4)
rec('I2','المحصّل − اللي قفل شهور فاتت = مجموع «دفع من الشهر» في كروت المجموعات',
    abs(r.get('diff',9))<0.02, r)

# I3: السطر ظاهر في شاشة التقارير
r=js(b,"""(function(){var T=window.__t,S=T.getS();
 T.ui.tab='reports';T.render();
 var t=document.body.innerText;
 return JSON.stringify({line:t.indexOf('قفل شهور فاتت')>=0,hasCollected:t.indexOf('المحصّل')>=0});})()""")
time.sleep(0.4)
rec('I3','سطر «منه X قفل شهور فاتت» جنب المحصّل في التقارير', r.get('line') and r.get('hasCollected'), r)

ok=sum(1 for x in OUT if x['ok'])
print('\nTOTAL %d/%d'%(ok,len(OUT)))
json.dump(OUT,open('/workspace/qa/suite12_out.json','w'),ensure_ascii=False)
b.close()
