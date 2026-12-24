package com.hesseti.keygen;

import android.app.Activity;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.Intent;
import android.os.Bundle;
import android.view.View;
import android.webkit.JavascriptInterface;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import com.hesseti.lic.Codec;
import com.hesseti.lic.License;

import org.json.JSONObject;

import java.security.SecureRandom;

public class MainActivity extends Activity {

    private WebView web;
    private final SecureRandom rnd = new SecureRandom();

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        web = new WebView(this);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setSupportZoom(false);
        s.setBuiltInZoomControls(false);
        s.setTextZoom(100);
        web.setBackgroundColor(0xFFF5F1E9);
        web.setOverScrollMode(View.OVER_SCROLL_NEVER);
        web.addJavascriptInterface(new Api(), "HessetiKeygen");
        web.setWebViewClient(new WebViewClient());
        setContentView(web);
        web.loadUrl("file:///android_asset/keygen.html");
    }

    @Override
    public void onBackPressed() {
        if (web != null && web.canGoBack()) web.goBack();
        else super.onBackPressed();
    }

    private class Api {

        /** @return JSON: {ok, code, until, lifetime, error} */
        @JavascriptInterface
        public String generate(String deviceCode, int days) {
            JSONObject o = new JSONObject();
            try {
                String norm = Codec.normalize(deviceCode);
                if (Codec.decode(norm, 5) == null) {
                    o.put("ok", false);
                    o.put("error", "device");
                    return o.toString();
                }
                if (days <= 0 || days > 365) {
                    o.put("ok", false);
                    o.put("error", "days");
                    return o.toString();
                }
                long now = System.currentTimeMillis();
                String code = License.issue(norm, days, now, rnd);
                License.Result check = License.verify(code, norm, now, 0);
                o.put("ok", check.ok);
                o.put("code", code);
                o.put("lifetime", false);
                o.put("until", iso(check.expiryDay));
                o.put("days", check.expiryDay - License.localDay(now));
                if (!check.ok) o.put("error", check.reason);
                return o.toString();
            } catch (Exception e) {
                try {
                    o.put("ok", false);
                    o.put("error", "format");
                } catch (Exception ignored) {
                }
                return o.toString();
            }
        }

        @JavascriptInterface
        public void copy(final String text) {
            runOnUiThread(new Runnable() {
                public void run() {
                    try {
                        ClipboardManager cm = (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
                        cm.setPrimaryClip(ClipData.newPlainText("hesseti-code", text));
                    } catch (Exception e) {
                    }
                }
            });
        }

        @JavascriptInterface
        public void share(final String text) {
            runOnUiThread(new Runnable() {
                public void run() {
                    try {
                        Intent i = new Intent(Intent.ACTION_SEND);
                        i.setType("text/plain");
                        i.putExtra(Intent.EXTRA_TEXT, text);
                        startActivity(Intent.createChooser(i, "ابعت الكود"));
                    } catch (Exception e) {
                    }
                }
            });
        }
    }

    static String iso(long day) {
        int[] ymd = License.civilFromDays(day);
        return ymd[0] + "-" + (ymd[1] < 10 ? "0" : "") + ymd[1] + "-" + (ymd[2] < 10 ? "0" : "") + ymd[2];
    }
}
