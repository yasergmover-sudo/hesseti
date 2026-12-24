package com.hesseti.app;

import android.content.Context;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.util.HashMap;
import java.util.Iterator;
import java.util.Map;

import org.json.JSONObject;

import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;

import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;

/**
 * The real home of the app data. The web UI keeps using its own storage calls, but
 * everything lands here first: one JSON file inside the app's private folder, so the
 * data survives the system clearing WebView storage or the user clearing the cache.
 *
 * Every write is all-or-nothing: the new content goes to a .tmp file, is flushed to
 * the disk, and only then renamed over the real file. The previous file stays beside
 * it as .bak, and is read when the main file is missing, empty or unreadable.
 */
class Store {
    /* 1.3.15: الملف على القرص مشفّر AES-GCM بمفتاح جوه Android Keystore
       (المفتاح نفسه مش بيتقرأ ولا يتصدّر من الجهاز). الملفات القديمة
       غير المشفّرة بتتقرأ عادي وبتتشفّر أول ما تتكتب. */
    private static final String KS = "AndroidKeyStore";
    private static final String ALIAS = "hesseti_store_v1";
    private static final String MAGIC = "HSD1";

    private SecretKey storeKey() {
        try {
            java.security.KeyStore ks = java.security.KeyStore.getInstance(KS);
            ks.load(null);
            if (!ks.containsAlias(ALIAS)) {
                KeyGenerator kg = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, KS);
                kg.init(new KeyGenParameterSpec.Builder(ALIAS,
                        KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT)
                        .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                        .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                        .setKeySize(256)
                        .build());
                kg.generateKey();
            }
            return (SecretKey) ks.getKey(ALIAS, null);
        } catch (Exception e) {
            return null;
        }
    }

    private String seal(String plain) {
        try {
            SecretKey k = storeKey();
            if (k == null) return plain;
            Cipher c = Cipher.getInstance("AES/GCM/NoPadding");
            c.init(Cipher.ENCRYPT_MODE, k);
            byte[] ct = c.doFinal(plain.getBytes("UTF-8"));
            return MAGIC + "\n" + b64(c.getIV()) + "\n" + b64(ct);
        } catch (Exception e) {
            return plain;
        }
    }

    private String open(String stored) {
        if (stored == null || !stored.startsWith(MAGIC)) return stored;
        try {
            String[] p = stored.split("\n");
            if (p.length < 3) return null;
            SecretKey k = storeKey();
            if (k == null) return null;
            Cipher c = Cipher.getInstance("AES/GCM/NoPadding");
            c.init(Cipher.DECRYPT_MODE, k, new GCMParameterSpec(128, unb64(p[1])));
            return new String(c.doFinal(unb64(p[2])), "UTF-8");
        } catch (Exception e) {
            return null;
        }
    }

    private static String b64(byte[] b) {
        return android.util.Base64.encodeToString(b, android.util.Base64.NO_WRAP);
    }

    private static byte[] unb64(String s) {
        return android.util.Base64.decode(s, android.util.Base64.NO_WRAP);
    }

    private final File file;
    private final File bak;
    private final Map<String, String> map = new HashMap<String, String>();

    Store(Context context) {
        File dir = context.getFilesDir();
        if (dir != null && !dir.exists()) { dir.mkdirs(); }
        this.file = new File(dir, "hesseti-data.json");
        this.bak = new File(dir, "hesseti-data.bak");
        load();
    }

    private synchronized void load() {
        if (!readInto(this.file)) { readInto(this.bak); }
    }

    private boolean readInto(File f) {
        if (f == null || !f.exists() || f.length() == 0) { return false; }
        FileInputStream in = null;
        try {
            in = new FileInputStream(f);
            ByteArrayOutputStream bo = new ByteArrayOutputStream();
            byte[] buf = new byte[8192];
            int n;
            while ((n = in.read(buf)) > 0) { bo.write(buf, 0, n); }
            String s = new String(bo.toByteArray(), "UTF-8");
            if (s.trim().length() == 0) { return false; }
            s = open(s);
            if (s == null || s.trim().length() == 0) { return false; }
            JSONObject o = new JSONObject(s);
            Iterator<String> it = o.keys();
            while (it.hasNext()) {
                String k = it.next();
                this.map.put(k, o.getString(k));
            }
            return true;
        } catch (Exception e) {
            return false;
        } finally {
            if (in != null) { try { in.close(); } catch (Exception e) {} }
        }
    }

    synchronized String get(String str) {
        if (str == null) { return null; }
        return this.map.get(str);
    }

    synchronized void put(String str, String str2) {
        if (str == null) { return; }
        if (str2 == null) {
            if (this.map.remove(str) == null) { return; }
        } else {
            if (str2.equals(this.map.get(str))) { return; }
            this.map.put(str, str2);
        }
        flush();
    }

    private synchronized void flush() {
        File tmp = new File(this.file.getAbsolutePath() + ".tmp");
        FileOutputStream out = null;
        try {
            JSONObject o = new JSONObject();
            for (Map.Entry<String, String> e : this.map.entrySet()) { o.put(e.getKey(), e.getValue()); }
            out = new FileOutputStream(tmp);
            out.write(seal(o.toString()).getBytes("UTF-8"));
            out.flush();
            try { out.getFD().sync(); } catch (Exception e) {}
            out.close();
            out = null;
            if (this.file.exists()) { this.bak.delete(); this.file.renameTo(this.bak); }
            if (!tmp.renameTo(this.file)) { copy(tmp, this.file); tmp.delete(); }
        } catch (Exception e) {
            if (out != null) { try { out.close(); } catch (Exception e2) {} }
        }
    }

    private static void copy(File from, File to) {
        FileInputStream in = null;
        FileOutputStream out = null;
        try {
            in = new FileInputStream(from);
            out = new FileOutputStream(to);
            byte[] b = new byte[8192];
            int n;
            while ((n = in.read(b)) > 0) { out.write(b, 0, n); }
            out.flush();
        } catch (Exception e) {
        } finally {
            if (in != null) { try { in.close(); } catch (Exception e) {} }
            if (out != null) { try { out.close(); } catch (Exception e) {} }
        }
    }
}
