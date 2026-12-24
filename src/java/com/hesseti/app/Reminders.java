package com.hesseti.app;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.os.Build;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.HashSet;
import java.util.Set;

final class Reminders {

    static final String KEY = "reminders.json";
    private static final String ACT = "com.hesseti.app.REMIND";

    private Reminders() { }

    private static PendingIntent pi(Context c, int id) {
        Intent i = new Intent(c, ReminderReceiver.class);
        i.setAction(ACT);

        int flags = PendingIntent.FLAG_UPDATE_CURRENT;
        if (Build.VERSION.SDK_INT >= 23) {
            flags |= PendingIntent.FLAG_IMMUTABLE;
        }

        return PendingIntent.getBroadcast(c, id, i, flags);
    }

    private static JSONArray parse(String json) throws Exception {
        return new JSONArray(json == null ? "[]" : json);
    }

    private static Set<Integer> ids(JSONArray array) throws Exception {
        Set<Integer> result = new HashSet<Integer>();

        for (int i = 0; i < array.length(); i++) {
            JSONObject o = array.optJSONObject(i);
            if (o == null) {
                throw new IllegalArgumentException("Invalid reminder at index " + i);
            }

            int id = o.optInt("id", i + 1);
            long at = o.optLong("at", 0);

            if (id <= 0 || at <= 0 || !result.add(id)) {
                throw new IllegalArgumentException("Invalid or duplicate reminder ID");
            }
        }

        return result;
    }

    private static void cancel(Context c, AlarmManager am, int id) {
        PendingIntent p = pi(c, id);
        am.cancel(p);
        p.cancel();
    }

    private static void scheduleOne(
            Context c,
            AlarmManager am,
            JSONObject o,
            int fallbackId
    ) {
        int id = o.optInt("id", fallbackId);
        long at = o.optLong("at", 0);

        PendingIntent p = pi(c, id);

        if (at <= System.currentTimeMillis()) {
            am.cancel(p);
            return;
        }

        Intent update = new Intent(c, ReminderReceiver.class);
        update.setAction(ACT);
        update.putExtra("id", id);
        update.putExtra("title", o.optString("title", "حصّتي"));
        update.putExtra("body", o.optString("body", ""));

        int flags = PendingIntent.FLAG_UPDATE_CURRENT;
        if (Build.VERSION.SDK_INT >= 23) {
            flags |= PendingIntent.FLAG_IMMUTABLE;
        }

        p = PendingIntent.getBroadcast(c, id, update, flags);

        if (Build.VERSION.SDK_INT >= 31 && !am.canScheduleExactAlarms()) {
            scheduleInexact(am, at, p);
            return;
        }

        try {
            if (Build.VERSION.SDK_INT >= 23) {
                am.setExactAndAllowWhileIdle(
                        AlarmManager.RTC_WAKEUP, at, p
                );
            } else {
                am.setExact(AlarmManager.RTC_WAKEUP, at, p);
            }
        } catch (SecurityException e) {
            scheduleInexact(am, at, p);
        }
    }

    private static void scheduleInexact(
            AlarmManager am,
            long at,
            PendingIntent p
    ) {
        if (Build.VERSION.SDK_INT >= 23) {
            am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, p);
        } else {
            am.set(AlarmManager.RTC_WAKEUP, at, p);
        }
    }

    static synchronized int schedule(Context c, String json) {
        if (c == null) return 0;

        try {
            AlarmManager am = (AlarmManager)
                    c.getSystemService(Context.ALARM_SERVICE);

            if (am == null) return 0;

            String nextJson = json == null ? "[]" : json;

            JSONArray next = parse(nextJson);
            Set<Integer> nextIds = ids(next);

            Store store = Store.of(c);

            String oldJson = store.get(KEY);
            JSONArray old = parse(oldJson);
            Set<Integer> oldIds = ids(old);

            // Persist the new schedule before changing existing alarms.
            store.put(KEY, nextJson);

            // Cancel alarms that belonged to the previous schedule.
            for (Integer id : oldIds) {
                cancel(c, am, id);
            }

            int scheduled = 0;

            for (int i = 0; i < next.length(); i++) {
                JSONObject o = next.optJSONObject(i);
                if (o == null) continue;

                try {
                    scheduleOne(c, am, o, i + 1);

                    if (o.optLong("at", 0) > System.currentTimeMillis()) {
                        scheduled++;
                    }
                } catch (SecurityException e) {
                    // Exact and inexact scheduling both failed.
                } catch (RuntimeException e) {
                    // Keep processing other valid reminders.
                }
            }

            return scheduled;

        } catch (Exception e) {
            android.util.Log.e(
                    "HessetiNotif",
                    "Unable to replace reminder schedule",
                    e
            );
            return 0;
        }
    }

    static void rescheduleAll(Context c) {
        try {
            String json = Store.of(c).get(KEY);

            if (json != null) {
                schedule(c, json);
            }
        } catch (Exception e) {
            android.util.Log.e(
                    "HessetiNotif",
                    "Unable to restore reminders",
                    e
            );
        }
    }

    static int pending(Context c) {
        try {
            JSONArray a = parse(Store.of(c).get(KEY));
            long now = System.currentTimeMillis();
            int n = 0;

            for (int i = 0; i < a.length(); i++) {
                JSONObject o = a.optJSONObject(i);
                if (o == null || o.optLong("at", 0) <= now) {
                    continue;
                }

                int id = o.optInt("id", i + 1);

                int flags = PendingIntent.FLAG_NO_CREATE;
                if (Build.VERSION.SDK_INT >= 23) {
                    flags |= PendingIntent.FLAG_IMMUTABLE;
                }

                Intent intent = new Intent(c, ReminderReceiver.class);
                intent.setAction(ACT);

                PendingIntent p = PendingIntent.getBroadcast(
                        c, id, intent, flags
                );

                if (p != null) {
                    n++;
                }
            }

            return n;

        } catch (Exception e) {
            return 0;
        }
    }
}
