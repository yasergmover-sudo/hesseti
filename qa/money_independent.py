#!/usr/bin/env python3
"""إعادة حساب مستقلة لأرقام الفلوس من بيانات الفيكستشر الخام — من غير أي دالة من التطبيق.

نفس المواصفات اللي التطبيق بيعملها (FIFO، تناسب الشهر، سياسة الغياب، التسوية، الكشف)
بس مكتوبة هنا من الأول في بايثون، وبعدين بتتقارن بأرقام التطبيق اللي طلعت من appdump.py.
"""
import json, math, datetime, sys

def r2(n):
    try: n = float(n) or 0.0
    except Exception: n = 0.0
    return math.floor(n * 100 + 0.5) / 100.0      # نفس Math.round(x*100)/100

def ssum(arr, k=None):
    t = 0.0
    for x in arr:
        t += float(x.get(k, 0) or 0) if k else float(x or 0)
    return r2(t)

def jsday(d):
    return (d.weekday() + 1) % 7      # JS: 0=Sunday

def pd(s):
    return datetime.date(int(s[0:4]), int(s[5:7]), int(s[8:10]))

def month_days(y, m):
    return (datetime.date(y + (m // 12), (m % 12) + 1, 1) - datetime.timedelta(days=1)).day


class Book:
    def __init__(self, D, today):
        self.D = D
        self.today = today
        self.st = {s['id']: s for s in D['students']}
        self.gr = {g['id']: g for g in D['groups']}
        self.se = {s['id']: s for s in D['sessions']}
        self.sched = {}
        for x in D['group_schedule']:
            self.sched.setdefault(x['groupId'], []).append(x)
        self.att_by_st = {}
        for a in D['attendance']:
            self.att_by_st.setdefault(a['studentId'], []).append(a)
        self.ch_by_st = {}
        for c in D['charges']:
            self.ch_by_st.setdefault(c['studentId'], []).append(c)
        self.py_by_st = {}
        for p in D['payments']:
            self.py_by_st.setdefault(p['studentId'], []).append(p)
        self.rf_by_st = {}
        for x in D.get('refunds', []):
            self.rf_by_st.setdefault(x['studentId'], []).append(x)
        self.alloc = {}      # chargeId -> amount
        self._allocate()

    # ---------- توزيع الدفعات FIFO ----------
    def _allocate(self):
        alloc = {}
        for sid, st in self.st.items():
            chs = sorted(self.ch_by_st.get(sid, []), key=lambda c: (str(c['date']), str(c['id'])))
            pays = sorted(self.py_by_st.get(sid, []), key=lambda p: (str(p['date']), float(p.get('receipt') or 0)))
            back = ssum(self.rf_by_st.get(sid, []), 'amount')
            net = {}
            for p in reversed(pays):
                amt = float(p.get('amount') or 0)
                cut = min(back, amt)
                net[p['id']] = r2(amt - cut)
                back = r2(back - cut)
            rem = {c['id']: float(c['amount']) for c in chs}
            idx = 0
            for p in pays:
                avail = net[p['id']]
                while avail > 0.001 and idx < len(chs):
                    c = chs[idx]
                    need = rem[c['id']]
                    if need <= 0.001:
                        idx += 1
                        continue
                    take = r2(min(avail, need))
                    alloc[c['id']] = r2(alloc.get(c['id'], 0) + take)
                    rem[c['id']] = r2(need - take)
                    avail = r2(avail - take)
                    if rem[c['id']] <= 0.001:
                        idx += 1
        self.alloc = alloc
        self.rem = {}
        for sid, chs in self.ch_by_st.items():
            for c in chs:
                self.rem[c['id']] = max(0.0, r2(float(c['amount']) - self.alloc.get(c['id'], 0)))

    def paid_for_charge(self, cid):
        return r2(self.alloc.get(cid, 0))

    # ---------- المستحق ----------
    def ledger(self, sid):
        chs = sorted(self.ch_by_st.get(sid, []), key=lambda c: (str(c['date']), str(c['id'])))
        paid_total = r2(ssum(self.py_by_st.get(sid, []), 'amount') - ssum(self.rf_by_st.get(sid, []), 'amount'))
        total = ssum(chs, 'amount')
        return {'total': total, 'paid': paid_total,
                'due': max(0.0, r2(total - paid_total)),
                'credit': max(0.0, r2(paid_total - total)),
                'rows': [[c['id'], float(c['amount']), self.paid_for_charge(c['id']), self.rem[c['id']]] for c in chs]}

    # ---------- مساعدات ----------
    def policy_of(self, g):
        p = g.get('policy') if (g and g.get('policy') not in (None, '', 'default')) else self.D['settings'].get('absencePolicy')
        h = (g.get('noticeHours') if (g and g.get('policy') == 'notice' and g.get('noticeHours') is not None)
             else self.D['settings'].get('noticeHours'))
        return {'p': p, 'h': float(h or 0)}

    def notice_ts(self, rec):
        s = str(rec.get('noticeAt') or '').strip()
        if len(s) < 16: return None
        try:
            d = datetime.datetime(int(s[0:4]), int(s[5:7]), int(s[8:10]), int(s[11:13]), int(s[14:16]))
        except Exception:
            return None
        return d.timestamp() * 1000.0

    def ts_of(self, date, time):
        try:
            d = pd(str(date))
        except Exception:
            return None
        a = str(time or '00:00').split(':')
        h = int(a[0]) if a and a[0].lstrip('-').isdigit() else 0
        m = int(a[1]) if len(a) > 1 and a[1].isdigit() else 0
        if not (0 <= h < 24): h = 0
        if not (0 <= m < 60): m = 0
        dt = datetime.datetime(d.year, d.month, d.day, h, m)
        return dt.timestamp() * 1000.0

    def notice_late(self, g, rec):
        po = self.policy_of(g)
        nm = self.notice_ts(rec)
        if nm is None: return True
        se = self.se.get(rec.get('sessionId'))
        if not se: return True
        stt = self.ts_of(se.get('date'), se.get('time'))
        if stt is None: return True
        return (stt - nm) < po['h'] * 3600000.0

    def absence_charged(self, g, rec):
        if rec and rec.get('status') == 'x': return False
        po = self.policy_of(g)
        if po['p'] == 'charged': return True
        if po['p'] == 'free': return False
        if not (rec and rec.get('notice')): return True
        if not rec.get('nver'): return False
        nchg = rec.get('nchg')
        if nchg is not None and nchg != '':
            return bool(float(nchg))
        return self.notice_late(g, rec)

    def month_sched_count(self, gid, m):
        sc = self.sched.get(gid, [])
        if not sc: return 0
        a = str(m).split('-')
        try:
            y, mo = int(a[0]), int(a[1])
        except Exception:
            return 0
        if not y or not mo: return 0
        n = 0
        for d in range(1, month_days(y, mo) + 1):
            wd = jsday(datetime.date(y, mo, d))
            for x in sc:
                if int(x['day']) == wd: n += 1
        return n

    def classes_from(self, g, m, frm):
        if not g: return 0
        a = str(m).split('-')
        try:
            y, mo = int(a[0]), int(a[1])
        except Exception:
            return 0
        sc = self.sched.get(g['id'], [])
        if not sc: return 0
        n = 0
        for d in range(1, month_days(y, mo) + 1):
            dt = '%s-%02d' % (m, d)
            if dt < frm: continue
            wd = jsday(datetime.date(y, mo, d))
            for x in sc:
                if int(x['day']) == wd: n += 1
        return n

    def price_for_enrollment(self, en, g):
        if en and float(en.get('customPrice') or 0) > 0: return float(en['customPrice'])
        return float((g or {}).get('price') or 0)

    def enroll_for(self, sid, gid):
        for e in self.D['enrollments']:
            if e['studentId'] == sid and e['groupId'] == gid and self.en_alive(e):
                return e
        return None

    def en_alive(self, e):
        if not e or e.get('active') is False: return False
        if e.get('endDate') and str(e['endDate'])[:10] <= self.today: return False
        return True

    def calc_ind(self, rate, mins, r5):
        v = (float(mins or 0) / 60.0) * float(rate or 0)
        if r5: v = math.floor(v / 5.0 + 0.5) * 5
        return r2(v)

    def month_due_amount(self, en, g, month):
        full = self.price_for_enrollment(en, g)
        if not g or g.get('type') == 'individual' or g.get('priceMode') != 'month': return r2(full)
        first = month + '-01'
        start = str((en or {}).get('startDate') or first)[:10]
        if not start or start <= first: return r2(full)
        sched = self.month_sched_count(g['id'], month)
        if sched < 1: return r2(full)
        left = self.classes_from(g, month, start)
        if left < 1: return 0.0
        v = full * min(1.0, left / sched)
        if g.get('round5'): v = math.floor(v / 5.0 + 0.5) * 5
        return r2(v)

    def extra_session_price(self, g, s, en):
        if not g: return 0.0
        hr = float(g.get('hourRate') or 0)
        if hr > 0:
            return r2(self.calc_ind(hr, float(s.get('minutes') or g.get('defaultMinutes') or s.get('duration') or 60), bool(g.get('round5'))))
        monthly = self.price_for_enrollment(en, g)
        if not (monthly > 0): return 0.0
        n = self.month_sched_count(g['id'], str(s.get('date') or '')[:7])
        if n < 1: return 0.0
        return r2(math.floor((monthly / n) + 0.5))

    def session_price_of(self, g, m, en):
        if not g: return 0.0
        hr = float(g.get('hourRate') or 0)
        if hr > 0:
            return r2(self.calc_ind(hr, float(g.get('defaultMinutes') or g.get('duration') or 60), bool(g.get('round5'))))
        if g.get('type') != 'individual' and g.get('priceMode') == 'session':
            return r2(self.price_for_enrollment(en, g))
        monthly = self.price_for_enrollment(en, g)
        if not (monthly > 0): return 0.0
        n = self.month_sched_count(g['id'], m)
        if n < 1: return 0.0
        return r2(math.floor((monthly / n) + 0.5))

    def counted_classes(self, sid, gid, m):
        g = self.gr.get(gid)
        n = 0
        if not g: return 0
        for a in self.att_by_st.get(sid, []):
            se = self.se.get(a.get('sessionId'))
            if not se or se.get('groupId') != gid or se.get('status') == 'cancelled': continue
            if str(se.get('date') or '')[:7] != m: continue
            if a['status'] == 'p': n += 1; continue
            if a['status'] == 'a' and self.absence_charged(g, a): n += 1
        return n

    # ---------- التسوية ----------
    def settle_info(self, sid, gid, m, with_credit=False):
        g = self.gr.get(gid); en = self.enroll_for(sid, gid)
        price = self.session_price_of(g, m, en)
        att = self.counted_classes(sid, gid, m)
        paid = 0.0
        for c in self.ch_by_st.get(sid, []):
            if c.get('groupId') != gid or str(c.get('month')) != m: continue
            paid = r2(paid + self.paid_for_charge(c['id']))
        if with_credit:
            paid = r2(paid + self.student_credit(sid))
        if g and g.get('type') != 'individual' and g.get('priceMode') == 'month':
            sched = self.month_sched_count(gid, m)
            full = self.price_for_enrollment(en, g)
            if sched > 0:
                attS = 0; extra_val = 0.0
                for a in self.att_by_st.get(sid, []):
                    se = self.se.get(a.get('sessionId'))
                    if not se or se.get('groupId') != gid or se.get('status') == 'cancelled': continue
                    if str(se.get('date') or '')[:7] != m: continue
                    if not (a['status'] == 'p' or (a['status'] == 'a' and self.absence_charged(g, a))): continue
                    if not se.get('extra'):
                        attS += 1; continue
                    cid = 'c_' + se['id'] + '_' + sid
                    ch = next((c for c in self.ch_by_st.get(sid, []) if c['id'] == cid), None)
                    extra_val = r2(extra_val + (float(ch['amount']) if ch else self.extra_session_price(g, se, en)))
                sched_val = full * min(1.0, attS / sched)
                if g.get('round5') and attS < sched:
                    sched_val = min(full, math.floor(sched_val / 5.0 + 0.5) * 5)
                value = r2(sched_val + extra_val)
                price = r2(full / sched)
            else:
                value = r2(full)
        else:
            value = r2(att * price)
        diff = r2(paid - value)
        return {'m': m, 'price': price, 'att': att, 'paid': r2(paid), 'value': value,
                'refund': diff if diff > 0 else 0.0, 'owes': r2(-diff) if diff < 0 else 0.0}

    def student_credit(self, sid):
        paid = r2(ssum(self.py_by_st.get(sid, []), 'amount') - ssum(self.rf_by_st.get(sid, []), 'amount'))
        alloc = 0.0
        for c in self.ch_by_st.get(sid, []):
            alloc += self.alloc.get(c['id'], 0)
        c = r2(paid - r2(alloc))
        return c if c > 0.001 else 0.0

    # ---------- كشف الحساب ----------
    def stmt_data(self, sid, frm, to):
        open_bal = 0.0; lines = []; buckets = set()
        for c in self.ch_by_st.get(sid, []):
            d = str(c['date'])
            if d < frm: open_bal += float(c['amount'])
            elif d <= to and c.get('kind') != 'session': lines.append({'d': d, 'sg': 1, 'amt': float(c['amount']), 'rf': 0})
        for p in self.py_by_st.get(sid, []):
            d = str(p['date'])
            if d < frm: open_bal -= float(p['amount'])
            elif d <= to: lines.append({'d': d, 'sg': -1, 'amt': float(p['amount']), 'rf': 0})
        for x in self.rf_by_st.get(sid, []):
            d = str(x['date'])
            if d < frm: open_bal += float(x['amount'])
            elif d <= to: lines.append({'d': d, 'sg': 1, 'amt': float(x['amount']), 'rf': 1})
        for a in self.att_by_st.get(sid, []):
            se = self.se.get(a.get('sessionId'))
            if not se or se.get('status') == 'cancelled': continue
            d = str(se.get('date'))
            if d < frm or d > to: continue
            g = self.gr.get(se.get('groupId'))
            cid = 'c_' + se['id'] + '_' + sid
            ch = next((c for c in self.ch_by_st.get(sid, []) if c['id'] == cid), None)
            isM = bool(g) and g.get('priceMode') == 'month' and g.get('type') != 'individual'
            if isM and not se.get('extra') and a['status'] == 'p':
                buckets.add((g['id'], d[:7]))     # بيتجمع في سطر واحد بصفر لكل مجموعة/شهر
                continue
            lines.append({'d': d, 'sg': 1, 'amt': float(ch['amount']) if ch else 0.0, 'rf': 0})
        for _bk in buckets:
            lines.append({'d': '0000-00-00', 'sg': 1, 'amt': 0.0, 'rf': 0})
        lines.sort(key=lambda l: l['d'])
        bal = r2(open_bal)
        for l in lines:
            bal = r2(bal + l['sg'] * l['amt'])
        charges = ssum([l['amt'] for l in lines if l['sg'] > 0 and not l['rf']])
        payments = r2(ssum([l['amt'] for l in lines if l['sg'] < 0]) - ssum([l['amt'] for l in lines if l['rf']]))
        return {'open': r2(open_bal), 'close': bal, 'charges': charges, 'payments': payments, 'nlines': len(lines)}


def compute(D, today):
    b = Book(D, today)
    out = {'students': {}, 'settle': {}, 'stmt': {}, 'totals': {}}
    for s in D['students']:
        L = b.ledger(s['id'])
        out['students'][s['id']] = L
        out['stmt'][s['id']] = b.stmt_data(s['id'], '0000-00-00', '9999-99-99')
    combos = set()
    for c in D['charges']:
        combos.add((c['studentId'], c.get('groupId'), str(c.get('month'))))
    for a in D['attendance']:
        se = b.se.get(a.get('sessionId'))
        if se: combos.add((a['studentId'], se.get('groupId'), str(se.get('date'))[:7]))
    for (sid, gid, m) in sorted(combos, key=lambda t: (t[0], str(t[1]), t[2])):
        r = b.settle_info(sid, gid, m, False)
        out['settle']['%s|%s|%s' % (sid, gid, m)] = {k: r[k] for k in ('price', 'att', 'paid', 'value', 'refund', 'owes')}
    out['totals'] = {'paymentsSum': ssum(D['payments'], 'amount'), 'refundsSum': ssum(D.get('refunds', []), 'amount'),
                     'chargesSum': ssum(D['charges'], 'amount'), 'students': len(D['students'])}
    return out


def main():
    fx = sys.argv[1] if len(sys.argv) > 1 else '/workspace/qa/money_app_state.json'
    D = json.load(open(fx, encoding='utf-8'))
    app = json.load(open('/workspace/qa/money_app.json', encoding='utf-8'))
    today = app.get('today') or '2026-12-25'
    mine = compute(D, today)

    bad = []

    def cmp(path, a, b, tol=0.001):
        try:
            a = float(a); b = float(b)
        except Exception:
            if a != b: bad.append((path, a, b))
            return
        if abs(a - b) > tol: bad.append((path, a, b))

    n_due = n_students = 0
    for sid, L in mine['students'].items():
        A = app['students'].get(sid)
        if not A: bad.append(('missing-student', sid, '')); continue
        n_students += 1
        for k in ('due', 'credit', 'total', 'paid'):
            cmp('due:%s:%s' % (sid, k), L[k], A[k])
        n_due += 1
        if len(L['rows']) != len(A['rows']):
            bad.append(('rows-len', sid, (len(L['rows']), len(A['rows']))))
        else:
            for r1, r2_ in zip(L['rows'], A['rows']):
                if r1[0] != r2_[0]: bad.append(('row-id', sid, (r1[0], r2_[0]))); continue
                cmp('row:%s:%s:amt' % (sid, r1[0]), r1[1], r2_[1])
                cmp('row:%s:%s:paid' % (sid, r1[0]), r1[2], r2_[2])
                cmp('row:%s:%s:rem' % (sid, r1[0]), r1[3], r2_[3])

    n_settle = 0
    for k, R in mine['settle'].items():
        A = app['settle'].get(k)
        if not A: bad.append(('missing-settle', k, '')); continue
        n_settle += 1
        for f in ('price', 'att', 'paid', 'value', 'refund', 'owes'):
            cmp('settle:%s:%s' % (k, f), R[f], A[f])

    n_stmt = 0
    for sid, R in mine['stmt'].items():
        A = app['stmt'].get(sid)
        if not A: bad.append(('missing-stmt', sid, '')); continue
        n_stmt += 1
        for f in ('open', 'close', 'charges', 'payments', 'nlines'):
            cmp('stmt:%s:%s' % (sid, f), R[f], A[f])

    for k in ('paymentsSum', 'refundsSum', 'chargesSum', 'students'):
        cmp('totals:' + k, mine['totals'][k], app['totals'][k])

    # المجموع الكلي للمدفوعات في التطبيق لازم يساوي مجموع الخام
    cmp('app-payments-vs-raw', app['totals']['paymentsSum'], mine['totals']['paymentsSum'])
    # ثابت: مجموع المستحق - الرصيد المقدم لكل الطلبة = إجمالي الاستحقاقات - المدفوع
    tot_due = r2(sum(v['due'] for v in mine['students'].values()))
    tot_cred = r2(sum(v['credit'] for v in mine['students'].values()))
    net = r2(mine['totals']['chargesSum'] - mine['totals']['paymentsSum'] + mine['totals']['refundsSum'])
    invariant = abs(r2(tot_due - tot_cred) - net) < 0.011

    print(json.dumps({'students_compared': n_students, 'settle_compared': n_settle, 'stmt_compared': n_stmt,
                      'mismatches': len(bad), 'sample': bad[:12],
                      'totals': {'due': tot_due, 'credit': tot_cred, 'charges': mine['totals']['chargesSum'],
                                 'payments': mine['totals']['paymentsSum'], 'refunds': mine['totals']['refundsSum'],
                                 'net_expected': net},
                      'invariant_ok': invariant, 'today': today}, ensure_ascii=False, indent=1))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
