package com.hesseti.lic;

import java.util.Calendar;
import java.util.Random;

import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

/**
 * Offline activation codes.
 *
 * A code carries: format version, a 40-bit hash of the device code, the expiry day,
 * and a 48-bit MAC over all of it. 15 bytes -> 24 Crockford characters, shown in
 * groups of four (ABCD-EFGH-JKMN-PQRS-TVWX-YZ12).
 *
 * Nothing here talks to a network, and the same code cannot be used on another device
 * because the device hash is inside the MAC.
 */
public final class License {

    public static final int VERSION = 1;
    public static final int BYTES = 15;
    public static final int PAYLOAD = 9;
    public static final int MAC_LEN = 6;

    /** 2024-01-01 as a day number, so an expiry fits in two bytes. */
    public static final long EPOCH = daysFromCivil(2024, 1, 1);
    public static final int LIFETIME_FLAG = 1;

    public static final String OK = "ok";
    public static final String ERR_FORMAT = "format";
    public static final String ERR_MAC = "mac";
    public static final String ERR_DEVICE = "device";
    public static final String ERR_EXPIRED = "expired";
    public static final String ERR_CLOCK = "clock";

    private License() { }

    public static class Result {
        public boolean ok;
        public String reason = ERR_FORMAT;
        public boolean lifetime;
        public long expiryDay;
        public String code = "";

        public String describe() {
            return ok ? "ok" : reason;
        }
    }

    // ---------------------------------------------------------------- issue

    /** @param days number of days from today, or 0 for a lifetime code. */
    public static String issue(String deviceCode, int days, long nowMs, Random rnd) {
        byte[] payload = new byte[PAYLOAD];
        boolean lifetime = days <= 0;
        payload[0] = (byte) ((VERSION << 4) | (lifetime ? LIFETIME_FLAG : 0));

        byte[] dh = DeviceCode.hashOf(deviceCode);
        System.arraycopy(dh, 0, payload, 1, 5);

        long expiry = lifetime ? 0xFFFFL : Math.min(0xFFFFL, localDay(nowMs) + days - EPOCH);
        payload[6] = (byte) ((expiry >>> 8) & 0xFF);
        payload[7] = (byte) (expiry & 0xFF);
        java.security.SecureRandom safeRnd = (rnd instanceof java.security.SecureRandom)
                ? (java.security.SecureRandom) rnd
                : new java.security.SecureRandom();
        payload[8] = (byte) safeRnd.nextInt(256);

        byte[] mac = mac(payload);
        byte[] all = new byte[BYTES];
        System.arraycopy(payload, 0, all, 0, PAYLOAD);
        System.arraycopy(mac, 0, all, PAYLOAD, MAC_LEN);
        return Codec.group(Codec.encode(all), 4);
    }

    // --------------------------------------------------------------- verify

    public static Result verify(String code, String deviceCode, long nowMs, long lastSeenDay) {
        Result r = new Result();
        r.code = code == null ? "" : code;

        byte[] all = Codec.decode(code, BYTES);
        if (all == null) {
            r.reason = ERR_FORMAT;
            return r;
        }
        byte[] payload = new byte[PAYLOAD];
        System.arraycopy(all, 0, payload, 0, PAYLOAD);
        byte[] given = new byte[MAC_LEN];
        System.arraycopy(all, PAYLOAD, given, 0, MAC_LEN);

        byte[] expect = mac(payload);
        int verifyLen = Math.min(MAC_LEN, expect.length);
        if (expect.length < MAC_LEN || !constantTimeEquals(given, expect, verifyLen)) {
            r.reason = ERR_MAC;
            return r;
        }
        int version = (payload[0] >>> 4) & 0x0F;
        if (version != VERSION) {
            r.reason = ERR_FORMAT;
            return r;
        }
        byte[] dh = DeviceCode.hashOf(deviceCode);
        for (int i = 0; i < 5; i++) {
            if (payload[1 + i] != dh[i]) {
                r.reason = ERR_DEVICE;
                return r;
            }
        }
        r.lifetime = (payload[0] & LIFETIME_FLAG) != 0;
        long stored = ((payload[6] & 0xFFL) << 8) | (payload[7] & 0xFFL);
        r.expiryDay = stored == 0xFFFFL ? Long.MAX_VALUE : stored + EPOCH;

        long today = localDay(nowMs);
        if (!r.lifetime && today > r.expiryDay) {
            r.reason = ERR_EXPIRED;
            return r;
        }
        // A clock that jumped backwards is treated as tampering, not as more time.
        // nowMs <= 0 means no real clock; lastSeenDay 0 is a first activation and is allowed.
        if (nowMs <= 0 || (lastSeenDay > 0 && today < lastSeenDay)) {
            r.reason = ERR_CLOCK;
            return r;
        }
        r.ok = true;
        r.reason = OK;
        return r;
    }

    // ---------------------------------------------------------------- dates

    /** Local calendar day number (days since 1970-01-01) for a wall-clock instant. */
    public static long localDay(long millis) {
        Calendar c = Calendar.getInstance();
        c.setTimeInMillis(millis);
        return daysFromCivil(c.get(Calendar.YEAR), c.get(Calendar.MONTH) + 1, c.get(Calendar.DAY_OF_MONTH));
    }

    public static long daysFromCivil(int y, int m, int d) {
        long yy = y - (m <= 2 ? 1 : 0);
        long era = (yy >= 0 ? yy : yy - 399) / 400;
        long yoe = yy - era * 400;
        long doy = (153 * (m + (m > 2 ? -3 : 9)) + 2) / 5 + d - 1;
        long doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
        return era * 146097 + doe - 719468;
    }

    public static int[] civilFromDays(long z) {
        z += 719468;
        long era = (z >= 0 ? z : z - 146096) / 146097;
        long doe = z - era * 146097;
        long yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
        long y = yoe + era * 400;
        long doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
        long mp = (5 * doy + 2) / 153;
        long d = doy - (153 * mp + 2) / 5 + 1;
        long m = mp + (mp < 10 ? 3 : -9);
        return new int[]{(int) (y + (m <= 2 ? 1 : 0)), (int) m, (int) d};
    }

    // --------------------------------------------------------------- crypto

    private static byte[] mac(byte[] payload) {
        try {
            Mac m = Mac.getInstance("HmacSHA256");
            m.init(new SecretKeySpec(Secret.key(), "HmacSHA256"));
            return m.doFinal(payload);
        } catch (Exception e) {
            throw new RuntimeException(e);
        }
    }

    private static boolean constantTimeEquals(byte[] a, byte[] b, int len) {
        int diff = 0;
        for (int i = 0; i < len; i++) diff |= (a[i] ^ b[i]);
        return diff == 0;
    }
}
