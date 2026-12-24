package com.hesseti.lic;

import java.nio.charset.Charset;
import java.security.MessageDigest;

/** Turns a raw device id into the short code the teacher sends to the seller. */
public final class DeviceCode {

    private static final Charset UTF8 = Charset.forName("UTF-8");
    private static final String DEV_SALT = "hesseti-dev-v1|";
    private static final String LIC_SALT = "hesseti-lic-v1|";

    private DeviceCode() { }

    public static String fromRawId(String rawId) {
        if (rawId == null) rawId = "";
        byte[] h = sha256(DEV_SALT + rawId.trim());
        byte[] b = new byte[5];
        System.arraycopy(h, 0, b, 0, 5);
        String s = Codec.encode(b);
        return s.substring(0, 4) + "-" + s.substring(4, 8);
    }

    public static byte[] hashOf(String deviceCode) {
        byte[] h = sha256(LIC_SALT + Codec.normalize(deviceCode));
        byte[] b = new byte[5];
        System.arraycopy(h, 0, b, 0, 5);
        return b;
    }

    static byte[] sha256(String s) {
        try {
            return MessageDigest.getInstance("SHA-256").digest(s.getBytes(UTF8));
        } catch (Exception e) {
            throw new RuntimeException(e);
        }
    }
}
