package com.hesseti.app;

import android.content.ClipData;
import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Rect;
import android.graphics.RectF;
import android.graphics.pdf.PdfDocument;
import android.net.Uri;
import android.os.Handler;
import android.os.Looper;
import android.view.View;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;

import java.io.File;
import java.io.FileOutputStream;

/**
 * 1.3.42: المشاركة الحقيقية — المستند بيتحول ملف (PDF أو صورة) وبعدها يتفتح شيت المشاركة
 * بتاع أندرويد، فالمدرس يختار واتساب أو تلجرام أو درايف أو أي حاجة عنده.
 *
 * قبل كده كان بيبعت نص رسالة لرقم واتساب، والملف نفسه مكانش بيتولد أصلًا.
 *
 * الطريقة: المستند بيتحمّل في WebView مخفي بعرض الشاشة، بيترسم صورة واحدة، والصورة دي
 * بتتقسم على صفحات A4 جوه PDF. مفيش اعتماد على محرك الطباعة بتاع النظام (اللي بيحتاج
 * موافقة المستخدم و«حفظ كـPDF» يدوي) — المشاركة بتحصل بضغطة.
 */
final class Sharer {

    private static final long LOAD_TIMEOUT_MS = 15000L;
    private static final long KEEP_MS = 10L * 60L * 1000L;
    private static final int A4_W = 595;              // بوينت (72 لكل بوصة)
    private static final int A4_H = 842;
    private static final long MAX_BITMAP_BYTES = 100L * 1024L * 1024L;
    /** عرض رسم الـPDF بالـdp — أوسع من الشاشة عشان الصفحة تطلع زي مستند A4 مش زي شاشة موبايل. */
    private static final int PDF_WIDTH_DP = 640;

    static void share(final MainActivity act, final String html, final String base, final boolean asPdf) {
        act.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                new Job(act, html == null ? "" : html,
                        base == null || base.length() == 0 ? "مستند" : base, asPdf).start();
            }
        });
    }

    private static final class Job {

        private final MainActivity act;
        private final String html;
        private final String base;
        private final boolean asPdf;
        private final Handler h = new Handler(Looper.getMainLooper());
        private WebView web;
        private boolean done;

        Job(MainActivity act, String html, String base, boolean asPdf) {
            this.act = act;
            this.html = html;
            this.base = base;
            this.asPdf = asPdf;
        }

        private final Runnable timeout = new Runnable() {
            @Override
            public void run() {
                if (!done) fail("المستند خد وقت طويل — جرّب تاني");
            }
        };

        void start() {
            try {
                web = new WebView(act);
                WebSettings s = web.getSettings();
                s.setJavaScriptEnabled(false);
                s.setAllowFileAccess(true);
                s.setAllowContentAccess(false);
                s.setBlockNetworkLoads(true);
                s.setDomStorageEnabled(false);
                s.setSupportZoom(false);
                s.setBuiltInZoomControls(false);
                s.setDisplayZoomControls(false);
                web.setBackgroundColor(0xFFFFFFFF);
                web.setAlpha(0f);
                web.setEnabled(false);
                web.setFocusable(false);
                web.setVerticalScrollBarEnabled(false);
                web.setHorizontalScrollBarEnabled(false);
                web.setWebViewClient(new WebViewClient() {
                    @Override
                    public void onPageFinished(WebView v, String url) {
                        h.removeCallbacks(timeout);
                        // مهلة قصيرة بعد نهاية التحميل: الخطوط والجداول بتكون خلصت
                        h.postDelayed(new Runnable() {
                            @Override
                            public void run() {
                                render();
                            }
                        }, 180L);
                    }
                });
                float dn = act.getResources().getDisplayMetrics().density;
                act.addOverlay(web, asPdf ? Math.round(PDF_WIDTH_DP * dn) : -1);
                web.loadDataWithBaseURL("file:///android_asset/", html, "text/html", "UTF-8", null);
                h.postDelayed(timeout, LOAD_TIMEOUT_MS);
            } catch (Throwable t) {
                fail("مش عارف أجهّز المستند");
            }
        }

        private void render() {
            if (done) return;
            Bitmap full = capture();
            if (full == null) return;
            if (asPdf) makePdf(full);
            else makePng(full);
        }

        /** بيرسم المستند كله (بارتفاعه الكامل) في صورة واحدة بعرض الشاشة. */
        private Bitmap capture() {
            try {
                int w = web.getWidth();
                if (w <= 0) w = act.getResources().getDisplayMetrics().widthPixels;
                if (w <= 0) {
                    fail("مش عارف أجهّز المستند");
                    return null;
                }
                web.measure(View.MeasureSpec.makeMeasureSpec(w, View.MeasureSpec.EXACTLY),
                        View.MeasureSpec.makeMeasureSpec(0, View.MeasureSpec.UNSPECIFIED));
                int hgt = web.getMeasuredHeight();
                if (hgt <= 0) {
                    fail("مش عارف أجهّز المستند");
                    return null;
                }
                if ((long) w * (long) hgt * 4L > MAX_BITMAP_BYTES) {
                    fail("المستند كبير أوي — جرّب «طباعة / PDF» أو شهر واحد");
                    return null;
                }
                web.layout(0, 0, w, hgt);
                Bitmap bmp = Bitmap.createBitmap(w, hgt, Bitmap.Config.ARGB_8888);
                Canvas c = new Canvas(bmp);
                c.drawColor(0xFFFFFFFF);
                web.draw(c);
                // بنقصّ الفراغ الأبيض اللي تحت (لو القياس زوّد) عشان ما يطلعش صفحة فاضية
                int bottom = contentBottom(bmp);
                if (bottom > 0 && bottom < bmp.getHeight() - 8) {
                    Bitmap cut = Bitmap.createBitmap(bmp, 0, 0, w, bottom + 8);
                    bmp.recycle();
                    return cut;
                }
                return bmp;
            } catch (Throwable t) {
                fail("مش عارف أجهّز المستند");
                return null;
            }
        }

        // ------------------------------------------------------------- PDF

        private void makePdf(Bitmap full) {
            File out = new File(ShareProvider.dir(act), safe(base) + ".pdf");
            PdfDocument doc = null;
            FileOutputStream fos = null;
            try {
                int pw = full.getWidth();
                int pageH = Math.max(1, Math.round(pw * (float) A4_H / (float) A4_W));
                int pages = Math.max(1, (full.getHeight() + pageH - 1) / pageH);
                // نقط القص: بنزوّغها لفوق شوية لحد أقرب سطر فاضي/خط جدول
                // عشان ما نقطعش سطر نص أو صف في نص الصفحة.
                int[] cuts = new int[pages + 1];
                cuts[0] = 0;
                for (int i = 1; i < pages; i++) {
                    int target = Math.min(full.getHeight(), cuts[i - 1] + pageH);
                    cuts[i] = snapCut(full, target, cuts[i - 1] + pageH / 2);
                }
                cuts[pages] = full.getHeight();
                doc = new PdfDocument();
                Paint paint = new Paint(Paint.FILTER_BITMAP_FLAG);
                int pageNo = 0;
                for (int i = 0; i < pages; i++) {
                    int top = cuts[i];
                    int bot = cuts[i + 1];
                    int hgt = bot - top;
                    if (hgt <= 0) continue;
                    PdfDocument.PageInfo info =
                            new PdfDocument.PageInfo.Builder(A4_W, A4_H, ++pageNo).create();
                    PdfDocument.Page page = doc.startPage(info);
                    Rect src = new Rect(0, top, pw, bot);
                    RectF dst = new RectF(0, 0, A4_W, A4_H * (float) hgt / (float) pageH);
                    page.getCanvas().drawBitmap(full, src, dst, paint);
                    doc.finishPage(page);
                }
                fos = new FileOutputStream(out);
                doc.writeTo(fos);
                fos.close();
                fos = null;
                doc.close();
                doc = null;
                full.recycle();
                finish(out, "application/pdf");
            } catch (Throwable t) {
                closeQuietly(fos);
                if (doc != null) try {
                    doc.close();
                } catch (Throwable ignored) {
                }
                out.delete();
                fail("مش عارف أعمل الـPDF");
            }
        }

        // ------------------------------------------------------------ صورة

        private void makePng(Bitmap full) {
            File out = new File(ShareProvider.dir(act), safe(base) + ".png");
            FileOutputStream fos = null;
            try {
                fos = new FileOutputStream(out);
                full.compress(Bitmap.CompressFormat.PNG, 100, fos);
                fos.close();
                fos = null;
                full.recycle();
                finish(out, "image/png");
            } catch (Throwable t) {
                closeQuietly(fos);
                out.delete();
                fail("مش عارف أجهّز الصورة");
            }
        }

        // ------------------------------------------------------- المشاركة

        private void finish(File f, String mime) {
            if (done) return;
            done = true;
            h.removeCallbacks(timeout);
            try {
                Uri u = ShareProvider.uriFor(f);
                Intent send = new Intent(Intent.ACTION_SEND);
                send.setType(mime);
                send.putExtra(Intent.EXTRA_STREAM, u);
                send.putExtra(Intent.EXTRA_SUBJECT, base);
                send.setClipData(ClipData.newRawUri(base, u));
                send.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                Intent chooser = Intent.createChooser(send, "شارك عبر");
                chooser.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                chooser.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                act.startActivity(chooser);
            } catch (Throwable t) {
                fail("مفيش تطبيق يشارك الملف ده");
                return;
            }
            cleanup();
        }

        private void fail(String msg) {
            if (done) return;
            done = true;
            h.removeCallbacks(timeout);
            cleanup();
            try {
                Toast.makeText(act, msg, Toast.LENGTH_SHORT).show();
            } catch (Throwable ignored) {
            }
        }

        private void cleanup() {
            try {
                act.removeOverlay(web);
            } catch (Throwable ignored) {
            }
            try {
                if (web != null) web.destroy();
            } catch (Throwable ignored) {
            }
            web = null;
            prune();
        }

        /** بيمسح ملفات المشاركة القديمة عشان الكاش ما يكبرش. */
        private void prune() {
            try {
                File[] fs = ShareProvider.dir(act).listFiles();
                if (fs == null) return;
                long now = System.currentTimeMillis();
                for (File f : fs) {
                    if (now - f.lastModified() > KEEP_MS) f.delete();
                }
            } catch (Throwable ignored) {
            }
        }
    }

    /**
     * بيرجع أقرب سطر «فاتح» تحت أو عند الهدف — سطر مافيهوش نص ولا هيدر ملون،
     * فالقص عنده مابيقطعش كلام. لو ملقاش، بيرجع الهدف زي ما هو.
     */
    private static int snapCut(Bitmap bmp, int target, int minY) {
        int w = bmp.getWidth();
        int hgt = bmp.getHeight();
        int limit = Math.max(minY, target - 340);
        int[] row = new int[w];
        for (int y = Math.min(target, hgt - 1); y > limit; y--) {
            bmp.getPixels(row, 0, w, 0, y, w, 1);
            boolean light = true;
            for (int x = 0; x < w; x++) {
                int p = row[x];
                int r = (p >> 16) & 0xFF, g = (p >> 8) & 0xFF, b = p & 0xFF;
                if (299 * r + 587 * g + 114 * b < 140000) {
                    light = false;
                    break;
                }
            }
            if (light) return y;
        }
        return target;
    }

    /** آخر سطر فيه أي حاجة غير الأبيض. */
    private static int contentBottom(Bitmap bmp) {
        int w = bmp.getWidth();
        int[] row = new int[w];
        for (int y = bmp.getHeight() - 1; y >= 0; y--) {
            bmp.getPixels(row, 0, w, 0, y, w, 1);
            for (int x = 0; x < w; x++) {
                if ((row[x] & 0x00FFFFFF) != 0x00FFFFFF) return y;
            }
        }
        return 0;
    }

    private static void closeQuietly(java.io.Closeable c) {
        try {
            if (c != null) c.close();
        } catch (Throwable ignored) {
        }
    }

    /** اسم ملف آمن: مفيش فواصل مسار ولا رموز ممنوعة، والعربي بيفضل زي ما هو. */
    static String safe(String s) {
        StringBuilder b = new StringBuilder();
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            if (c == '/' || c == '\\' || c == ':' || c == '*' || c == '?' || c == '"'
                    || c == '<' || c == '>' || c == '|' || c < 0x20) continue;
            b.append(c == ' ' ? '-' : c);
        }
        String r = b.toString().trim();
        while (r.startsWith("-")) r = r.substring(1);
        while (r.endsWith("-") || r.endsWith(".")) r = r.substring(0, r.length() - 1);
        if (r.length() > 60) r = r.substring(0, 60);
        if (r.length() == 0) r = "hesseti";
        return r;
    }
}
