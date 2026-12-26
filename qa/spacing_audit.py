import json, sys, time
sys.path.insert(0,'/workspace/qa')
import cdp
TAG=sys.argv[1] if len(sys.argv)>1 else 'after'
B='/workspace/qa/site-test2'
SCREENS=['today','money','students','groups','reports']
WID=[360,390,412]

JS_AUDIT = r"""
(function(){
 function px(v){return Math.round(v*10)/10}
 function textNodes(root){
   var out=[];
   var all=root.querySelectorAll('.kv,.li,.colsum,.mid,.crow-amt,.stat,.badge,.amt,.clabel,.clbl,.cval');
   return Array.from(all);
 }
 var res={overflow:0,minGap:999,cardInsets:[],pairs:0,tight:[]};
 var view=document.getElementById('view');
 if(!view)return JSON.stringify(res);
 if(view.scrollWidth>view.clientWidth+1)res.overflow=1;
 var cards=Array.from(document.querySelectorAll('#view .card'));
 cards.forEach(function(c){var r=c.getBoundingClientRect();res.cardInsets.push(Math.round(r.right))});
 // المسافة الأفقية بين أي عنصر نصي وجاره
 document.querySelectorAll('#view .kv').forEach(function(kv){
   var kids=Array.from(kv.children);
   if(kids.length<2)return;
   var a=kids[0].getBoundingClientRect(),b=kids[1].getBoundingClientRect();
   var gap = a.left>=b.right? a.left-b.right : (b.left>=a.right? b.left-a.right : -1);
   if(gap>=0){res.pairs++;if(gap<res.minGap)res.minGap=px(gap);if(gap<6)res.tight.push(Math.round(gap))}
   else res.tight.push('overlap');
 });
 document.querySelectorAll('#view .li').forEach(function(li){
   var kids=Array.from(li.children).filter(function(k){return k.offsetWidth>0});
   for(var i=1;i<kids.length;i++){
     var a=kids[i-1].getBoundingClientRect(),b=kids[i].getBoundingClientRect();
     if(Math.abs(a.top-b.top)<4){
       var gap=a.left>=b.right? a.left-b.right : (b.left>=a.right? b.left-a.right : -1);
       if(gap>=0){if(gap<res.minGap)res.minGap=px(gap);if(gap<6)res.tight.push(Math.round(gap))}
     }
   }
 });
 res.insetSpread = res.cardInsets.length? Math.max.apply(null,res.cardInsets)-Math.min.apply(null,res.cardInsets):0;
 res.nCards=cards.length;
 return JSON.stringify(res);
})()
"""

b=cdp.Browser(); b.viewport(360,780,2,mobile=True)
b.preload("window.HESSETI_TOURS=false;window.HESSETI_DEMO=false;try{localStorage.clear()}catch(e){}")
b.go('file://'+B+'/index.html',2.8)
b.ev("(function(){var y=document.querySelector('[data-act=\"obSkip\"]');if(y)y.click();return 1})()"); time.sleep(0.5)
b.ev("(function(){window.__t.ACT.loadDemo();var y=document.querySelector('[data-act=\"confirmYes\"]');if(y)y.click();return 1})()"); time.sleep(1.0)

out=[]
for w in WID:
    b.viewport(w,860,2,mobile=True); time.sleep(0.5)
    for theme in ('light','dark'):
        b.ev("(function(){var T=window.__t,S=T.getS();S.settings.theme='%s';try{T.applyTheme('%s')}catch(e){}\n"
             "document.documentElement.setAttribute('data-theme','%s');T.render();return 1})()" % (theme,theme,theme)); time.sleep(0.5)
        for sc in SCREENS:
            b.ev("(function(){var T=window.__t;T.ui.tab='%s';T.render();window.scrollTo(0,0);return 1})()" % sc); time.sleep(0.45)
            r=b.ev(JS_AUDIT)
            try: d=json.loads(r)
            except Exception: d={'__error':str(r)[:120]}
            d.update({'screen':sc,'w':w,'theme':theme})
            out.append(d)
            if theme=='light' and w==390:
                b.shot('/downloads/qa/audit/sp-%s-%s.png'%(TAG,sc))
        if theme=='dark' and w==390:
            b.ev("(function(){var T=window.__t;T.ui.tab='today';T.render();return 1})()"); time.sleep(0.4)
            b.shot('/downloads/qa/audit/sp-%s-today-dark.png'%TAG)
b.close()
json.dump(out,open('/workspace/qa/spacing_%s.json'%TAG,'w'),ensure_ascii=False)
bad=[x for x in out if x.get('overflow') or x.get('minGap',999)<6 or x.get('insetSpread',0)>1]
print('runs',len(out),'problems',len(bad))
print('minGap',min(x.get('minGap',999) for x in out),'maxInsetSpread',max(x.get('insetSpread',0) for x in out))
for x in bad[:8]: print(' ',x.get('w'),x.get('theme'),x.get('screen'),'gap',x.get('minGap'),'ovf',x.get('overflow'),'inset',x.get('insetSpread'),'tight',x.get('tight')[:4])
