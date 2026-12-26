#!/usr/bin/env python3
"""بينسخ assets التطبيق ويحقن جسر وهمي (HessetiNative) عشان الواجهة تشتغل في Chrome.

النسخة دي للفحص البصري بس — نفس الـHTML اللي جوه الـAPK حرفيًا + سكربت الجسر.
"""
import io, os, shutil, sys

SRC = '/workspace/hesseti/app/assets'
DST = '/workspace/qa/site'

STUB = r"""
<script>
window.HESSETI_DEMO = (window.HESSETI_DEMO !== false);
window.HESSETI_TOURS = (window.HESSETI_TOURS === true);
(function () {
  var mem = {};
  window.__shareCalls = [];
  window.__printed = 0;
  window.HessetiNative = {
    license: function () {
      return JSON.stringify({active: true, lifetime: true, until: '', daysLeft: -1,
        reason: 'none', transfersLeft: 2, transfer: false});
    },
    deviceCodeJs: function () { return 'HS-7F2C-9A31'; },
    appVersion: function () { return window.HESSETI_VER || '1.3.45'; },
    storeGet: function (k) {
      if (k === 'hs.tours' && window.HESSETI_TOURS !== true) {
        return JSON.stringify({off: true, map: {}});
      }
      if (mem[k] === undefined) { try { var v = localStorage.getItem('hsstub:' + k); if (v !== null) mem[k] = v; } catch (e) {} }
      return mem[k] === undefined ? null : mem[k];
    },
    storeSet: function (k, v) { if (window.__FAIL_SAVE) return false; mem[k] = String(v); try { localStorage.setItem('hsstub:' + k, mem[k]); } catch (e) {} return true; },
    setTheme: function () {},
    notifState: function () { return JSON.stringify({allowed: true, channel: true}); },
    scheduleReminders: function () { return '0'; },
    testNotif: function () { return '1'; },
    requestNotif: function () {}, openNotifSettings: function () {},
    pinMake: function (p) { return 'p2$1$' + btoa(unescape(encodeURIComponent('s:' + p))) + '$' + btoa(unescape(encodeURIComponent('h:' + p))); },
    pinCheck: function (p, s) { try { var a = String(s).split('$'); return (a.length === 4 && a[0] === 'p2' && decodeURIComponent(escape(atob(a[3]))) === 'h:' + p) ? '1' : '0'; } catch (e) { return '0'; } },
    encryptText: function (t) { return 'HSA1:stub'; },
    decryptText: function () { return '{}'; },
    saveFile: function (name, text) {
      (window.__saved = window.__saved || []).push({name: name, text: String(text)});
    },
    saveFileEnc: function (name, text, pass) {
      (window.__savedEnc = window.__savedEnc || []).push({name: name, text: String(text), pass: pass});
    },
    copy: function () {},
    openUrl: function (u) { window.__lastUrl = u; },
    openApp: function () {},
    printPage: function () { window.__printed++; },
    shareDoc: function (html, name, kind) {
      window.__shareCalls.push({html: html, name: name, kind: kind});
    }
  };
})();
</script>
"""


def main():
    shutil.rmtree(DST, ignore_errors=True)
    shutil.copytree(SRC, DST)
    for name in ('index.html', 'activate.html'):
        p = os.path.join(DST, name)
        s = io.open(p, encoding='utf-8').read()
        i = s.index('</head>')
        s = s[:i] + STUB + s[i:]
        io.open(p, 'w', encoding='utf-8').write(s)
    print('stub site ready:', DST)


if __name__ == '__main__':
    main()
