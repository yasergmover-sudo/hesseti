#!/usr/bin/env python3
"""سائق Chrome بسيط فوق CDP — بدون puppeteer.

الاستخدام: من سكربت تاني
    import cdp
    b = cdp.Browser()
    b.viewport(360, 740, 2)
    b.go('file:///workspace/qa/site/index.html')
    b.shot('/downloads/x.png')
    b.close()
"""
import json, os, subprocess, time, urllib.request, base64, shutil
from websocket import create_connection

CHROME = '/opt/google/chrome/chrome'
PROFILE = '/tmp/chrome-qa-profile'
PORT = 9333


class Browser:
    def __init__(self, port=PORT, profile=PROFILE):
        self.port = port
        self.profile = profile
        shutil.rmtree(profile, ignore_errors=True)
        os.makedirs(profile, exist_ok=True)
        self.proc = subprocess.Popen([
            CHROME, '--headless=new', '--no-sandbox', '--disable-gpu',
            '--disable-dev-shm-usage', '--hide-scrollbars', '--mute-audio',
            '--force-device-scale-factor=1',
            '--remote-debugging-port=%d' % port,
            '--user-data-dir=%s' % profile,
            'about:blank',
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.ws = None
        self._id = 0
        for _ in range(80):
            try:
                data = json.load(urllib.request.urlopen('http://127.0.0.1:%d/json/list' % port, timeout=1))
                tabs = [t for t in data if t.get('type') == 'page']
                if tabs:
                    self.ws = create_connection(tabs[0]['webSocketDebuggerUrl'], timeout=180)
                    break
            except Exception:
                pass
            time.sleep(0.25)
        if not self.ws:
            raise RuntimeError('chrome did not start')
        self.send('Page.enable')
        self.send('Runtime.enable')
        self.send('Emulation.setEmulatedMedia', {'features': [
            {'name': 'prefers-color-scheme', 'value': 'light'}]})

    def send(self, method, params=None):
        self._id += 1
        mid = self._id
        self.ws.send(json.dumps({'id': mid, 'method': method, 'params': params or {}}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get('id') == mid:
                if 'error' in msg:
                    raise RuntimeError('%s: %s' % (method, msg['error']))
                return msg.get('result', {})

    def viewport(self, w, h, dsf=2, mobile=True):
        self.send('Emulation.setDeviceMetricsOverride', {
            'width': w, 'height': h, 'deviceScaleFactor': dsf, 'mobile': mobile})

    def dark(self, on=True):
        self.send('Emulation.setEmulatedMedia', {'features': [
            {'name': 'prefers-color-scheme', 'value': 'dark' if on else 'light'}]})

    def preload(self, js):
        self.send('Page.addScriptToEvaluateOnNewDocument', {'source': js})

    def go(self, url, wait=1.2):
        self.send('Page.navigate', {'url': url})
        time.sleep(wait)

    def ev(self, expr):
        r = self.send('Runtime.evaluate', {
            'expression': expr, 'returnByValue': True, 'awaitPromise': True})
        if 'exceptionDetails' in r:
            return {'__error': str(r['exceptionDetails'].get('text'))}
        return r.get('result', {}).get('value')

    def shot(self, path, full=False):
        params = {'format': 'png'}
        if full:
            m = self.send('Page.getLayoutMetrics')
            css = m.get('cssContentSize') or m.get('contentSize')
            params['captureBeyondViewport'] = True
            params['clip'] = {'x': 0, 'y': 0, 'width': css['width'],
                              'height': css['height'], 'scale': 1}
        r = self.send('Page.captureScreenshot', params)
        os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
        with open(path, 'wb') as f:
            f.write(base64.b64decode(r['data']))
        return path

    def click(self, selector):
        js = """(function(){var e=document.querySelector(%s);if(!e)return 'missing';
        e.scrollIntoView({block:'center'});e.click();return 'ok'})()""" % json.dumps(selector)
        return self.ev(js)

    def click_text(self, text, tag='*'):
        js = """(function(){var t=%s;var els=document.querySelectorAll(%s);
        for(var i=0;i<els.length;i++){var e=els[i];
          if(e.children.length===0&&(e.textContent||'').trim().indexOf(t)>=0){
            e.scrollIntoView({block:'center'});e.click();return 'ok:'+e.tagName}}
        return 'missing'})()""" % (json.dumps(text), json.dumps(tag))
        return self.ev(js)

    def close(self):
        try:
            self.ws.close()
        except Exception:
            pass
        try:
            self.proc.terminate()
            self.proc.wait(timeout=5)
        except Exception:
            pass
