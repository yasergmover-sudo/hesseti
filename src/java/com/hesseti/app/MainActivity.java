package com.hesseti.app;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.Insets;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowInsets;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;

import org.json.JSONObject;

public class MainActivity extends Activity {

    private static final int FLAG_LAYOUT_STABLE = 0x00000100;
    private static final int FLAG_LIGHT_STATUS = 0x00002000;
    private static final int FLAG_LIGHT_NAV = 0x00000010;
    private static final String BG_LIGHT = "#F5F2EB";
    private static final String BG_DARK = "#100F0D";
    private static final String BAR_TEAL = "#0B6356";

    private FrameLayout root;
    private boolean dark = false;
    private WebView web;
    private Store store;
    private Bridge bridge;
    private String page = "";
    private ValueCallback<Uri[]> fileCallback;
    private static final int REQ_FILE = 41;
    private static final int REQ_SAVE = 42;
    private String pendingSave;

    void createDocument(String name, String body) {
        try {
            pendingSave = body;
            Intent i = new Intent(Intent.ACTION_CREATE_DOCUMENT);
            i.addCategory(Intent.CATEGORY_OPENABLE);
            i.setType("application/json");
            i.putExtra(Intent.EXTRA_TITLE, name);
            startActivityForResult(i, REQ_SAVE);
        } catch (Exception e) {
            pendingSave = null;
            android.widget.Toast.makeText(this, "مش عارف أحفظ الملف", android.widget.Toast.LENGTH_SHORT).show();
        }
    }

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);

        store = Store.of(this);
        bridge = new Bridge(this, store);
        Notif.ensureChannel(this);
        Reminders.rescheduleAll(this);

        web = new WebView(this);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(true);
        s.setAllowContentAccess(false);
        s.setSupportZoom(false);
        // 1.3.37: بنحترم حجم خط الموبايل لحد 150% — أكبر من كده بيخرج عن الكروت على
        // الشاشات الضيقة (540×1200 / API 26 كان بيقطع الصفوف والأفاتار)
        try {
            float fs = getResources().getConfiguration().fontScale;
            int pct = Math.round(fs * 100f);
            if (pct < 85) pct = 85;
            if (pct > 150) pct = 150;
            s.setTextZoom(pct);
        } catch (Exception ignored) {
        }
        s.setBuiltInZoomControls(false);
        s.setDisplayZoomControls(false);
        s.setCacheMode(WebSettings.LOAD_NO_CACHE);
        // الحماية: الصفحة المحلية ملهاش وصول لأي أصل تاني، ومفيش نوافذ أو بيانات فورم
        s.setAllowFileAccessFromFileURLs(false);
        s.setAllowUniversalAccessFromFileURLs(false);
        s.setJavaScriptCanOpenWindowsAutomatically(false);
        s.setSaveFormData(false);
        s.setGeolocationEnabled(false);
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        web.setBackgroundColor(Color.parseColor(BG_LIGHT));
        web.setOverScrollMode(View.OVER_SCROLL_NEVER);
        web.addJavascriptInterface(bridge, "HessetiNative");
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView v, String url) {
                if (url == null || url.startsWith("file://")) return false;
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url)));
                } catch (Exception e) {
                }
                return true;
            }
        });

        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> cb, FileChooserParams params) {
                fileCallback = cb;
                boolean image = false;
                String[] accept = params == null ? null : params.getAcceptTypes();
                if (accept != null) {
                    for (int i = 0; i < accept.length; i++) {
                        if (accept[i] != null && accept[i].contains("image")) image = true;
                    }
                }
                Intent i = new Intent(Intent.ACTION_GET_CONTENT);
                i.addCategory(Intent.CATEGORY_OPENABLE);
                i.setType(image ? "image/*" : "*/*");
                try {
                    startActivityForResult(Intent.createChooser(i, "اختار ملف"), REQ_FILE);
                    return true;
                } catch (Exception e) {
                    fileCallback = null;
                    return false;
                }
            }
        });

        // 1.3.29: الشريط السفلي كان بيقع تحت شريط تنقل النظام. السبب إن الـWebView
        // بيعمل padding على نفسه، والعناصر position:fixed مش بتتحرك معاه، و env(safe-area-inset-*)
        // في أندرويد WebView بترجع صفر. الحل: الويندو edge-to-edge والحشو على الـroot نفسه،
        // فالـWebView بيترسم جوه المنطقة الآمنة والعناصر الثابتة تتحرك معاه.
        root = new FrameLayout(this);
        root.setBackgroundColor(Color.parseColor(BG_LIGHT));
        root.addView(web, new FrameLayout.LayoutParams(-1, -1));
        if (Build.VERSION.SDK_INT >= 30) {
            try {
                getWindow().setDecorFitsSystemWindows(false);
            } catch (Exception ignored) {
            }
        }
        root.setOnApplyWindowInsetsListener(new View.OnApplyWindowInsetsListener() {
            @Override
            public WindowInsets onApplyWindowInsets(View v, WindowInsets ins) {
                int t = 0, b = 0, l = 0, r = 0, ime = 0;
                if (Build.VERSION.SDK_INT >= 30) {
                    Insets sb = ins.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
                    t = sb.top;
                    b = sb.bottom;
                    l = sb.left;
                    r = sb.right;
                    ime = ins.getInsets(WindowInsets.Type.ime()).bottom;
                } else {
                    // قبل 30 الويندو مش edge-to-edge، فالنظام بيحجز المساحة بنفسه
                    t = ins.getSystemWindowInsetTop();
                    b = ins.getSystemWindowInsetBottom();
                    l = ins.getSystemWindowInsetLeft();
                    r = ins.getSystemWindowInsetRight();
                }
                int bottom = Math.max(b, ime);
                if (v.getPaddingTop() != t || v.getPaddingBottom() != bottom
                        || v.getPaddingLeft() != l || v.getPaddingRight() != r) {
                    v.setPadding(l, t, r, bottom);
                }
                return ins;
            }
        });

        setContentView(root);
        applyBars(false);

        route(null);
    }

    /** Keeps the status and navigation bars readable in both themes. */
    void applyBars(boolean isDark) {
        this.dark = isDark;
        int bg = Color.parseColor(isDark ? BG_DARK : BG_LIGHT);
        if (this.root != null) {
            this.root.setBackgroundColor(bg);
            this.web.setBackgroundColor(bg);
        }
        try {
            if (Build.VERSION.SDK_INT >= 35) {
                getWindow().getDecorView().setSystemUiVisibility(
                        FLAG_LAYOUT_STABLE | (isDark ? 0 : (FLAG_LIGHT_STATUS | FLAG_LIGHT_NAV)));
            } else {
                getWindow().setStatusBarColor(Color.parseColor(BAR_TEAL));
                getWindow().setNavigationBarColor(Build.VERSION.SDK_INT >= 26 ? bg : Color.BLACK);
                getWindow().getDecorView().setSystemUiVisibility(
                        FLAG_LAYOUT_STABLE | (isDark ? 0 : FLAG_LIGHT_NAV));
            }
        } catch (Exception e) {
        }
    }

    WebView webView() {
        return web;
    }

    /**
     * 1.3.42: طبقة مخفية فوق الواجهة — المستند بيتجهّز فيها (WebView شفاف ومعطّل) قبل
     * ما يتحوّل PDF أو صورة للمشاركة، وبعدها بتتشال. معطّلة عشان ما تاخدش أي لمس.
     */
    void addOverlay(View v) {
        addOverlay(v, -1);
    }

    /** نفس الحاجة بعرض محدّد بالبكسل — الـPDF بيترسم أعرض من الشاشة عشان يطلع A4 مضبوط. */
    void addOverlay(View v, int widthPx) {
        if (root == null || v == null) return;
        try {
            root.addView(v, new FrameLayout.LayoutParams(widthPx > 0 ? widthPx : -1, -1));
        } catch (Throwable ignored) {
        }
    }

    void removeOverlay(View v) {
        if (root == null || v == null) return;
        try {
            if (v.getParent() instanceof ViewGroup) ((ViewGroup) v.getParent()).removeView(v);
        } catch (Throwable ignored) {
        }
    }

    /** The certificate this app was signed with. A repackaged APK does not match. */
    private static final String CERT_SHA256 = "3817e0d261d8160109a17ce8f3c0120ee9b8d950c52d940645528319ac353756";

    /** True when the running APK carries the release signature. Fails open on any doubt. */
    boolean signedByUs() {
        try {
            android.content.pm.PackageManager pm = getPackageManager();
            android.content.pm.Signature[] sigs;
            if (Build.VERSION.SDK_INT >= 28) {
                android.content.pm.SigningInfo si = pm.getPackageInfo(getPackageName(),
                        android.content.pm.PackageManager.GET_SIGNING_CERTIFICATES).signingInfo;
                sigs = si == null ? null : si.getApkContentsSigners();
            } else {
                sigs = pm.getPackageInfo(getPackageName(),
                        android.content.pm.PackageManager.GET_SIGNATURES).signatures;
            }
            if (sigs == null || sigs.length == 0) return true;
            java.security.MessageDigest md = java.security.MessageDigest.getInstance("SHA-256");
            StringBuilder sb = new StringBuilder();
            byte[] h = md.digest(sigs[0].toByteArray());
            for (int i = 0; i < h.length; i++) sb.append(String.format("%02x", h[i]));
            return CERT_SHA256.equals(sb.toString());
        } catch (Exception e) {
            return true;
        }
    }

    /** Sends the user to the app or to the activation screen. */
    void route(String reason) {
        String target;
        if (!signedByUs()) {
            web.loadDataWithBaseURL(null,
                    "<html dir=rtl><body style='font-family:sans-serif;padding:28px;background:#F5F1E9;color:#1C1917'>"
                    + "<h2>النسخة دي مش أصلية</h2><p>التطبيق اتعدّل بعد التوقيع، فمش هيفتح. "
                    + "نزّل النسخة الأصلية من اللي باعهالك.</p></body></html>",
                    "text/html", "UTF-8", null);
            return;
        }
        try {
            JSONObject st = bridge.state();
            boolean active = st.optBoolean("active", false);
            if (active) {
                target = "index.html";
            } else {
                String why = reason != null ? reason : st.optString("reason", "none");
                target = "activate.html?reason=" + why;
            }
        } catch (Exception e) {
            target = "activate.html?reason=none";
        }
        if (!target.equals(page)) {
            page = target;
            web.loadUrl("file:///android_asset/" + target);
        }
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (web == null) return;
        // Coming back after a while: the subscription may have ended in the meantime.
        if (page.startsWith("index.html")) {
            try {
                JSONObject st = bridge.state();
                if (st.optBoolean("active", false)) maybeAskNotif();
                if (!st.optBoolean("active", false)) {
                    page = "";
                    route(st.optString("reason", "expired"));
                }
            } catch (Exception e) {
            }
        }
    }

    /**
     * 1.3.41: إذن الإشعارات على أندرويد 13+.
     *
     * الجولة الأولى على API 33 وضّحت المشكلة: الإذن كان مطلوب من زرار في الإعدادات بس،
     * فالمدرس اللي مش بيدخل الإعدادات بيفضل من غير إشعارات — وأندرويد بيرمي أي إشعار
     * من غير إذن في السكوت، فالتطبيق يبان "مش شغال". بقى بيتطلب أوتوماتيك أول تشغيل،
     * مرة واحدة، وبعده لو المدرس رفض مرتين أندرويد مش هيعرض النافذة تاني — فالشاشة
     * بتوديه لإعدادات النظام مباشرة.
     */
    void maybeAskNotif() {
        try {
            if (Build.VERSION.SDK_INT < 33) return;
            if (Notif.allowed(this)) return;
            if ("1".equals(store.get("notif.asked"))) return;
            store.put("notif.asked", "1");
            requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"}, Notif.REQ);
        } catch (Throwable t) { }
    }

    void requestNotifPermission() {
        try {
            if (Build.VERSION.SDK_INT >= 33 && !Notif.allowed(this)) {
                requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"}, Notif.REQ);
            }
        } catch (Throwable t) { }
    }

    /** الإعدادات بتاعة إشعارات التطبيق نفسها، مش صفحة التطبيق العامة. */
    void openNotifSettings() {
        try {
            Intent i;
            if (Build.VERSION.SDK_INT >= 26) {
                i = new Intent(android.provider.Settings.ACTION_APP_NOTIFICATION_SETTINGS);
                i.putExtra(android.provider.Settings.EXTRA_APP_PACKAGE, getPackageName());
            } else {
                i = new Intent(android.provider.Settings.ACTION_APPLICATION_DETAILS_SETTINGS);
                i.setData(Uri.parse("package:" + getPackageName()));
            }
            i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            startActivity(i);
        } catch (Throwable t) {

        }
    }

    @Override
    protected void onActivityResult(int req, int res, Intent data) {
        if (req == REQ_FILE) {
            Uri[] out = null;
            if (res == RESULT_OK && data != null && data.getData() != null) out = new Uri[]{data.getData()};
            if (fileCallback != null) fileCallback.onReceiveValue(out);
            fileCallback = null;
            return;
        }
        if (req == REQ_SAVE) {
            String body = pendingSave;
            pendingSave = null;
            if (res != RESULT_OK || data == null || data.getData() == null) return;
            String message = "مش عارف أحفظ الملف";
            try {
                if (body != null) {
                    java.io.OutputStream o = getContentResolver().openOutputStream(data.getData());
                    try {
                        o.write(body.getBytes("UTF-8"));
                    } finally {
                        o.close();
                    }
                    message = "الملف اتحفظ";
                }
            } catch (Exception e) {
                android.util.Log.w("Hesseti", "save failed", e);
            }
            android.widget.Toast.makeText(this, message, android.widget.Toast.LENGTH_LONG).show();
            return;
        }
        super.onActivityResult(req, res, data);
    }

    /**
     * 1.3.40: the back button walks back through the app, it does not close it.
     *
     * The app is one page, so WebView history is empty and the old code closed the app from any
     * screen. The page owns the real state (open sheet, current tab), so it decides: it closes a
     * sheet, leaves the tour, or returns to النهارده, and only says "nothing left" from home.
     */
    @Override
    public void onBackPressed() {
        if (web == null) { super.onBackPressed(); return; }
        final boolean[] handled = {false};
        try {
            web.evaluateJavascript(
                "(function(){try{return (window.HessetiBack&&window.HessetiBack())?'1':'0'}catch(e){return '0'}})()",
                new ValueCallback<String>() {
                    @Override public void onReceiveValue(String v) {
                        handled[0] = v != null && v.indexOf('1') >= 0;
                        if (!handled[0]) MainActivity.super.onBackPressed();
                    }
                });
        } catch (Throwable t) {
            super.onBackPressed();
        }
    }

    @Override
    protected void onDestroy() {
        if (fileCallback != null) {
            try {
                fileCallback.onReceiveValue(null);
            } catch (Exception e) {
            }
            fileCallback = null;
        }
        if (web != null) {
            try {
                web.removeJavascriptInterface("HessetiNative");
                web.stopLoading();
                web.loadUrl("about:blank");
                if (web.getParent() instanceof ViewGroup) {
                    ((ViewGroup) web.getParent()).removeView(web);
                }
                web.destroy();
            } catch (Exception e) {
            }
            web = null;
        }
        super.onDestroy();
    }
}
