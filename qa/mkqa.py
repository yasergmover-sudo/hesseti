#!/usr/bin/env python3
"""بناء نسخة فحص من app/assets مع جسر HessetiNative + hook كامل."""
import io, os, shutil, subprocess, sys

SRC='/workspace/hesseti/app/assets'
def build(dst, extra_hook=''):
    # جسر أصلي من mkstub (site) — نعيد استخدام نفس السكربت
    subprocess.check_call([sys.executable,'/workspace/qa/mkstub.py'])
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree('/workspace/qa/site', dst)
    p=os.path.join(dst,'index.html')
    s=io.open(p,encoding='utf-8').read()
    hook=("\nwindow.__t={getS:function(){return S},setS:function(v){S=v},save:save,"
      "ledger:ledger,settleInfo:settleInfo,rebuildAllocations:rebuildAllocations,getBackups:getBackups,"
      "enrollsOfStudent:enrollsOfStudent,gById:gById,stById:stById,thisMonth:thisMonth,ACT:ACT,"
      "render:render,ui:ui,r2:r2,applyTheme:applyTheme,refreshAll:refreshAll,migrate:migrate,"
      "absenceCharged:absenceCharged,getSessionById:getSessionById,attRec:attRec,syncCharge:syncCharge,"
      "realizeSession:realizeSession,sessionKey:sessionKey,daySessions:daySessions,missedSessions:missedSessions,"
      "stmtData:stmtData,policyOf:policyOf,closeModal:closeModal,openModal:openModal,rosterOf:rosterOf,"
      "today:today,ymd:ymd,parseDate:parseDate,monthDueAmount:monthDueAmount,extraSessionPrice:extraSessionPrice,"
      "sessionPriceOf:sessionPriceOf,ensureMonthly:ensureMonthly,enrollFor:enrollFor,priceForEnrollment:priceForEnrollment,"
      "charges:function(){return S.charges},payments:function(){return S.payments},"
      "toast:toast,confirmBox:confirmBox,groupDues:groupDues,defSettings:defSettings,colRows:colRows,splitDue:splitDue,monthReport:monthReport,addPayment:addPayment,payReminderState:payReminderState,effPayDay:effPayDay,startModeOf:startModeOf,payRemindOn:payRemindOn" + extra_hook + "};\n")
    i=s.rindex('})();')
    io.open(p,'w',encoding='utf-8').write(s[:i]+hook+s[i:])
    print('built', dst)
    return dst

if __name__=='__main__':
    build(sys.argv[1] if len(sys.argv)>1 else '/workspace/qa/site-test2')
