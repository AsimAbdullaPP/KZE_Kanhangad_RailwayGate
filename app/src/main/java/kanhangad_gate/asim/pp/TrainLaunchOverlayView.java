package kanhangad_gate.asim.pp;

import android.animation.Animator;
import android.animation.AnimatorListenerAdapter;
import android.animation.ValueAnimator;
import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.graphics.Shader;
import android.graphics.Typeface;
import android.util.AttributeSet;
import android.view.View;
import android.view.animation.PathInterpolator;

import androidx.annotation.Nullable;

public class TrainLaunchOverlayView extends View {
    private static final long PASS_DURATION_MS = 1650L;
    private static final long FADE_DURATION_MS = 260L;

    private final Paint bgPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint titlePaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint subtitlePaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint railPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint sleeperPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint bodyPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint stripePaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint windowPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint windshieldPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint wheelPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint rimPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint beamPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint signalPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint speedLinePaint = new Paint(Paint.ANTI_ALIAS_FLAG);

    private final Path locoPath = new Path();
    private final Path windshieldPath = new Path();
    private final Path beamPath = new Path();
    private final RectF rect = new RectF();

    private float progress = 0f;
    private ValueAnimator passAnimator;
    private boolean finished = false;

    public TrainLaunchOverlayView(Context context) {
        super(context);
        init();
    }

    public TrainLaunchOverlayView(Context context, @Nullable AttributeSet attrs) {
        super(context, attrs);
        init();
    }

    public TrainLaunchOverlayView(Context context, @Nullable AttributeSet attrs, int defStyleAttr) {
        super(context, attrs, defStyleAttr);
        init();
    }

    private void init() {
        setClickable(true);
        setFocusable(true);

        titlePaint.setColor(Color.WHITE);
        titlePaint.setTextAlign(Paint.Align.CENTER);
        titlePaint.setTypeface(Typeface.create(Typeface.DEFAULT, Typeface.BOLD));
        titlePaint.setLetterSpacing(0.14f);

        subtitlePaint.setColor(Color.parseColor("#94A3B8"));
        subtitlePaint.setTextAlign(Paint.Align.CENTER);
        subtitlePaint.setLetterSpacing(0.04f);

        railPaint.setColor(Color.parseColor("#64748B"));
        railPaint.setStyle(Paint.Style.FILL);

        sleeperPaint.setColor(Color.parseColor("#334155"));
        sleeperPaint.setStyle(Paint.Style.FILL);

        windowPaint.setColor(Color.parseColor("#BAE6FD"));
        windowPaint.setStyle(Paint.Style.FILL);

        windshieldPaint.setColor(Color.parseColor("#0F172A"));
        windshieldPaint.setStyle(Paint.Style.FILL);

        wheelPaint.setColor(Color.parseColor("#0F172A"));
        wheelPaint.setStyle(Paint.Style.FILL);

        rimPaint.setColor(Color.parseColor("#94A3B8"));
        rimPaint.setStyle(Paint.Style.FILL);

        speedLinePaint.setColor(Color.parseColor("#4093C5FD"));
        speedLinePaint.setStrokeCap(Paint.Cap.ROUND);
        speedLinePaint.setStyle(Paint.Style.STROKE);
    }

    private float dp(float value) {
        return value * getResources().getDisplayMetrics().density;
    }

    @Override
    protected void onSizeChanged(int w, int h, int oldw, int oldh) {
        super.onSizeChanged(w, h, oldw, oldh);
        bgPaint.setShader(new LinearGradient(
                0f, 0f, 0f, h,
                Color.parseColor("#0B1726"),
                Color.parseColor("#142B47"),
                Shader.TileMode.CLAMP
        ));
    }

    public void startAnimation() {
        if (finished) {
            return;
        }
        cancelAnimation();
        setVisibility(View.VISIBLE);
        setAlpha(1f);

        passAnimator = ValueAnimator.ofFloat(0f, 1f);
        passAnimator.setDuration(PASS_DURATION_MS);
        passAnimator.setInterpolator(new PathInterpolator(0.28f, 0.08f, 0.42f, 1f));
        passAnimator.addUpdateListener(anim -> {
            progress = (float) anim.getAnimatedValue();
            invalidate();
        });
        passAnimator.addListener(new AnimatorListenerAdapter() {
            @Override
            public void onAnimationEnd(Animator animation) {
                if (finished) {
                    return;
                }
                finished = true;
                animate()
                        .alpha(0f)
                        .setDuration(FADE_DURATION_MS)
                        .withEndAction(() -> setVisibility(View.GONE))
                        .start();
            }
        });
        passAnimator.start();
    }

    public void cancelAnimation() {
        if (passAnimator != null) {
            passAnimator.removeAllListeners();
            passAnimator.cancel();
            passAnimator = null;
        }
        animate().cancel();
    }

    @Override
    protected void onDetachedFromWindow() {
        cancelAnimation();
        super.onDetachedFromWindow();
    }

    @Override
    protected void onDraw(Canvas canvas) {
        super.onDraw(canvas);
        int w = getWidth();
        int h = getHeight();
        if (w == 0 || h == 0) {
            return;
        }

        // Background gradient
        canvas.drawRect(0f, 0f, w, h, bgPaint);

        float centerY = h * 0.50f;
        float trackY = centerY + dp(28f);

        // Brand header
        titlePaint.setTextSize(dp(34f));
        subtitlePaint.setTextSize(dp(13.5f));
        canvas.drawText("KZE", w / 2f, trackY - dp(76f), titlePaint);
        canvas.drawText("Kanhangad Railway Gate", w / 2f, trackY - dp(54f), subtitlePaint);

        // Subtle glowing horizon ground under rails
        railPaint.setColor(Color.parseColor("#1E3A5F"));
        canvas.drawRect(0f, trackY + dp(6f), w, trackY + dp(10f), railPaint);

        // Sleepers
        float sleeperW = dp(10f);
        float sleeperH = dp(4f);
        float sleeperGap = dp(20f);
        for (float sx = 0f; sx < w + sleeperGap; sx += sleeperGap) {
            canvas.drawRoundRect(sx, trackY + dp(2.5f), sx + sleeperW, trackY + dp(2.5f) + sleeperH, dp(1f), dp(1f), sleeperPaint);
        }

        // Steel rail line
        railPaint.setColor(Color.parseColor("#94A3B8"));
        canvas.drawRect(0f, trackY, w, trackY + dp(2.6f), railPaint);

        // Train dimensions
        float coachW = dp(78f);
        float coachH = dp(32f);
        float locoW = dp(90f);
        float gap = dp(6f);
        int numCoaches = 2;
        float totalTrainW = numCoaches * coachW + locoW + numCoaches * gap;
        float startX = -totalTrainW - dp(30f);
        float endX = w + dp(40f);
        float trainLeft = startX + (endX - startX) * progress;
        float wheelR = dp(5f);
        float bodyBottom = trackY - wheelR * 0.85f;
        float bodyTop = bodyBottom - coachH;

        // Railway crossing signal post on the right side
        float signalX = w * 0.78f;
        float signalTop = trackY - dp(52f);
        boolean trainNearOrPassing = (trainLeft + totalTrainW > signalX - dp(160f)) && (trainLeft < signalX + dp(24f));
        boolean blinkOn = ((int) (progress * 14f)) % 2 == 0;
        drawSignalPost(canvas, signalX, signalTop, trackY, trainNearOrPassing, blinkOn);

        // Motion blur speed lines trailing behind the train
        speedLinePaint.setStrokeWidth(dp(2f));
        for (int i = 0; i < 3; i++) {
            float ly = bodyTop + dp(7f + i * 9f);
            float lineLen = dp(28f + (i % 2) * 18f);
            float lxEnd = trainLeft - dp(8f + i * 6f);
            canvas.drawLine(lxEnd - lineLen, ly, lxEnd, ly, speedLinePaint);
        }

        // Headlight cone ahead of locomotive
        float noseX = trainLeft + totalTrainW;
        float lampY = bodyBottom - dp(9f);
        beamPath.reset();
        beamPath.moveTo(noseX - dp(3f), lampY - dp(3f));
        beamPath.lineTo(noseX + dp(105f), lampY - dp(22f));
        beamPath.lineTo(noseX + dp(105f), trackY + dp(2f));
        beamPath.lineTo(noseX - dp(3f), lampY + dp(4f));
        beamPath.close();
        beamPaint.setShader(new LinearGradient(
                noseX, lampY,
                noseX + dp(105f), lampY,
                Color.parseColor("#66FDE68A"),
                Color.TRANSPARENT,
                Shader.TileMode.CLAMP
        ));
        canvas.drawPath(beamPath, beamPaint);

        // Coaches
        float x = trainLeft;
        for (int i = 0; i < numCoaches; i++) {
            drawCoach(canvas, x, bodyTop, coachW, coachH, trackY, wheelR);
            // Coupler
            signalPaint.setColor(Color.parseColor("#64748B"));
            canvas.drawRect(x + coachW, bodyBottom - dp(9f), x + coachW + gap, bodyBottom - dp(5f), signalPaint);
            x += coachW + gap;
        }

        // Locomotive (tapered aerodynamic nose inspired by Vande Bharat / modern express)
        drawLocomotive(canvas, x, bodyTop, locoW, coachH, trackY, wheelR);
    }

    private void drawCoach(Canvas canvas, float left, float top, float w, float h, float trackY, float wheelR) {
        rect.set(left, top, left + w, top + h);
        bodyPaint.setColor(Color.parseColor("#F1F5F9"));
        canvas.drawRoundRect(rect, dp(4f), dp(4f), bodyPaint);

        // Roof shade
        bodyPaint.setColor(Color.parseColor("#CBD5E1"));
        rect.set(left + dp(2f), top, left + w - dp(2f), top + dp(4f));
        canvas.drawRoundRect(rect, dp(2f), dp(2f), bodyPaint);

        // Blue express stripe
        stripePaint.setColor(Color.parseColor("#1E5B94"));
        canvas.drawRect(left, top + h * 0.62f, left + w, top + h * 0.78f, stripePaint);

        // Windows
        float winW = dp(11f);
        float winH = dp(8.5f);
        float winY = top + dp(8f);
        float winGap = dp(5f);
        for (float wx = left + dp(8f); wx + winW < left + w - dp(6f); wx += winW + winGap) {
            rect.set(wx, winY, wx + winW, winY + winH);
            canvas.drawRoundRect(rect, dp(1.8f), dp(1.8f), windowPaint);
        }

        drawWheel(canvas, left + dp(16f), trackY - wheelR, wheelR);
        drawWheel(canvas, left + w - dp(16f), trackY - wheelR, wheelR);
    }

    private void drawLocomotive(Canvas canvas, float left, float top, float w, float h, float trackY, float wheelR) {
        float right = left + w;
        float bottom = top + h;

        locoPath.reset();
        locoPath.moveTo(left, top + dp(4f));
        locoPath.quadTo(left, top, left + dp(4f), top);
        locoPath.lineTo(right - dp(24f), top);
        locoPath.cubicTo(
                right - dp(8f), top + dp(2f),
                right - dp(2f), top + h * 0.45f,
                right, bottom - dp(5f)
        );
        locoPath.quadTo(right, bottom, right - dp(5f), bottom);
        locoPath.lineTo(left, bottom);
        locoPath.close();

        bodyPaint.setColor(Color.WHITE);
        canvas.drawPath(locoPath, bodyPaint);

        // Accent stripe clipped cleanly to the curved locomotive nose
        canvas.save();
        canvas.clipPath(locoPath);
        stripePaint.setColor(Color.parseColor("#DC2626"));
        canvas.drawRect(left, top + h * 0.62f, right, top + h * 0.78f, stripePaint);
        canvas.restore();

        // Windshield
        windshieldPath.reset();
        windshieldPath.moveTo(right - dp(28f), top + dp(5f));
        windshieldPath.lineTo(right - dp(20f), top + dp(5f));
        windshieldPath.quadTo(right - dp(11f), top + dp(8f), right - dp(8f), top + dp(15f));
        windshieldPath.lineTo(right - dp(28f), top + dp(15f));
        windshieldPath.close();
        canvas.drawPath(windshieldPath, windshieldPaint);

        // Side windows
        rect.set(left + dp(10f), top + dp(8f), left + dp(24f), top + dp(16.5f));
        canvas.drawRoundRect(rect, dp(1.8f), dp(1.8f), windowPaint);
        rect.set(left + dp(30f), top + dp(8f), left + dp(44f), top + dp(16.5f));
        canvas.drawRoundRect(rect, dp(1.8f), dp(1.8f), windowPaint);

        // Bright headlight dot
        signalPaint.setColor(Color.parseColor("#FEF08A"));
        canvas.drawCircle(right - dp(4f), bottom - dp(9f), dp(2.8f), signalPaint);

        drawWheel(canvas, left + dp(18f), trackY - wheelR, wheelR);
        drawWheel(canvas, right - dp(24f), trackY - wheelR, wheelR);
    }

    private void drawWheel(Canvas canvas, float cx, float cy, float r) {
        canvas.drawCircle(cx, cy, r, wheelPaint);
        canvas.drawCircle(cx, cy, r * 0.42f, rimPaint);
    }

    private void drawSignalPost(Canvas canvas, float x, float top, float trackY, boolean warning, boolean blinkOn) {
        // Post
        signalPaint.setColor(Color.parseColor("#475569"));
        canvas.drawRect(x - dp(2f), top, x + dp(2f), trackY, signalPaint);

        // Housing
        rect.set(x - dp(7f), top - dp(2f), x + dp(7f), top + dp(24f));
        signalPaint.setColor(Color.parseColor("#1E293B"));
        canvas.drawRoundRect(rect, dp(5f), dp(5f), signalPaint);

        // Top red lamp (blinks when train approaches/passes)
        signalPaint.setColor(warning && blinkOn ? Color.parseColor("#EF4444") : Color.parseColor("#334155"));
        canvas.drawCircle(x, top + dp(5.5f), dp(3.4f), signalPaint);

        // Bottom green lamp (on once cleared)
        signalPaint.setColor(!warning ? Color.parseColor("#10B981") : Color.parseColor("#334155"));
        canvas.drawCircle(x, top + dp(16.5f), dp(3.4f), signalPaint);
    }
}
