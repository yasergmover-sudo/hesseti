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
 * The real home of the app data: one JSON file in the app's private folder.
 * There is exactly one instance per process, so no writer can overwrite another with stale data.
 */
class Store {
    private static final String KS = "AndroidKeyStore";
    private static final String ALIAS = "hesseti_store_v1";
    private static final String MAGIC = "HSD1";

    private static Store instance;

    static synchronized Store of(Context c) {
        if (instance == null) instance = new Store(c.getApplicationContext());
        return instance;
    }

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

    private Store(Context context) {
        File dir = context.getFilesDir();
        if (dir != null && !dir.exists()) { dir.mkdirs(); }
        this.file = new File(dir, "hesseti-data.json");
        this.bak = new File(dir, "hesseti-data.bak");
        load();
    }

    private synchronized void load() {
        if (readInto(this.file)) return;
        quarantine(this.file);
        if (readInto(this.bak)) return;
        quarantine(this.bak);
    }

    private void quarantine(File f) {
        if (f.exists() && f.length() > 0) {
            f.renameTo(new File(f.getAbsolutePath() + ".unreadable-" + System.currentTimeMillis()));
        }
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
            Map<String, String> read = new HashMap<String, String>();
            Iterator<String> it = o.keys();
            while (it.hasNext()) {
                String k = it.next();
                read.put(k, o.getString(k));
            }
            this.map.putAll(read);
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

    /** @return false when the value could not be written to disk. */
    synchronized boolean put(String key, String value) {
        if (key == null) { return false; }
        String old = this.map.get(key);
        if (value == null) {
            if (old == null) { return true; }
            this.map.remove(key);
        } else {
            if (value.equals(old)) { return true; }
            this.map.put(key, value);
        }
        if (flush()) { return true; }
        if (old == null) { this.map.remove(key); } else { this.map.put(key, old); }
        return false;
    }

    private synchronized boolean flush() {
        File tmp = new File(this.file.getAbsolutePath() + ".tmp");
        FileOutputStream out = null;
        try {
            JSONObject o = new JSONObject();
            for (Map.Entry<String, String> e : this.map.entrySet()) { o.put(e.getKey(), e.getValue()); }
            out = new FileOutputStream(tmp);
            out.write(seal(o.toString()).getBytes("UTF-8"));
            out.flush();
            out.getFD().sync();
            out.close();
            out = null;
            if (this.file.exists()) { this.bak.delete(); this.file.renameTo(this.bak); }
            if (!tmp.renameTo(this.file)) {
                if (!copy(tmp, this.file)) {
                    /* 1.3.47: النسخ فشل → امسح الملف الناقص ورجّع النسخة القديمة مهما كان الحال */
                    this.file.delete();
                    if (this.bak.exists()) { this.bak.renameTo(this.file); }
                    return false;
                }
                tmp.delete();
            }
            return true;
        } catch (Exception e) {
            if (out != null) { try { out.close(); } catch (Exception e2) {} }
            /* 1.3.47: أي استثناء بعد ترحيل الملف للنسخة الاحتياطية = رجّعها مكانها */
            try { if (!this.file.exists() && this.bak.exists()) { this.bak.renameTo(this.file); } } catch (Exception e3) {}
            return false;
        }
    }

    private static boolean copy(File from, File to) {
        FileInputStream in = null;
        FileOutputStream out = null;
        try {
            in = new FileInputStream(from);
            out = new FileOutputStream(to);
            byte[] b = new byte[8192];
            int n;
            while ((n = in.read(b)) > 0) { out.write(b, 0, n); }
            out.flush();
            out.getFD().sync();
            return true;
        } catch (Exception e) {
            return false;
        } finally {
            if (in != null) { try { in.close(); } catch (Exception e) {} }
            if (out != null) { try { out.close(); } catch (Exception e) {} }
        }
    }
}
