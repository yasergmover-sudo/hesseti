package com.hesseti.app;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

/** 1.3.41: بعد ريستارت الموبايل كل الـalarms بتضيع — الجدول المحفوظ بيرجّعها. */
public class BootReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context c, Intent i) {
        try {
            String a = i.getAction();
            if (Intent.ACTION_BOOT_COMPLETED.equals(a)
                    || Intent.ACTION_MY_PACKAGE_REPLACED.equals(a)
                    || "android.intent.action.QUICKBOOT_POWERON".equals(a)) {
                Notif.ensureChannel(c);
                Reminders.rescheduleAll(c);
            }
        } catch (Throwable t) { }
    }
}
