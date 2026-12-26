#!/usr/bin/env python3
"""يبني fixture ثقيل وواقعي لحصّتي (بيانات سنين) — بنفس بذرة عشان يبقى ثابت."""
import json, random, hashlib, os, datetime as dt

random.seed(20261225)
TODAY = dt.date(2026, 12, 25)

def ymd(d): return d.isoformat()
def addm(d, n):
    m = d.month - 1 + n
    y = d.year + m // 12
    m = m % 12 + 1
    day = min(d.day, [31,29 if y%4==0 else 28,31,30,31,30,31,31,30,31,30,31][m-1])
    return dt.date(y, m, day)

NAMES_M = ['أحمد','محمد','مصطفى','عمر','خالد','يوسف','إبراهيم','محمود','علي','حسن','كريم','طارق','سيف','زياد','أنس','مروان','رامي','هشام','شريف','نبيل']
NAMES_F = ['سارة','مريم','هدى','نور','سلمى','ملك','جنى','رنا','دعاء','أمنية','فاطمة','ياسمين','لمياء','شروق','بسنت','حبيبة']
FAM = ['محمود','عبد الرحمن','السيد','حسنين','إبراهيم','علي','فهمي','سعد','منصور','الشريف','الجندي','عوض','سليمان','راشد','بدوي']

GROUPS = [
    ('فيزياء – تالتة ثانوي (أ)','month',600,'notice',12),
    ('فيزياء – تالتة ثانوي (ب)','month',600,'notice',12),
    ('كيمياء – تالتة ثانوي (أ)','month',550,'charged',0),
    ('كيمياء – تالتة ثانوي (ب)','month',550,'default',12),
    ('رياضيات – تانية إعدادي','month',450,'default',12),
    ('رياضيات – تالتة إعدادي','month',500,'notice',24),
    ('علوم – أولى إعدادي','month',400,'charged',0),
    ('لغة عربية – تانية ثانوي','session',50,'default',12),
    ('لغة إنجليزية – أولى ثانوي','session',60,'notice',12),
    ('مراجعة ليلة الامتحان','session',75,'charged',0),
]

def main():
    S = {
        'v':1,
        'license':{'deviceId':'QA-FIXTURE','activated':True,'code':'QA','activatedAt':ymd(TODAY-dt.timedelta(days=800)),'onboarded':True},
        'tour':{'done':True},
        'settings':{'teacher':'أ. أحمد عبد الرحمن','placeName':'سنتر النخبة','teacherPhone':'01000000000','teacherNote':'',
                    'absencePolicy':'notice','noticeHours':12,'alertAfter':3,'remindMin':15,'payRemind':True,
                    'payDay':5,'payRemindDays':3,'round5':False,'showLevel':True,'showBehavior':True,'theme':'light',
                    'pin':'','pinFails':0,'pinLockAt':0,'fieldHelp':False},
        'students':[], 'guardians':[], 'groups':[], 'group_schedule':[], 'enrollments':[],
        'sessions':[], 'attendance':[], 'charges':[], 'payments':[], 'payment_allocations':[],
        'expenses':[], 'refunds':[], 'counters':{'receipt':1000}, 'demo':False,
        'lastBackup':'', 'lastExportAt':'', 'exportSnooze':''
    }
    start_all = addm(TODAY, -18)

    # المجموعات + الجداول
    gs = []
    for i,(name,mode,price,pol,nh) in enumerate(GROUPS):
        gid = 'g%03d' % i
        g = {'id':gid,'active':True,'type':'group','name':name,'duration':90,
             'priceMode':mode,'price':price,'hourRate':0,'defaultMinutes':90,
             'policy':pol,'noticeHours':nh,'place':'home','placeNote':'','round5':False,
             'payDay':5,'payRemindDays':3}
        S['groups'].append(g)
        day = i % 6
        S['group_schedule'].append({'id':'sc%03d'%i,'groupId':gid,'day':day,'time':'%02d:00' % (16 + (i%4))})
        gs.append(g)

    # الطلاب
    n_students = 200
    for i in range(n_students):
        sid = 's%03d' % i
        sex = 'f' if i % 3 == 0 else 'm'
        nm = (random.choice(NAMES_F) if sex=='f' else random.choice(NAMES_M)) + ' ' + random.choice(FAM)
        st = {'id':sid,'name':nm,'active':True,'phone':'','notes':'','photo':'','sex':sex,
              'level':random.choice(['تالتة ثانوي','تانية ثانوي','أولى ثانوي','']),
              'behavior':random.choice(['ممتاز','جيد','',''])}
        if i % 5 == 0:   # ٢٠٪ عليهم صور
            st['photo'] = 'data:image/png;base64,' + ('iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAAJUlEQVR42u3NMQEAAAgDoJnc6BpjDyQgd2Xm' + 'A'*400)
        S['students'].append(st)
        S['guardians'].append({'id':'gd%03d'%i,'studentId':sid,'name':'ولي أمر '+nm.split()[0],'phone':'010%08d'%(10000000+i)})

    # التسجيل + الحصص + الحضور
    for i,st in enumerate(S['students']):
        g = gs[i % len(gs)]
        st_start = addm(start_all, random.randint(0,6))
        if st_start > TODAY: st_start = addm(TODAY,-1)
        S['enrollments'].append({'id':'e%03d'%i,'studentId':st['id'],'groupId':g['id'],'startDate':ymd(st_start),'active':True})

    by_group = {}
    for e in S['enrollments']:
        by_group.setdefault(e['groupId'], []).append(e)

    sess_n = 0
    for g in gs:
        sch = [x for x in S['group_schedule'] if x['groupId']==g['id']][0]
        d = start_all
        while d <= TODAY:
            # نروح لأقرب يوم في الجدول
            while d.weekday() != sch['day']:
                d += dt.timedelta(days=1)
                if d > TODAY: break
            if d > TODAY: break
            if random.random() > 0.04:      # 4% أجازات
                sid = 'x%05d' % sess_n; sess_n += 1
                cancelled = random.random() < 0.03
                S['sessions'].append({'id':sid,'groupId':g['id'],'date':ymd(d),'time':sch['time'],
                                      'duration':90,'minutes':0,'status':'cancelled' if cancelled else 'held'})
                if not cancelled:
                    for e in by_group.get(g['id'], []):
                        if e['startDate'] > ymd(d): continue
                        r = random.random()
                        if r < 0.02: continue                     # مش متسجل
                        status = 'p' if r < 0.88 else ('a' if r < 0.98 else 'x')
                        rec = {'id':'a%06d'%len(S['attendance']),'sessionId':sid,'studentId':e['studentId'],
                               'status':status,'notice':False,'noticeAt':''}
                        if status=='a' and g['policy']=='notice' and random.random()<0.4:
                            rec['notice']=True
                            rec['nver']='147'
                            rec['noticeAt']=ymd(d)+' %02d:%02d' % (random.randint(6,23), random.choice([0,15,30,45]))
                            rec['nchg']= 1 if random.random()<0.5 else 0
                        S['attendance'].append(rec)
            d += dt.timedelta(days=7)

    # الاستحقاقات (شهري: لكل شهر من التسجيل؛ بالحصة: لكل حصة حضر/اتحسب)
    sess_by_id = {s['id']: s for s in S['sessions']}
    att_by = {}
    for a in S['attendance']:
        att_by.setdefault(a['studentId'], []).append(a)

    def charged(g, rec):
        if rec['status']=='x': return False
        if g['policy']=='charged': return True
        if g['policy']=='free': return False
        if not rec.get('notice'): return True
        if not rec.get('nver'): return False
        if rec.get('nchg') is not None: return bool(int(rec['nchg']))
        return False

    for e in S['enrollments']:
        g = [x for x in gs if x['id']==e['groupId']][0]
        st = e['studentId']
        if g['priceMode']=='month':
            d = dt.date.fromisoformat(e['startDate'])
            while d <= TODAY:
                m = '%04d-%02d' % (d.year, d.month)
                S['charges'].append({'id':'c_m_%s_%s'%(st,m),'studentId':st,'groupId':g['id'],'month':m,
                                     'date':ymd(dt.date(d.year,d.month,1)),'amount':g['price'],'type':'month','unit':g['price']})
                d = addm(d,1)
        else:
            for a in att_by.get(st, []):
                se = sess_by_id.get(a['sessionId'])
                if not se or se['groupId']!=g['id'] or se['status']=='cancelled': continue
                if a['status']=='p' or charged(g,a):
                    S['charges'].append({'id':'c_s_%s_%s'%(st,se['id']),'studentId':st,'groupId':g['id'],
                                         'month':se['date'][:7],'date':se['date'],'amount':g['price'],'type':'session','unit':g['price']})

    # الدفعات (أغلب الطلاب دفعوا، بعضهم ناقص، قليل منهم متأخر)
    for i,e in enumerate(S['enrollments']):
        st = e['studentId']
        ch = [c for c in S['charges'] if c['studentId']==st]
        if not ch: continue
        total = sum(c['amount'] for c in ch)
        r = random.random()
        if r < 0.70: pay = total
        elif r < 0.90: pay = round(total*random.uniform(0.4,0.9), 2)
        else: pay = 0
        if pay <= 0: continue
        months = sorted(set(c['month'] for c in ch))
        per = round(pay/max(1,len(months)), 2)
        acc = 0
        for m in months:
            if acc >= pay: break
            amt = min(per, round(pay-acc,2))
            if amt <= 0: break
            S['payments'].append({'id':'p%05d'%len(S['payments']),'studentId':st,'date':m+'-05',
                                  'amount':amt,'method':random.choice(['cash','wallet','insta']),
                                  'note':'','receipt':S['counters']['receipt'],'kind':'full'})
            S['counters']['receipt'] += 1
            acc = round(acc+amt,2)

    # مصروفات
    for i in range(120):
        d = TODAY - dt.timedelta(days=random.randint(0,540))
        S['expenses'].append({'id':'e%04d'%i,'date':ymd(d),'amount':random.choice([50,75,100,150,200,300]),
                              'cat':random.choice(['rent','print','net','other']),'note':''})
    # مرتجعات
    for i in range(6):
        p = random.choice(S['payments'])
        S['refunds'].append({'id':'rf%03d'%i,'studentId':p['studentId'],'date':p['date'],'month':p['date'][:7],
                             'amount':min(p['amount'],100),'of':p['id'],'note':'مرتجع'})
    S['lastBackup'] = ymd(TODAY)
    S['lastExportAt'] = ymd(TODAY - dt.timedelta(days=3))

    os.makedirs('/workspace/qa/fixtures', exist_ok=True)
    path = '/workspace/qa/fixtures/heavy-v1.json'
    txt = json.dumps(S, ensure_ascii=False, separators=(',',':'))
    open(path,'w',encoding='utf-8').write(txt)
    h = hashlib.sha256(txt.encode('utf-8')).hexdigest()
    print('students',len(S['students']),'groups',len(S['groups']),'sessions',len(S['sessions']),
          'attendance',len(S['attendance']),'charges',len(S['charges']),'payments',len(S['payments']))
    print('bytes',len(txt.encode('utf-8')),'sha256',h)

if __name__=='__main__':
    main()
