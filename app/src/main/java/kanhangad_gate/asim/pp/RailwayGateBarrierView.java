package kanhangad_gate.asim.pp;

import android.animation.ValueAnimator;
import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.util.AttributeSet;
import android.view.View;
import android.view.animation.DecelerateInterpolator;
import android.view.animation.Interpolator;
import android.view.animation.PathInterpolator;

import androidx.annotation.Nullable;
import androidx.core.content.ContextCompat;

public class RailwayGateBarrierView extends View {
    public static final boolean GATE_OPEN = true;
    public static final boolean GATE_CLOSED = false;

    private static final float ANGLE_OPEN_DEG = -74f;
    private static final float ANGLE_CLOSED_DEG = 0f;
    private static final long TRANSITION_DURATION_MS = 780L;

    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint strokePaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Path armClipPath = new Path();
    private final Path stripePath = new Path();
    private final RectF tempRect = new RectF();

    private final Interpolator openInterpolator = new PathInterpolator(0.4f, 0.0f, 0.2f, 1.0f);
    private final Interpolator closeInterpolator = new DecelerateInterpolator(1.4f);

    private boolean isOpen = true;
    private boolean hasState = false;
    private float currentAngleDeg = ANGLE_OPEN_DEG;
    private ValueAnimator animator;

    private int colorMast;
    private int colorMastHighlight;
    private int colorBase;
    private int colorRail;
    private int colorStripeRed;
    private int colorStripeWhite;
    private int colorPivot;
    private int colorCounterweight;
    private int colorArmBorder;
    private int colorHousing;
    private int colorCrossbuckBg;
    private int colorCrossbuckBorder;
    private int colorOpenSignal;
    private int colorOpenSignalDim;
    private int colorClosedSignal;
    private int colorClosedSignalDim;

    public RailwayGateBarrierView(Context context) {
        super(context);
        init(context);
    }

    public RailwayGateBarrierView(Context context, @Nullable AttributeSet attrs) {
        super(context, attrs);
        init(context);
    }

    public RailwayGateBarrierView(Context context, @Nullable AttributeSet attrs, int defStyleAttr) {
        super(context, attrs, defStyleAttr);
        init(context);
    }

    private void init(Context context) {
        colorMast = ContextCompat.getColor(context, R.color.kze_barrier_mast);
        colorMastHighlight = ContextCompat.getColor(context, R.color.kze_barrier_mast_highlight);
        colorBase = ContextCompat.getColor(context, R.color.kze_barrier_base);
        colorRail = ContextCompat.getColor(context, R.color.kze_barrier_rail);
        colorStripeRed = ContextCompat.getColor(context, R.color.kze_barrier_stripe_red);
        colorStripeWhite = ContextCompat.getColor(context, R.color.kze_barrier_stripe_white);
        colorPivot = ContextCompat.getColor(context, R.color.kze_barrier_pivot);
        colorCounterweight = ContextCompat.getColor(context, R.color.kze_barrier_counterweight);
        colorArmBorder = ContextCompat.getColor(context, R.color.kze_barrier_border);
        colorHousing = ContextCompat.getColor(context, R.color.kze_barrier_housing);
        colorCrossbuckBg = ContextCompat.getColor(context, R.color.kze_crossbuck_bg);
        colorCrossbuckBorder = ContextCompat.getColor(context, R.color.kze_crossbuck_border);
        colorOpenSignal = ContextCompat.getColor(context, R.color.kze_open_signal);
        colorOpenSignalDim = ContextCompat.getColor(context, R.color.kze_open_signal_dim);
        colorClosedSignal = ContextCompat.getColor(context, R.color.kze_closed_signal);
        colorClosedSignalDim = ContextCompat.getColor(context, R.color.kze_closed_signal_dim);

        strokePaint.setStyle(Paint.Style.STROKE);
        strokePaint.setStrokeCap(Paint.Cap.ROUND);
        strokePaint.setStrokeJoin(Paint.Join.ROUND);

        updateContentDescription();
    }

    public void setGateState(boolean open, boolean animate) {
        float targetAngle = open ? ANGLE_OPEN_DEG : ANGLE_CLOSED_DEG;
        boolean stateChanged = !hasState || this.isOpen != open;

        this.isOpen = open;
        this.hasState = true;
        updateContentDescription();

        if (!animate || !stateChanged) {
            cancelAnimator();
            currentAngleDeg = targetAngle;
            invalidate();
            return;
        }

        if (Math.abs(currentAngleDeg - targetAngle) < 0.2f) {
            currentAngleDeg = targetAngle;
            invalidate();
            return;
        }

        cancelAnimator();
        float startAngle = currentAngleDeg;
        float distanceRatio = Math.abs(targetAngle - startAngle) / Math.abs(ANGLE_OPEN_DEG - ANGLE_CLOSED_DEG);
        long duration = Math.max(220L, (long) (TRANSITION_DURATION_MS * Math.min(1f, distanceRatio)));

        animator = ValueAnimator.ofFloat(startAngle, targetAngle);
        animator.setDuration(duration);
        animator.setInterpolator(open ? openInterpolator : closeInterpolator);
        animator.addUpdateListener(animation -> {
            currentAngleDeg = (float) animation.getAnimatedValue();
            invalidate();
        });
        animator.start();
    }

    public boolean isGateOpen() {
        return isOpen;
    }

    public boolean hasAssignedState() {
        return hasState;
    }

    private void cancelAnimator() {
        if (animator != null) {
            animator.cancel();
            animator = null;
        }
    }

    private void updateContentDescription() {
        if (!hasState) {
            setContentDescription("Railway gate barrier");
        } else {
            setContentDescription(isOpen ? "Railway gate barrier predicted open" : "Railway gate barrier predicted closed");
        }
    }

    @Override
    protected void onDetachedFromWindow() {
        cancelAnimator();
        super.onDetachedFromWindow();
    }

    @Override
    protected void onMeasure(int widthMeasureSpec, int heightMeasureSpec) {
        float density = getResources().getDisplayMetrics().density;
        int desiredWidth = (int) (136 * density);
        int desiredHeight = (int) (106 * density);
        setMeasuredDimension(
                resolveSize(desiredWidth, widthMeasureSpec),
                resolveSize(desiredHeight, heightMeasureSpec)
        );
    }

    @Override
    protected void onDraw(Canvas canvas) {
        super.onDraw(canvas);

        int w = getWidth() - getPaddingLeft() - getPaddingRight();
        int h = getHeight() - getPaddingTop() - getPaddingBottom();
        if (w <= 0 || h <= 0) {
            return;
        }

        float scale = Math.min(w / 136f, h / 106f);
        float offsetX = getPaddingLeft() + (w - 136f * scale) * 0.5f;
        float offsetY = getPaddingTop() + (h - 106f * scale) * 0.5f;

        canvas.save();
        canvas.translate(offsetX, offsetY);
        canvas.scale(scale, scale);

        drawGroundAndTrack(canvas);
        drawMast(canvas);
        drawCrossbuck(canvas, 34f, 22f);
        drawBarrierArm(canvas, 34f, 70f);
        drawPivotCap(canvas, 34f, 70f);
        drawSignalHousing(canvas, 17f, 44f);
        drawRestPost(canvas, 121f, 75f);

        canvas.restore();
    }

    private void drawGroundAndTrack(Canvas canvas) {
        paint.setStyle(Paint.Style.FILL);
        paint.setColor(colorRail);
        tempRect.set(6f, 94f, 130f, 98f);
        canvas.drawRoundRect(tempRect, 2f, 2f, paint);

        paint.setColor(colorBase);
        tempRect.set(16f, 89f, 52f, 95f);
        canvas.drawRoundRect(tempRect, 2.5f, 2.5f, paint);

        tempRect.set(113f, 91f, 129f, 95f);
        canvas.drawRoundRect(tempRect, 1.5f, 1.5f, paint);
    }

    private void drawMast(Canvas canvas) {
        paint.setStyle(Paint.Style.FILL);
        paint.setColor(colorMast);
        tempRect.set(29f, 22f, 39f, 90f);
        canvas.drawRoundRect(tempRect, 3f, 3f, paint);

        paint.setColor(colorMastHighlight);
        tempRect.set(31f, 24f, 33.5f, 88f);
        canvas.drawRoundRect(tempRect, 1.2f, 1.2f, paint);

        paint.setColor(colorBase);
        tempRect.set(23f, 86f, 45f, 90f);
        canvas.drawRoundRect(tempRect, 2f, 2f, paint);
    }

    private void drawCrossbuck(Canvas canvas, float cx, float cy) {
        drawCrossbuckBlade(canvas, cx, cy, 38f);
        drawCrossbuckBlade(canvas, cx, cy, -38f);

        paint.setStyle(Paint.Style.FILL);
        paint.setColor(colorMast);
        canvas.drawCircle(cx, cy, 2.6f, paint);
    }

    private void drawCrossbuckBlade(Canvas canvas, float cx, float cy, float degrees) {
        canvas.save();
        canvas.rotate(degrees, cx, cy);
        tempRect.set(cx - 18f, cy - 3.6f, cx + 18f, cy + 3.6f);

        paint.setStyle(Paint.Style.FILL);
        paint.setColor(colorCrossbuckBg);
        canvas.drawRoundRect(tempRect, 2.2f, 2.2f, paint);

        strokePaint.setColor(colorCrossbuckBorder);
        strokePaint.setStrokeWidth(1.5f);
        canvas.drawRoundRect(tempRect, 2.2f, 2.2f, strokePaint);
        canvas.restore();
    }

    private void drawRestPost(Canvas canvas, float cx, float topY) {
        paint.setStyle(Paint.Style.FILL);
        paint.setColor(colorMast);
        tempRect.set(cx - 2.4f, topY, cx + 2.4f, 92f);
        canvas.drawRoundRect(tempRect, 1.5f, 1.5f, paint);

        tempRect.set(cx - 5f, topY - 2f, cx + 5f, topY + 2f);
        canvas.drawRoundRect(tempRect, 1.5f, 1.5f, paint);
    }

    private void drawBarrierArm(Canvas canvas, float pivotX, float pivotY) {
        canvas.save();
        canvas.rotate(currentAngleDeg, pivotX, pivotY);

        paint.setStyle(Paint.Style.FILL);
        paint.setColor(colorCounterweight);
        tempRect.set(pivotX - 18f, pivotY - 4.2f, pivotX, pivotY + 4.2f);
        canvas.drawRoundRect(tempRect, 2.5f, 2.5f, paint);

        tempRect.set(pivotX - 24f, pivotY - 6.5f, pivotX - 15f, pivotY + 6.5f);
        canvas.drawRoundRect(tempRect, 2.5f, 2.5f, paint);

        RectF armRect = new RectF(pivotX - 2f, pivotY - 4.8f, pivotX + 91f, pivotY + 4.8f);
        armClipPath.reset();
        armClipPath.addRoundRect(armRect, 3.2f, 3.2f, Path.Direction.CW);

        canvas.save();
        canvas.clipPath(armClipPath);

        paint.setColor(colorStripeWhite);
        canvas.drawRect(armRect, paint);

        paint.setColor(colorStripeRed);
        float stripeW = 11f;
        float skew = 6f;
        for (float x = armRect.left - skew; x < armRect.right + skew; x += stripeW * 2f) {
            stripePath.reset();
            stripePath.moveTo(x + skew, armRect.top);
            stripePath.lineTo(x + stripeW + skew, armRect.top);
            stripePath.lineTo(x + stripeW, armRect.bottom);
            stripePath.lineTo(x, armRect.bottom);
            stripePath.close();
            canvas.drawPath(stripePath, paint);
        }

        paint.setColor(0x28FFFFFF);
        canvas.drawRect(armRect.left, armRect.top, armRect.right, armRect.top + 2.2f, paint);

        paint.setColor(0x1F000000);
        canvas.drawRect(armRect.left, armRect.bottom - 1.8f, armRect.right, armRect.bottom, paint);

        canvas.restore();

        strokePaint.setColor(colorArmBorder);
        strokePaint.setStrokeWidth(1.1f);
        canvas.drawRoundRect(armRect, 3.2f, 3.2f, strokePaint);

        canvas.restore();
    }

    private void drawPivotCap(Canvas canvas, float cx, float cy) {
        paint.setStyle(Paint.Style.FILL);
        paint.setColor(colorHousing);
        canvas.drawCircle(cx, cy, 8.2f, paint);

        paint.setColor(colorPivot);
        canvas.drawCircle(cx, cy, 4.6f, paint);

        paint.setColor(colorMastHighlight);
        canvas.drawCircle(cx - 1f, cy - 1f, 1.8f, paint);
    }

    private void drawSignalHousing(Canvas canvas, float cx, float topY) {
        paint.setStyle(Paint.Style.FILL);
        paint.setColor(colorHousing);
        tempRect.set(cx - 7.5f, topY, cx + 7.5f, topY + 26f);
        canvas.drawRoundRect(tempRect, 5f, 5f, paint);

        paint.setColor(colorMast);
        canvas.drawRect(cx + 6.5f, topY + 11f, 29f, topY + 15f, paint);

        boolean closedActive = hasState && !isOpen;
        boolean openActive = hasState && isOpen;

        if (closedActive) {
            paint.setColor(0x40EF4444);
            canvas.drawCircle(cx, topY + 7.5f, 6.8f, paint);
        }
        paint.setColor(closedActive ? colorClosedSignal : colorClosedSignalDim);
        canvas.drawCircle(cx, topY + 7.5f, 4.3f, paint);

        if (openActive) {
            paint.setColor(0x4010B981);
            canvas.drawCircle(cx, topY + 18.5f, 6.8f, paint);
        }
        paint.setColor(openActive ? colorOpenSignal : colorOpenSignalDim);
        canvas.drawCircle(cx, topY + 18.5f, 4.3f, paint);
    }
}
