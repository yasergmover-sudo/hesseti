package com.hesseti.app;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.media.AudioAttributes;
import android.os.Build;
import android.provider.Settings;

/**
 * 1.3.41: الإشعارات بقت من أندرويد نفسه.
 *
 * قبل كده الصفحة كانت بتنادي Notification من المتصفح، ودي واجهة مش موجودة في WebView،
 * فمكانش فيه أي إشعار بيطلع. القناة هنا أهمية عالية + صوت + اهتزاز، والإذن بيتطلب من
 * المستخدم في الوقت الصح (أندرويد 13+).
 */
final class Notif {

    static final String CH = "hesseti_reminders_v1";
    static final int REQ = 4711;

    private Notif() { }

    static void ensureChannel(Context c) {
        if (Build.VERSION.SDK_INT < 26) return;
        try {
            NotificationManager nm = (NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE);
            if (nm == null || nm.getNotificationChannel(CH) != null) return;
            NotificationChannel ch = new NotificationChannel(CH, "تذكير الحصص والتحصيل",
                    NotificationManager.IMPORTANCE_HIGH);
            ch.setDescription("تنبيه قبل الحصة وقبل التحصيل");
            ch.enableVibration(true);
            ch.setVibrationPattern(new long[]{0, 250, 150, 250});
            ch.enableLights(true);
            AudioAttributes a = new AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_NOTIFICATION)
                    .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
                    .build();
            ch.setSound(Settings.System.DEFAULT_NOTIFICATION_URI, a);
            nm.createNotificationChannel(ch);
        } catch (Throwable t) { }
    }

    static boolean allowed(Context c) {
        try {
            if (Build.VERSION.SDK_INT >= 33) {
                return c.checkSelfPermission("android.permission.POST_NOTIFICATIONS")
                        == PackageManager.PERMISSION_GRANTED;
            }
        } catch (Throwable t) { }
        return true;
    }

    /** إشعار فوري. لو الإذن مقفول بيرجع false عشان الشاشة تقول للمدرس يفتح الإعدادات. */
    static boolean show(Context c, String title, String body) {
        try {
            ensureChannel(c);
            if (!allowed(c)) return false;
            NotificationManager nm = (NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE);
            if (nm == null) return false;
            Intent i = new Intent(c, MainActivity.class);
            i.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP
                    | Intent.FLAG_ACTIVITY_SINGLE_TOP);
            int flags = PendingIntent.FLAG_UPDATE_CURRENT;
            if (Build.VERSION.SDK_INT >= 23) flags |= PendingIntent.FLAG_IMMUTABLE;
            PendingIntent pi = PendingIntent.getActivity(c, 1, i, flags);
            Notification.Builder b = Build.VERSION.SDK_INT >= 26
                    ? new Notification.Builder(c, CH) : new Notification.Builder(c);
            b.setSmallIcon(R.mipmap.ic_launcher)
                    .setContentTitle(title == null ? "حصّتي" : title)
                    .setContentText(body == null ? "" : body)
                    .setStyle(new Notification.BigTextStyle().bigText(body == null ? "" : body))
                    .setAutoCancel(true)
                    .setContentIntent(pi);
            if (Build.VERSION.SDK_INT < 26) b.setPriority(Notification.PRIORITY_HIGH);
            nm.notify((int) (System.currentTimeMillis() & 0x7fffffff), b.build());
            return true;
        } catch (Throwable t) {
            return false;
        }
    }
}
