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
            JSONArray a = new JSONArray();
            JSONObject o = new JSONObject();
            o.put("id", 900001);
            o.put("at", at);
            o.put("title", "حصّتي — تجربة إشعار");
            o.put("body", "لو وصلك ده، الإشعارات شغالة على الموبايل ده.");
            a.put(o);
            int n = Reminders.schedule(act, a.toString());
            boolean now = Notif.show(act, "حصّتي", "الإشعارات شغالة ✓");
            return "{\"ok\":" + (n > 0 || now) + ",\"allowed\":" + Notif.allowed(act) + ",\"seconds\":" + seconds + "}";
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
    public void storeSet(String key, String value) {
        store.put(key, value);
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
            store.put("lic.lastSeen", String.valueOf(today));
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
            // A phone clock that once jumped forward used to lock the app for good: every
            // later check (and every new code) failed on the stored "last seen" day, and the
            // only way out was clearing the app data, which wipes the teacher's records.
            // A code minted after the problem, i.e. a different one from the stored code,
            // now resets that baseline instead of being refused.
            if (!r.ok && License.ERR_CLOCK.equals(r.reason)) {
                String stored = store.get("lic.code");
                String given = com.hesseti.lic.Codec.normalize(code);
                if (stored == null || !stored.equals(given)) {
                    License.Result r2 = License.verify(code, deviceCode(), now, 0);
                    if (r2.ok) r = r2;
                }
            }
            if (!r.ok) {
                o.put("ok", false);
                o.put("reason", r.reason);
                return o.toString();
            }
            store.put("lic.code", com.hesseti.lic.Codec.normalize(code));
            store.put("lic.lastSeen", String.valueOf(License.localDay(now)));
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

    private static byte[] pbkdf2(String pass, byte[] salt, int iter, int len) {
        try {
            javax.crypto.SecretKeyFactory f;
            try {
                f = javax.crypto.SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256");
            } catch (Exception e) {
                f = javax.crypto.SecretKeyFactory.getInstance("PBKDF2WithHmacSHA1");
            }
            javax.crypto.spec.PBEKeySpec spec = new javax.crypto.spec.PBEKeySpec(
                    pass.toCharArray(), salt, iter, len * 8);
            return f.generateSecret(spec).getEncoded();
        } catch (Exception e) {
            return null;
        }
    }

    /** Stores a PIN as pbkdf2 + random salt, never as a plain hash of the digits. */
    @JavascriptInterface
    public String pinMake(String pin) {
        try {
            byte[] salt = new byte[16];
            new java.security.SecureRandom().nextBytes(salt);
            byte[] h = pbkdf2(pin == null ? "" : pin, salt, PIN_ITER, 32);
            if (h == null) return "";
            return "p2$" + PIN_ITER + "$" + b64(salt) + "$" + b64(h);
        } catch (Exception e) {
            return "";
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
            byte[] got = pbkdf2(pin == null ? "" : pin, salt, iter, want.length);
            if (got == null) return "0";
            int diff = 0;
            for (int i = 0; i < want.length; i++) diff |= (want[i] ^ got[i]);
            return diff == 0 ? "1" : "0";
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
        try {
            if (envelope == null) return "";
            String[] p = envelope.trim().split("\n");
            if (p.length != 5 || !"HSA1".equals(p[0].trim())) return "";
            int iter = Integer.parseInt(p[1].trim());
            byte[] salt = unb64(p[2].trim());
            byte[] iv = unb64(p[3].trim());
            byte[] data = unb64(p[4].trim());
            byte[] key = pbkdf2(pass == null ? "" : pass, salt, iter, 32);
            if (key == null) return "";
            javax.crypto.Cipher c = javax.crypto.Cipher.getInstance("AES/GCM/NoPadding");
            c.init(javax.crypto.Cipher.DECRYPT_MODE, new javax.crypto.spec.SecretKeySpec(key, "AES"),
                    new javax.crypto.spec.GCMParameterSpec(128, iv));
            return new String(c.doFinal(data), "UTF-8");
        } catch (Exception e) {
            return "";
        }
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
    @JavascriptInterface
    public void saveFile(String name, String text) {
        final String safe = name == null ? "hessati-backup.json" : name.replaceAll("[^A-Za-z0-9._-]", "_");
        final String body = text == null ? "" : text;
        final String where;
        try {
            if (Build.VERSION.SDK_INT >= 29) {
                ContentValues v = new ContentValues();
                v.put(MediaStore.Downloads.DISPLAY_NAME, safe);
                v.put(MediaStore.Downloads.MIME_TYPE, "application/json");
                v.put(MediaStore.Downloads.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS);
                Uri uri = act.getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, v);
                if (uri == null) throw new Exception("insert failed");
                java.io.OutputStream out = act.getContentResolver().openOutputStream(uri);
                out.write(body.getBytes("UTF-8"));
                out.close();
                where = "التنزيلات";
            } else {
                File dir = act.getExternalFilesDir(null);
                if (dir == null) dir = act.getFilesDir();
                File f = new File(dir, safe);
                FileOutputStream out = new FileOutputStream(f);
                out.write(body.getBytes("UTF-8"));
                out.close();
                where = f.getAbsolutePath();
            }
            act.runOnUiThread(new Runnable() {
                public void run() {
                    android.widget.Toast.makeText(act, "الملف اتحفظ في " + where, android.widget.Toast.LENGTH_LONG).show();
                }
            });
        } catch (Exception e) {
            act.runOnUiThread(new Runnable() {
                public void run() {
                    android.widget.Toast.makeText(act, "مش عارف أحفظ الملف", android.widget.Toast.LENGTH_SHORT).show();
                }
            });
        }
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
