package com.hesseti.app;

import android.app.Activity;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.ContentValues;
import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.os.Environment;
import android.provider.MediaStore;
import android.os.Build;
import android.print.PrintAttributes;
import android.print.PrintDocumentAdapter;
import android.print.PrintManager;
import android.provider.Settings;
import android.webkit.JavascriptInterface;
import android.webkit.WebView;

import com.hesseti.lic.DeviceCode;
import com.hesseti.lic.License;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.File;
import java.io.FileOutputStream;

/** Everything the web page is allowed to ask the native side to do. */
class Bridge {

    private final MainActivity act;
    private final Store store;

    Bridge(MainActivity act, Store store) {
        this.act = act;
        this.store = store;
    }

    // ---------------------------------------------------------- notifications

    /** هل الإشعارات مسموحة على الجهاز ده؟ الشاشة بتقرأ ده عشان تقول للمدرس بصراحة. */
    @JavascriptInterface
    public String notifState() {
        try {
            JSONObject o = new JSONObject();
            o.put("allowed", Notif.allowed(act));
            o.put("channel", true);
            o.put("pending", Reminders.pending(act));
            o.put("sdk", Build.VERSION.SDK_INT);
            return o.toString();
        } catch (Exception e) {
            return "{\"allowed\":false}";
        }
    }

    /** يفتح إعدادات إشعارات التطبيق في النظام — بعد رفضين أندرويد مش هيعرض النافذة تاني. */
    @JavascriptInterface
    public void openNotifSettings() {
        act.runOnUiThread(new Runnable() {
            @Override public void run() { act.openNotifSettings(); }
        });
    }

    @JavascriptInterface
    public void requestNotif() {
        act.runOnUiThread(new Runnable() {
            @Override public void run() { act.requestNotifPermission(); }
        });
    }

    /** الجدول كله بيتبعت من الصفحة: [{id, at (ms), title, body}]. بيرجع عدد اللي اتجدول. */
    @JavascriptInterface
    public String scheduleReminders(String json) {
        int n = Reminders.schedule(act, json);
        return "{\"ok\":true,\"count\":" + n + "}";
    }

    /** زرار «جرّب الإشعار»: إشعار بعد عدد ثواني، عشان المدرس يتأكد إنه شغال. */
    @JavascriptInterface
    public String testNotif(int seconds) {
        try {
            long at = System.currentTimeMillis() + Math.max(1, seconds) * 1000L;
            String cur = store.get(Reminders.KEY);
            org.json.JSONArray arr = new org.json.JSONArray(cur == null || cur.length() == 0 ? "[]" : cur);
            org.json.JSONObject one = new org.json.JSONObject();
            one.put("id", 900001);
            one.put("at", at);
            one.put("title", "حصّتي — تجربة إشعار");
            one.put("body", "لو وصلك ده، الإشعارات شغالة على الموبايل ده.");
            arr.put(one);
            boolean set = Reminders.schedule(act, arr.toString()) > 0;
            boolean now = Notif.show(act, "حصّتي", "الإشعارات شغالة ✓");
            return "{\"ok\":" + (set || now) + ",\"allowed\":" + Notif.allowed(act) + ",\"seconds\":" + seconds + "}";
        } catch (Throwable t) {
            return "{\"ok\":false}";
        }
    }

    // ------------------------------------------------------------- storage

    @JavascriptInterface
    public String storeGet(String key) {
        return store.get(key);
    }

    @JavascriptInterface
    public boolean storeSet(String key, String value) {
        if (key == null || key.startsWith("lic.") || key.startsWith("notif.") || Reminders.KEY.equals(key)) {
            return false;
        }
        return store.put(key, value);
    }

    // ------------------------------------------------------------- licence

    String rawDeviceId() {
        String id = null;
        try {
            id = Settings.Secure.getString(act.getContentResolver(), Settings.Secure.ANDROID_ID);
        } catch (Exception e) {
        }
        if (id == null || id.length() == 0 || "9774d56d682e549c".equals(id)) {
            id = Build.MANUFACTURER + "|" + Build.MODEL + "|" + Build.SERIAL + "|" + Build.FINGERPRINT;
        }
        return id;
    }

    String deviceCode() {
        return DeviceCode.fromRawId(rawDeviceId());
    }

    private long lastSeen() {
        try {
            String v = store.get("lic.lastSeen");
            return v == null ? 0 : Long.parseLong(v);
        } catch (Exception e) {
            return 0;
        }
    }

    /** Re-checks the stored code every time the app comes to the front. */
    JSONObject state() {
        JSONObject o = new JSONObject();
        try {
            String code = store.get("lic.code");
            long now = System.currentTimeMillis();
            if (code == null || code.length() == 0) {
                o.put("active", false);
                o.put("reason", "none");
                return o;
            }
            License.Result r = License.verify(code, deviceCode(), now, lastSeen());
            if (!r.ok) {
                o.put("active", false);
                o.put("reason", r.reason);
                return o;
            }
            long today = License.localDay(now);
            store.put("lic.lastSeen", String.valueOf(Math.max(today, lastSeen())));
            o.put("active", true);
            o.put("lifetime", r.lifetime);
            o.put("until", r.lifetime ? "" : isoDate(r.expiryDay));
            o.put("daysLeft", r.lifetime ? -1 : (r.expiryDay - today));
            return o;
        } catch (Exception e) {
            try {
                o.put("active", false);
                o.put("reason", "format");
            } catch (Exception ignored) {
            }
            return o;
        }
    }

    /** اسم الإصدار الفعلي من الحزمة، عشان الشاشات ما تعرضش رقم ثابت. */
    @JavascriptInterface
    public String appVersion() {
        try {
            android.content.pm.PackageInfo pi = act.getPackageManager().getPackageInfo(act.getPackageName(), 0);
            return pi.versionName == null ? "" : pi.versionName;
        } catch (Throwable t) {
            return "";
        }
    }

    @JavascriptInterface
    public String license() {
        return state().toString();
    }

    @JavascriptInterface
    public String activate(String code) {
        JSONObject o = new JSONObject();
        try {
            long now = System.currentTimeMillis();
            long seen = lastSeen();
            License.Result r = License.verify(code, deviceCode(), now, seen);
            boolean resetClock = false;
            if (!r.ok && License.ERR_CLOCK.equals(r.reason)) {
                String stored = store.get("lic.code");
                License.Result old = stored == null ? null : License.verify(stored, deviceCode(), 0L, 0);
                License.Result r2 = License.verify(code, deviceCode(), now, 0);
                if (r2.ok && (old == null || !old.ok || r2.expiryDay > old.expiryDay)) {
                    r = r2;
                    resetClock = true;
                }
            }
            if (!r.ok) {
                o.put("ok", false);
                o.put("reason", r.reason);
                return o.toString();
            }
            store.put("lic.code", com.hesseti.lic.Codec.normalize(code));
            long day = License.localDay(now);
            store.put("lic.lastSeen", String.valueOf(resetClock ? day : Math.max(day, seen)));
            o.put("ok", true);
            o.put("lifetime", r.lifetime);
            o.put("until", r.lifetime ? "" : isoDate(r.expiryDay));
            o.put("daysLeft", r.lifetime ? -1 : (r.expiryDay - License.localDay(now)));
            return o.toString();
        } catch (Exception e) {
            try {
                o.put("ok", false);
                o.put("reason", "format");
            } catch (Exception ignored) {
            }
            return o.toString();
        }
    }

    @JavascriptInterface
    public String deviceCodeJs() {
        return deviceCode();
    }

    @JavascriptInterface
    public void openApp() {
        act.runOnUiThread(new Runnable() {
            public void run() {
                act.route(null);
            }
        });
    }

    static String isoDate(long day) {
        int[] ymd = License.civilFromDays(day);
        return ymd[0] + "-" + (ymd[1] < 10 ? "0" : "") + ymd[1] + "-" + (ymd[2] < 10 ? "0" : "") + ymd[2];
    }


    // -------------------------------------------------------------- الحماية

    private static final int PIN_ITER = 120000;

    /** PBKDF2-HMAC-SHA256 written over Mac, so every Android version derives the same key. */
    private static byte[] pbkdf2(String pass, byte[] salt, int iter, int len) {
        try {
            byte[] secret = pass.getBytes("UTF-8");
            if (secret.length == 0) secret = new byte[1];
            javax.crypto.Mac mac = javax.crypto.Mac.getInstance("HmacSHA256");
            mac.init(new javax.crypto.spec.SecretKeySpec(secret, "HmacSHA256"));
            byte[] out = new byte[len];
            int off = 0;
            for (int block = 1; off < len; block++) {
                mac.update(salt);
                mac.update(new byte[]{(byte) (block >>> 24), (byte) (block >>> 16),
                        (byte) (block >>> 8), (byte) block});
                byte[] u = mac.doFinal();
                byte[] t = u.clone();
                for (int i = 1; i < iter; i++) {
                    u = mac.doFinal(u);
                    for (int j = 0; j < t.length; j++) t[j] ^= u[j];
                }
                int n = Math.min(t.length, len - off);
                System.arraycopy(t, 0, out, off, n);
                off += n;
            }
            return out;
        } catch (Exception e) {
            return null;
        }
    }

    /** kind 0 is the current derivation; 1 and 2 open data written by earlier versions. */
    private static byte[] derive(int kind, String pass, byte[] salt, int iter, int len) {
        if (kind == 0) return pbkdf2(pass, salt, iter, len);
        try {
            javax.crypto.SecretKeyFactory f = javax.crypto.SecretKeyFactory.getInstance(
                    kind == 1 ? "PBKDF2WithHmacSHA256" : "PBKDF2WithHmacSHA1");
            return f.generateSecret(new javax.crypto.spec.PBEKeySpec(
                    pass.toCharArray(), salt, iter, len * 8)).getEncoded();
        } catch (Exception e) {
            return null;
        }
    }

    @JavascriptInterface
    public String pinCheck(String pin, String stored) {
        try {
            if (stored == null) return "0";
            String[] p = stored.split("\\$");
            if (p.length != 4 || !"p2".equals(p[0])) return "0";
            int iter = Integer.parseInt(p[1]);
            byte[] salt = unb64(p[2]);
            byte[] want = unb64(p[3]);
            for (int kind = 0; kind < 3; kind++) {
                byte[] got = derive(kind, pin == null ? "" : pin, salt, iter, want.length);
                if (got != null && java.security.MessageDigest.isEqual(want, got)) return "1";
            }
            return "0";
        } catch (Exception e) {
            return "0";
        }
    }

    private static String b64(byte[] b) {
        return android.util.Base64.encodeToString(b, android.util.Base64.NO_WRAP);
    }

    private static byte[] unb64(String s) {
        return android.util.Base64.decode(s, android.util.Base64.NO_WRAP);
    }

    /** A backup file locked with a password: HSA1 header + AES-GCM. */
    @JavascriptInterface
    public String encryptText(String text, String pass) {
        try {
            byte[] salt = new byte[16];
            byte[] iv = new byte[12];
            java.security.SecureRandom r = new java.security.SecureRandom();
            r.nextBytes(salt);
            r.nextBytes(iv);
            byte[] key = pbkdf2(pass == null ? "" : pass, salt, PIN_ITER, 32);
            if (key == null) return "";
            javax.crypto.Cipher c = javax.crypto.Cipher.getInstance("AES/GCM/NoPadding");
            c.init(javax.crypto.Cipher.ENCRYPT_MODE, new javax.crypto.spec.SecretKeySpec(key, "AES"),
                    new javax.crypto.spec.GCMParameterSpec(128, iv));
            byte[] out = c.doFinal((text == null ? "" : text).getBytes("UTF-8"));
            return "HSA1\n" + PIN_ITER + "\n" + b64(salt) + "\n" + b64(iv) + "\n" + b64(out);
        } catch (Exception e) {
            return "";
        }
    }

    @JavascriptInterface
    public String decryptText(String envelope, String pass) {
        if (envelope == null) return "";
        String[] p = envelope.trim().split("\n");
        if (p.length != 5 || !"HSA1".equals(p[0].trim())) return "";
        String pw = pass == null ? "" : pass;
        for (int kind = 0; kind < 3; kind++) {
            try {
                int iter = Integer.parseInt(p[1].trim());
                if (iter < 1 || iter > 1000000) return "";
                byte[] key = derive(kind, pw, unb64(p[2].trim()), iter, 32);
                if (key == null) continue;
                javax.crypto.Cipher c = javax.crypto.Cipher.getInstance("AES/GCM/NoPadding");
                c.init(javax.crypto.Cipher.DECRYPT_MODE, new javax.crypto.spec.SecretKeySpec(key, "AES"),
                        new javax.crypto.spec.GCMParameterSpec(128, unb64(p[3].trim())));
                return new String(c.doFinal(unb64(p[4].trim())), "UTF-8");
            } catch (Exception e) {
                // wrong derivation or wrong password: try the next one
            }
        }
        return "";
    }

    /** Saves an encrypted backup where the user can find it again. */
    @JavascriptInterface
    public void saveFileEnc(String name, String text, String pass) {
        String env = encryptText(text, pass);
        if (env.length() == 0) {
            act.runOnUiThread(new Runnable() {
                public void run() {
                    android.widget.Toast.makeText(act, "مش عارف أشفّر الملف", android.widget.Toast.LENGTH_SHORT).show();
                }
            });
            return;
        }
        saveFile(name, env);
    }

    // ------------------------------------------------------------- helpers

    @JavascriptInterface
    public void copy(final String text) {
        act.runOnUiThread(new Runnable() {
            public void run() {
                try {
                    ClipboardManager cm = (ClipboardManager) act.getSystemService(Context.CLIPBOARD_SERVICE);
                    cm.setPrimaryClip(ClipData.newPlainText("hesseti", text));
                } catch (Exception e) {
                }
            }
        });
    }

    /**
     * Opens a link in whatever app owns it (WhatsApp for wa.me links, the browser for
     * the rest). window.open does nothing inside a WebView, so every "send on WhatsApp"
     * button goes through here.
     */
    @JavascriptInterface
    public void openUrl(String url) {
        if (url == null) return;
        final String u = url.trim();
        if (!(u.startsWith("https://") || u.startsWith("http://"))) return;
        act.runOnUiThread(new Runnable() {
            public void run() {
                try {
                    Intent i = new Intent(Intent.ACTION_VIEW, Uri.parse(u));
                    i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                    act.startActivity(i);
                } catch (Exception e) {
                    android.widget.Toast.makeText(act, "مفيش تطبيق يفتح اللينك ده", android.widget.Toast.LENGTH_SHORT).show();
                }
            }
        });
    }

    /** Keeps the status and navigation bars readable when the app switches between light and dark. */
    @JavascriptInterface
    public void setTheme(final boolean dark) {
        act.runOnUiThread(new Runnable() {
            public void run() {
                act.applyBars(dark);
            }
        });
    }

    @JavascriptInterface
    public void printPage() {
        act.runOnUiThread(new Runnable() {
            public void run() {
                try {
                    WebView w = act.webView();
                    String job = "hesseti-" + System.currentTimeMillis();
                    PrintManager pm = (PrintManager) act.getSystemService(Context.PRINT_SERVICE);
                    PrintDocumentAdapter adapter = Build.VERSION.SDK_INT >= 21
                            ? w.createPrintDocumentAdapter(job)
                            : w.createPrintDocumentAdapter();
                    pm.print(job, adapter, new PrintAttributes.Builder().build());
                } catch (Exception e) {
                }
            }
        });
    }

    /**
     * 1.3.42: مشاركة مستند حقيقي — PDF أو صورة — من شيت المشاركة بتاع أندرويد.
     * kind = "pdf" (الافتراضي) أو "png".
     */
    @JavascriptInterface
    public void shareDoc(String html, String name, String kind) {
        if (html == null || html.length() == 0) return;
        boolean asPdf = kind == null || kind.length() == 0 || "pdf".equalsIgnoreCase(kind);
        Sharer.share(act, html, name, asPdf);
    }

    /** Saves an exported backup file where the user can find it again. */
    /** Saves an exported backup file where the user can find it again. */
    @JavascriptInterface
    public void saveFile(String name, String text) {
        final String safe = name == null ? "hessati-backup.json" : name.replaceAll("[^A-Za-z0-9._-]", "_");
        final String body = text == null ? "" : text;
        if (Build.VERSION.SDK_INT < 29) {
            act.runOnUiThread(new Runnable() {
                public void run() {
                    act.createDocument(safe, body);
                }
            });
            return;
        }
        Uri uri = null;
        String message;
        try {
            ContentValues v = new ContentValues();
            v.put(MediaStore.Downloads.DISPLAY_NAME, safe);
            v.put(MediaStore.Downloads.MIME_TYPE, "application/json");
            v.put(MediaStore.Downloads.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS);
            uri = act.getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, v);
            if (uri == null) throw new Exception("insert failed");
            java.io.OutputStream out = act.getContentResolver().openOutputStream(uri);
            try {
                out.write(body.getBytes("UTF-8"));
            } finally {
                out.close();
            }
            message = "الملف اتحفظ في التنزيلات";
        } catch (Exception e) {
            if (uri != null) {
                try { act.getContentResolver().delete(uri, null, null); } catch (Exception ignored) { }
            }
            message = "مش عارف أحفظ الملف";
        }
        toast(message);
    }

    @JavascriptInterface
    public void toast(final String msg) {
        act.runOnUiThread(new Runnable() {
            public void run() {
                android.widget.Toast.makeText(act, msg, android.widget.Toast.LENGTH_SHORT).show();
            }
        });
    }
}
