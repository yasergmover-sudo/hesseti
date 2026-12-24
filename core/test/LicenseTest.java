package com.hesseti.lic;

import java.util.Random;

/** Runs the real signing and verification code on a plain JVM. */
public class LicenseTest {

    private static int pass = 0;
    private static int fail = 0;

    private static void check(String name, boolean ok, String detail) {
        if (ok) {
            pass++;
            System.out.println("PASS  " + name + (detail == null ? "" : "   [" + detail + "]"));
        } else {
            fail++;
            System.out.println("FAIL  " + name + (detail == null ? "" : "   [" + detail + "]"));
        }
    }

    public static void main(String[] args) {
        long now = System.currentTimeMillis();
        long day = 86400000L;
        String devA = DeviceCode.fromRawId("android-id-of-teacher-A");
        String devB = DeviceCode.fromRawId("android-id-of-teacher-B");

        check("device code is stable", devA.equals(DeviceCode.fromRawId("android-id-of-teacher-A")), devA);
        check("device code shape", devA.matches("[0-9A-Z]{4}-[0-9A-Z]{4}"), devA);
        check("two devices differ", !devA.equals(devB), devA + " vs " + devB);

        String code30 = License.issue(devA, 30, now, new Random(1));
        check("code length 24 + 6 groups", code30.replace("-", "").length() == 24 && code30.split("-").length == 6, code30);

        License.Result r = License.verify(code30, devA, now, 0);
        check("valid code activates on its device", r.ok, r.describe());

        long expectedExpiry = License.localDay(now) + 30;
        check("expiry is today+30", !r.lifetime && r.expiryDay == expectedExpiry, "expiryDay=" + r.expiryDay);

        License.Result r2 = License.verify(code30, devB, now, 0);
        check("same code rejected on another device", !r2.ok && License.ERR_DEVICE.equals(r2.reason), r2.describe());

        License.Result r3 = License.verify(code30, devA, now + 40 * day, 0);
        check("expired code rejected after 40 days", !r3.ok && License.ERR_EXPIRED.equals(r3.reason), r3.describe());

        License.Result r4 = License.verify(code30, devA, now + 29 * day, 0);
        check("still valid on day 29", r4.ok, r4.describe());

        License.Result r5 = License.verify(code30, devA, now + 30 * day, 0);
        check("still valid on the last day", r5.ok, r5.describe());

        String life = License.issue(devA, 0, now, new Random(2));
        License.Result r6 = License.verify(life, devA, now + 3650 * day, 0);
        check("lifetime code valid 10 years later", r6.ok && r6.lifetime, r6.describe());

        String lower = code30.toLowerCase().replace("-", " ");
        License.Result r7 = License.verify(lower, devA, now, 0);
        check("lowercase / spaced input accepted", r7.ok, r7.describe());

        char[] chars = code30.replace("-", "").toCharArray();
        chars[5] = chars[5] == 'A' ? 'B' : 'A';
        String tampered = new String(chars);
        License.Result r8 = License.verify(tampered, devA, now, 0);
        check("tampered code rejected", !r8.ok, r8.describe());

        License.Result r9 = License.verify("hello-world", devA, now, 0);
        check("junk rejected as format", !r9.ok && License.ERR_FORMAT.equals(r9.reason), r9.describe());

        License.Result r10 = License.verify(code30, devA, now, License.localDay(now) + 5);
        check("clock rolled back is refused", !r10.ok && License.ERR_CLOCK.equals(r10.reason), r10.describe());

        String code1 = License.issue(devA, 1, now, new Random(3));
        License.Result r11 = License.verify(code1, devA, now, 0);
        License.Result r12 = License.verify(code1, devA, now + 2 * day, 0);
        check("1-day code: valid now, dead after 2 days", r11.ok && !r12.ok, r11.describe() + " / " + r12.describe());

        Random zero = new Random() {
            public int nextInt(int bound) { return 0; }
        };
        Random max = new Random() {
            public int nextInt(int bound) { return bound - 1; }
        };
        String c1 = License.issue(devA, 30, now, zero);
        String c2 = License.issue(devA, 30, now, max);
        check("serial changes the code", !c1.equals(c2), c1 + " vs " + c2);
        check("both serial variants still verify", License.verify(c1, devA, now, 0).ok && License.verify(c2, devA, now, 0).ok, null);

        int[] ymd = License.civilFromDays(License.localDay(now) + 30);
        System.out.println("expiry date for a 30-day code issued today: " + ymd[0] + "-" + ymd[1] + "-" + ymd[2]);

        System.out.println();
        System.out.println("RESULT: " + pass + " passed, " + fail + " failed");
        if (fail > 0) System.exit(1);
    }
}
