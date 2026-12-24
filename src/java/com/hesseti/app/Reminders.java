package com.hesseti.app;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.os.Build;

import org.json.JSONArray;
import org.json.JSONObject;

/**
 * 1.3.41: جدولة التذكيرات في نظام أندرويد، مش مؤقت جوه الصفحة.
 *
 * المؤقت القديم (setTimeout) كان بيقف أول ما التطبيق يتقفل. هنا كل تذكير بيتحول لـAlarm
 * دقيق (setExactAndAllowWhileIdle) بيتنفذ والتطبيق مقفول، والجدول محفوظ في المخزن المشفّر
 * عشان BootReceiver يعيد جدولته بعد ريستارت الموبايل.
 */
final class Reminders {

    static final String KEY = "reminders.json";
    private static final String ACT = "com.hesseti.app.REMIND";

    private Reminders() { }

    private static PendingIntent pi(Context c, int id, String title, String body) {
        Intent i = new Intent(c, ReminderReceiver.class);
        i.setAction(ACT);
        i.putExtra("id", id);
        i.putExtra("title", title);
        i.putExtra("body", body);
        int flags = PendingIntent.FLAG_UPDATE_CURRENT;
        if (Build.VERSION.SDK_INT >= 23) flags |= PendingIntent.FLAG_IMMUTABLE;
        return PendingIntent.getBroadcast(c, id, i, flags);
    }

    /** Cancels what was scheduled before and schedules everything in `json` that is still ahead. */
    static int schedule(Context c, String json) {
        try {
            AlarmManager am = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE);
            if (am == null) return 0;
            try { new Store(c).put(KEY, json == null ? "[]" : json); } catch (Throwable t) { }
            JSONArray a = new JSONArray(json == null ? "[]" : json);
            long now = System.currentTimeMillis();
            int n = 0;
            for (int i = 0; i < a.length(); i++) {
                JSONObject o = a.optJSONObject(i);
                if (o == null) continue;
                int id = o.optInt("id", i + 1);
                long at = o.optLong("at", 0);
                PendingIntent p = pi(c, id, o.optString("title", "حصّتي"), o.optString("body", ""));
                if (at <= now) { am.cancel(p); continue; }
                try {
                    if (Build.VERSION.SDK_INT >= 23) am.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, p);
                    else am.setExact(AlarmManager.RTC_WAKEUP, at, p);
                } catch (SecurityException se) {
                    // no exact-alarm grant: an inexact alarm still fires, just not to the minute
                    am.set(AlarmManager.RTC_WAKEUP, at, p);
                }
                n++;
            }
            return n;
        } catch (Throwable t) {
            return 0;
        }
    }

    /** After a reboot the alarms are gone; the saved schedule is what brings them back. */
    static void rescheduleAll(Context c) {
        try {
            String json = new Store(c).get(KEY);
            if (json != null && json.length() > 2) schedule(c, json);
        } catch (Throwable t) { }
    }

    static int pending(Context c) {
        try {
            JSONArray a = new JSONArray(new Store(c).get(KEY));
            long now = System.currentTimeMillis();
            int n = 0;
            for (int i = 0; i < a.length(); i++) {
                JSONObject o = a.optJSONObject(i);
                if (o != null && o.optLong("at", 0) > now) n++;
            }
            return n;
        } catch (Throwable t) { return 0; }
    }
}
