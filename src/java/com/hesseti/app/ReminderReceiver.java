package com.hesseti.app;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

/** 1.3.41: التذكير بيوصل من AlarmManager وبيطلع إشعار، والتطبيق مقفول. */
public class ReminderReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context c, Intent i) {
        try {
            String title = i.getStringExtra("title");
            String body = i.getStringExtra("body");
            if (!Notif.allowed(c)) {
                // بيسيب أثر في اللوج بدل ما يختفي في السكوت: التشخيص بيقرا السطر ده
                android.util.Log.w("HessetiNotif", "REMINDER SKIPPED: POST_NOTIFICATIONS not granted");
                return;
            }
            boolean shown = Notif.show(c, title == null ? "حصّتي" : title, body == null ? "" : body);
            android.util.Log.i("HessetiNotif", "reminder shown=" + shown);
        } catch (Throwable t) { }
    }
}
