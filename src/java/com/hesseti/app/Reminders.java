package com.hesseti.app;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.os.Build;

import org.json.JSONArray;
import org.json.JSONObject;

/** Schedules reminders with AlarmManager and keeps the list so it can be restored after a reboot. */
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

    private static void set(AlarmManager am, long at, PendingIntent p) {
        try {
            if (Build.VERSION.SDK_INT >= 23) am.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, p);
            else am.setExact(AlarmManager.RTC_WAKEUP, at, p);
        } catch (SecurityException se) {
            if (Build.VERSION.SDK_INT >= 23) am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, p);
            else am.set(AlarmManager.RTC_WAKEUP, at, p);
        }
    }

    private static void cancelSaved(Context c, AlarmManager am) {
        try {
            String old = Store.of(c).get(KEY);
            if (old == null) return;
            JSONArray a = new JSONArray(old);
            for (int i = 0; i < a.length(); i++) {
                JSONObject o = a.optJSONObject(i);
                if (o == null) continue;
                PendingIntent p = pi(c, o.optInt("id", i + 1), "", "");
                am.cancel(p);
                p.cancel();
            }
        } catch (Throwable t) { }
    }

    /** Cancels what was scheduled before and schedules everything in `json` that is still ahead. */
    static synchronized int schedule(Context c, String json) {
        try {
            AlarmManager am = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE);
            if (am == null) return 0;
            String body = json == null ? "[]" : json;
            JSONArray a = new JSONArray(body);
            cancelSaved(c, am);
            Store.of(c).put(KEY, body);
            long now = System.currentTimeMillis();
            int n = 0;
            for (int i = 0; i < a.length(); i++) {
                JSONObject o = a.optJSONObject(i);
                if (o == null) continue;
                int id = o.optInt("id", i + 1);
                long at = o.optLong("at", 0);
                if (at <= now) continue;
                set(am, at, pi(c, id, o.optString("title", "حصّتي"), o.optString("body", "")));
                n++;
            }
            return n;
        } catch (Throwable t) {
            return 0;
        }
    }

    /** A single alarm that is not part of the saved schedule. */
    static boolean scheduleOnce(Context c, int id, long at, String title, String body) {
        try {
            AlarmManager am = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE);
            if (am == null) return false;
            set(am, at, pi(c, id, title, body));
            return true;
        } catch (Throwable t) {
            return false;
        }
    }

    /** After a reboot the alarms are gone; the saved schedule is what brings them back. */
    static void rescheduleAll(Context c) {
        try {
            String json = Store.of(c).get(KEY);
            if (json != null && json.length() > 2) schedule(c, json);
        } catch (Throwable t) { }
    }

    static int pending(Context c) {
        try {
            JSONArray a = new JSONArray(Store.of(c).get(KEY));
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
