package com.hesseti.app.test;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertNotNull;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertTrue;

import android.app.AlarmManager;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.ContentResolver;
import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;

import androidx.test.platform.app.InstrumentationRegistry;

import org.json.JSONArray;
import org.json.JSONObject;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.junit.runners.JUnit4;

import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.lang.reflect.Constructor;
import java.lang.reflect.Method;

/** تستات حقيقية على التطبيق نفسه — بتشتغل جوه عمليته عبر reflection. */
@RunWith(JUnit4.class)
public class AppTest {

    private Context ctx() {
        return InstrumentationRegistry.getInstrumentation().getTargetContext();
    }

    @Test
    public void storage_survivesNewInstance() throws Exception {
        Context c = ctx();
        Class<?> storeC = Class.forName("com.hesseti.app.Store");
        Method of = storeC.getDeclaredMethod("of", Context.class);
        of.setAccessible(true);
        Object s1 = of.invoke(null, c);
        Method put = storeC.getDeclaredMethod("put", String.class, String.class);
        put.setAccessible(true);
        Method get = storeC.getDeclaredMethod("get", String.class);
        get.setAccessible(true);

        String key = "__test_persist";
        String value = "طالب اختبار " + System.currentTimeMillis();
        put.invoke(s1, key, value);

        Constructor<?> ctor = storeC.getDeclaredConstructor(Context.class);
        ctor.setAccessible(true);
        Object s2 = ctor.newInstance(c.getApplicationContext());
        Object back = get.invoke(s2, key);

        assertEquals("القيمة المقروءة من الملف المشفّر بعد نسخة جديدة", value, back);
        put.invoke(s1, key, "");
    }

    @Test
    public void reminders_oldAlarmIsCancelled() throws Exception {
        Context c = ctx();
        Class<?> rem = Class.forName("com.hesseti.app.Reminders");
        Method schedule = rem.getDeclaredMethod("schedule", Context.class, String.class);
        schedule.setAccessible(true);

        long soon = System.currentTimeMillis() + 120000L;
        JSONArray one = new JSONArray();
        JSONObject a = new JSONObject();
        a.put("id", 7001);
        a.put("at", soon);
        a.put("title", "تست");
        a.put("body", "تست");
        one.put(a);
        schedule.invoke(null, c, one.toString());

        assertNotNull("التذكير الأول اتسجل", pi(c, 7001));

        JSONArray two = new JSONArray();
        JSONObject b = new JSONObject();
        b.put("id", 7002);
        b.put("at", soon + 60000L);
        b.put("title", "تست ٢");
        b.put("body", "تست ٢");
        two.put(b);
        schedule.invoke(null, c, two.toString());

        assertNull("التذكير القديم اتلغى", pi(c, 7001));
        assertNotNull("التذكير الجديد اتسجل", pi(c, 7002));

        schedule.invoke(null, c, "[]");
    }

    private PendingIntent pi(Context c, int id) {
        Intent i = new Intent();
        i.setClassName(c, "com.hesseti.app.ReminderReceiver");
        i.setAction("com.hesseti.app.REMIND");
        return PendingIntent.getBroadcast(c, id, i,
                PendingIntent.FLAG_NO_CREATE | PendingIntent.FLAG_IMMUTABLE);
    }

    @Test
    public void notification_isShown() throws Exception {
        Context c = ctx();
        if (Build.VERSION.SDK_INT >= 33) {
            try {
                InstrumentationRegistry.getInstrumentation().getUiAutomation()
                        .executeShellCommand("pm grant " + c.getPackageName()
                                + " android.permission.POST_NOTIFICATIONS").close();
                Thread.sleep(300);
            } catch (Throwable ignored) { }
        }
        Class<?> notif = Class.forName("com.hesseti.app.Notif");
        Method show = notif.getDeclaredMethod("show", Context.class, String.class, String.class);
        show.setAccessible(true);
        Object shown = show.invoke(null, c, "حصّتي", "اختبار إشعار " + System.currentTimeMillis());
        Thread.sleep(800);
        NotificationManager nm = (NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE);
        int active = nm.getActiveNotifications().length;
        assertTrue("الإشعار اتعرض (show=" + shown + ", active=" + active + ")",
                Boolean.TRUE.equals(shown) || active > 0);
    }

    @Test
    public void share_uriIsReadable() throws Exception {
        Context c = ctx();
        File dir = new File(c.getCacheDir(), "share");
        assertTrue("مجلد المشاركة", dir.exists() || dir.mkdirs());
        File f = new File(dir, "test-" + System.currentTimeMillis() + ".txt");
        FileOutputStream out = new FileOutputStream(f);
        out.write("hesseti share test".getBytes("UTF-8"));
        out.close();

        Class<?> prov = Class.forName("com.hesseti.app.ShareProvider");
        Method uriFor = prov.getDeclaredMethod("uriFor", File.class);
        uriFor.setAccessible(true);
        Uri uri = (Uri) uriFor.invoke(null, f);
        assertNotNull("الـURI", uri);

        ContentResolver cr = c.getContentResolver();
        InputStream in = cr.openInputStream(uri);
        assertNotNull("المحتوى مفتوح", in);
        byte[] buf = new byte[64];
        int n = in.read(buf);
        in.close();
        assertEquals("محتوى الملف", "hesseti share test", new String(buf, 0, n, "UTF-8"));
        f.delete();
    }
}
