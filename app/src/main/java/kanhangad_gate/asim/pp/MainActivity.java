package kanhangad_gate.asim.pp;

import android.content.Intent;
import android.content.res.ColorStateList;
import android.graphics.Color;
import android.os.Build;
import android.os.Bundle;
import android.text.SpannableString;
import android.text.style.ForegroundColorSpan;
import android.util.DisplayMetrics;
import android.util.Log;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.Menu;
import android.view.MenuItem;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowMetrics;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.TextView;
import android.widget.Toast;
import android.widget.ViewSwitcher;

import androidx.activity.OnBackPressedCallback;
import androidx.annotation.NonNull;
import androidx.appcompat.app.ActionBarDrawerToggle;
import androidx.appcompat.app.AppCompatActivity;
import androidx.core.content.ContextCompat;
import androidx.core.view.GravityCompat;
import androidx.core.view.ViewCompat;
import androidx.drawerlayout.widget.DrawerLayout;
import androidx.navigation.NavController;
import androidx.navigation.Navigation;
import androidx.navigation.ui.AppBarConfiguration;
import androidx.navigation.ui.NavigationUI;
import androidx.recyclerview.widget.LinearLayoutManager;
import androidx.recyclerview.widget.RecyclerView;
import androidx.transition.AutoTransition;
import androidx.transition.TransitionManager;

import com.chaquo.python.PyObject;
import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;
import com.google.android.gms.ads.AdRequest;
import com.google.android.gms.ads.AdSize;
import com.google.android.gms.ads.AdView;
import com.google.android.gms.ads.MobileAds;
import com.google.android.gms.ads.initialization.InitializationStatus;
import com.google.android.gms.ads.initialization.OnInitializationCompleteListener;
import com.google.android.material.button.MaterialButton;
import com.google.android.material.card.MaterialCardView;
import com.google.android.material.floatingactionbutton.FloatingActionButton;
import com.google.android.material.navigation.NavigationView;
import com.google.firebase.FirebaseApp;
import com.google.firebase.crashlytics.FirebaseCrashlytics;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;

import kanhangad_gate.asim.pp.databinding.ActivityMainBinding;

public class MainActivity extends AppCompatActivity {
    private static final int REQUEST_CODE = 100;
    private static final String URL_MANUAL_NTES = "https://enquiry.indianrail.gov.in/mntes/";
    private static final String URL_MANUAL_REDBUS = "https://www.redbus.in/railways/train-running-status";
    private static final String URL_MANUAL_MMT = "https://www.makemytrip.com/railways/liveStatus/";
    private static final String URL_MANUAL_RAILMITRA = "https://www.railmitra.com/live-train-running-status/";
    private static final String URL_TRAIN_PRIMARY_PREFIX = "https://www.goibibo.com/trains/app/trainstatus/results/?train=";
    private static final String URL_TRAIN_FALLBACK_PREFIX = "https://runningstatus.in/status/";

    private AppBarConfiguration mAppBarConfiguration;
    private ActivityMainBinding binding;
    private TextView gateStatusResult;
    private View loadingIndicator;
    private AdView mAdView1;
    private AdView mAdView2;
    private ViewSwitcher viewSwitcher;
    private MaterialButton btnCheckGateStatus;
    private MaterialButton btnSwitchToSecondary;
    private View cardEmptyState;
    private View cardLoadingState;
    private View containerResults;
    private ViewGroup mainContentContainer;
    private View cardUnknownWarning;
    private TextView tvUnknownWarning;
    private TextView tvDisclaimer;
    private View cardNoTrains;
    private View sectionTrainsHeader;
    private TextView tvTrainCount;
    private View cardFallbackMessage;
    private TrainLaunchOverlayView launchOverlay;
    private RecyclerView rvTrains;
    private TrainStatusAdapter trainStatusAdapter;

    private MaterialCardView cardGateKottikulam;
    private TextView tvKottikulamName;
    private View pillKottikulamState;
    private View dotKottikulamState;
    private TextView tvKottikulamBadge;
    private TextView tvKottikulamReason;
    private View rowKottikulamUpdated;
    private TextView tvKottikulamUpdated;
    private RailwayGateBarrierView barrierKottikulam;

    private MaterialCardView cardGateIqbal;
    private TextView tvIqbalName;
    private View pillIqbalState;
    private View dotIqbalState;
    private TextView tvIqbalBadge;
    private TextView tvIqbalReason;
    private View rowIqbalUpdated;
    private TextView tvIqbalUpdated;
    private RailwayGateBarrierView barrierIqbal;

    private MaterialCardView cardGateKushal;
    private TextView tvKushalName;
    private View pillKushalState;
    private View dotKushalState;
    private TextView tvKushalBadge;
    private TextView tvKushalReason;
    private View rowKushalUpdated;
    private TextView tvKushalUpdated;
    private RailwayGateBarrierView barrierKushal;

    private Boolean lastKottikulamOpen = null;
    private Boolean lastIqbalOpen = null;
    private Boolean lastKushalOpen = null;
    private boolean hasCompletedFirstCheck = false;
    private boolean isFetching = false;

    private final List<String> trainNumbers = new ArrayList<>();
    private final List<GateStatusParser.TrainRow> pendingTrainRows = new ArrayList<>();
    private final HashMap<TextView, WebView> buttonWebViewMap = new HashMap<>();
    private final HashMap<String, TextView> trainNumberChipMap = new HashMap<>();
    private final List<TextView> allSpotChips = new ArrayList<>();
    private final List<WebView> activeWebViews = new ArrayList<>();

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        MobileAds.initialize(this, new OnInitializationCompleteListener() {
            @Override
            public void onInitializationComplete(InitializationStatus initializationStatus) {
                FirebaseApp.initializeApp(MainActivity.this);
                FirebaseCrashlytics.getInstance().setCrashlyticsCollectionEnabled(true);
                loadBannerAd();
            }
        });

        if (!Python.isStarted()) {
            Python.start(new AndroidPlatform(this));
        }

        binding = ActivityMainBinding.inflate(getLayoutInflater());
        setContentView(binding.getRoot());
        setSupportActionBar(binding.appBarMain.toolbar);

        launchOverlay = binding.launchOverlay;
        if (savedInstanceState == null && launchOverlay != null) {
            launchOverlay.startAnimation();
        }

        viewSwitcher = findViewById(R.id.viewSwitcher);
        mAdView1 = findViewById(R.id.adView);
        mAdView2 = findViewById(R.id.adView2);
        gateStatusResult = findViewById(R.id.tv_gate_status_result);
        loadingIndicator = findViewById(R.id.loading_indicator);
        btnCheckGateStatus = findViewById(R.id.btn_check_gate_status);
        btnSwitchToSecondary = findViewById(R.id.btn_switch_to_secondary);
        MaterialButton btnSwitchToMain = findViewById(R.id.btn_switch_to_main);

        cardEmptyState = findViewById(R.id.card_empty_state);
        cardLoadingState = findViewById(R.id.card_loading_state);
        containerResults = findViewById(R.id.container_results);
        mainContentContainer = findViewById(R.id.main_content_container);
        cardUnknownWarning = findViewById(R.id.card_unknown_warning);
        tvUnknownWarning = findViewById(R.id.tv_unknown_warning);
        tvDisclaimer = findViewById(R.id.tv_disclaimer);
        cardNoTrains = findViewById(R.id.card_no_trains);
        sectionTrainsHeader = findViewById(R.id.section_trains_header);
        tvTrainCount = findViewById(R.id.tv_train_count);
        cardFallbackMessage = findViewById(R.id.card_fallback_message);

        bindGateViews();

        rvTrains = findViewById(R.id.rv_trains);
        rvTrains.setLayoutManager(new LinearLayoutManager(this));
        trainStatusAdapter = new TrainStatusAdapter(this::openSpotForTrain);
        rvTrains.setAdapter(trainStatusAdapter);

        btnSwitchToSecondary.setVisibility(View.GONE);
        btnSwitchToSecondary.setOnClickListener(v -> showSpotView(null));
        btnSwitchToMain.setOnClickListener(v -> showMainView());

        btnCheckGateStatus.setOnClickListener(v -> {
            if (isFetching) {
                return;
            }
            startStatusCheckUi();
            getGateStatus();
        });

        FloatingActionButton sendEmailButton = findViewById(R.id.fab);
        sendEmailButton.setOnClickListener(v -> sendEmail());

        DrawerLayout drawer = binding.drawerLayout;
        NavigationView navigationView = binding.navView;

        ActionBarDrawerToggle toggle = new ActionBarDrawerToggle(
                this, drawer, binding.appBarMain.toolbar, R.string.nav_open, R.string.nav_close);
        toggle.getDrawerArrowDrawable().setColor(Color.WHITE);
        drawer.addDrawerListener(toggle);
        toggle.syncState();
        binding.appBarMain.toolbar.setNavigationIcon(R.drawable.ic_menu_new);

        mAppBarConfiguration = new AppBarConfiguration.Builder(
                R.id.nav_about, R.id.nav_help, R.id.nav_back)
                .setOpenableLayout(drawer)
                .build();

        navigationView.setNavigationItemSelectedListener(new NavigationView.OnNavigationItemSelectedListener() {
            @Override
            public boolean onNavigationItemSelected(@NonNull MenuItem item) {
                if (item.getItemId() == R.id.nav_about) {
                    startActivity(new Intent(MainActivity.this, AboutActivity.class));
                } else if (item.getItemId() == R.id.nav_help) {
                    startActivity(new Intent(MainActivity.this, HelpActivity.class));
                } else if (item.getItemId() == R.id.nav_back) {
                    finish();
                }
                drawer.closeDrawers();
                return true;
            }
        });

        getOnBackPressedDispatcher().addCallback(this, new OnBackPressedCallback(true) {
            @Override
            public void handleOnBackPressed() {
                if (drawer.isDrawerOpen(GravityCompat.START)) {
                    drawer.closeDrawer(GravityCompat.START);
                } else if (viewSwitcher.getDisplayedChild() == 1) {
                    showMainView();
                } else {
                    setEnabled(false);
                    getOnBackPressedDispatcher().onBackPressed();
                }
            }
        });
    }

    private void bindGateViews() {
        View kottikulamRoot = findViewById(R.id.card_gate_kottikulam);
        cardGateKottikulam = (MaterialCardView) kottikulamRoot;
        tvKottikulamName = kottikulamRoot.findViewById(R.id.tv_gate_name);
        pillKottikulamState = kottikulamRoot.findViewById(R.id.pill_gate_state);
        dotKottikulamState = kottikulamRoot.findViewById(R.id.dot_gate_state);
        tvKottikulamBadge = kottikulamRoot.findViewById(R.id.tv_gate_badge);
        tvKottikulamReason = kottikulamRoot.findViewById(R.id.tv_gate_reason);
        rowKottikulamUpdated = kottikulamRoot.findViewById(R.id.row_gate_updated);
        tvKottikulamUpdated = kottikulamRoot.findViewById(R.id.tv_gate_updated);
        barrierKottikulam = kottikulamRoot.findViewById(R.id.gate_barrier_view);
        tvKottikulamName.setText(R.string.gate_kottikulam);

        View iqbalRoot = findViewById(R.id.card_gate_iqbal);
        cardGateIqbal = (MaterialCardView) iqbalRoot;
        tvIqbalName = iqbalRoot.findViewById(R.id.tv_gate_name);
        pillIqbalState = iqbalRoot.findViewById(R.id.pill_gate_state);
        dotIqbalState = iqbalRoot.findViewById(R.id.dot_gate_state);
        tvIqbalBadge = iqbalRoot.findViewById(R.id.tv_gate_badge);
        tvIqbalReason = iqbalRoot.findViewById(R.id.tv_gate_reason);
        rowIqbalUpdated = iqbalRoot.findViewById(R.id.row_gate_updated);
        tvIqbalUpdated = iqbalRoot.findViewById(R.id.tv_gate_updated);
        barrierIqbal = iqbalRoot.findViewById(R.id.gate_barrier_view);
        tvIqbalName.setText(R.string.gate_iqbal);

        View kushalRoot = findViewById(R.id.card_gate_kushal);
        cardGateKushal = (MaterialCardView) kushalRoot;
        tvKushalName = kushalRoot.findViewById(R.id.tv_gate_name);
        pillKushalState = kushalRoot.findViewById(R.id.pill_gate_state);
        dotKushalState = kushalRoot.findViewById(R.id.dot_gate_state);
        tvKushalBadge = kushalRoot.findViewById(R.id.tv_gate_badge);
        tvKushalReason = kushalRoot.findViewById(R.id.tv_gate_reason);
        rowKushalUpdated = kushalRoot.findViewById(R.id.row_gate_updated);
        tvKushalUpdated = kushalRoot.findViewById(R.id.tv_gate_updated);
        barrierKushal = kushalRoot.findViewById(R.id.gate_barrier_view);
        tvKushalName.setText(R.string.gate_kushal);
    }

    private void startStatusCheckUi() {
        isFetching = true;
        btnCheckGateStatus.setEnabled(false);
        btnCheckGateStatus.setText(R.string.btn_checking);
        gateStatusResult.setText("");
        cardFallbackMessage.setVisibility(View.GONE);
        pendingTrainRows.clear();

        AutoTransition transition = new AutoTransition();
        transition.setDuration(200);
        TransitionManager.beginDelayedTransition(mainContentContainer, transition);

        loadingIndicator.setVisibility(View.VISIBLE);
        cardEmptyState.setVisibility(View.GONE);
        cardLoadingState.setVisibility(View.VISIBLE);
    }

    private void finishStatusCheckUi(boolean success) {
        isFetching = false;
        btnCheckGateStatus.setEnabled(true);
        btnCheckGateStatus.setText(R.string.btn_check_status);
        loadingIndicator.setVisibility(View.GONE);
        cardLoadingState.setVisibility(View.GONE);

        if (success) {
            hasCompletedFirstCheck = true;
            btnSwitchToSecondary.setVisibility(View.VISIBLE);
        } else if (containerResults.getVisibility() != View.VISIBLE
                && cardFallbackMessage.getVisibility() != View.VISIBLE) {
            cardEmptyState.setVisibility(View.VISIBLE);
        }
    }

    private void showSpotView(String trainNumberToSelect) {
        populateDynamicButtons(trainNumbers);
        if (viewSwitcher.getDisplayedChild() != 1) {
            viewSwitcher.setInAnimation(this, R.anim.slide_in_right);
            viewSwitcher.setOutAnimation(this, R.anim.slide_out_left);
            viewSwitcher.setDisplayedChild(1);
        }
        if (trainNumberToSelect != null) {
            TextView chip = trainNumberChipMap.get(trainNumberToSelect);
            if (chip != null) {
                chip.performClick();
            }
        }
    }

    private void showMainView() {
        if (viewSwitcher.getDisplayedChild() != 0) {
            viewSwitcher.setInAnimation(this, R.anim.slide_in_left);
            viewSwitcher.setOutAnimation(this, R.anim.slide_out_right);
            viewSwitcher.setDisplayedChild(0);
        }
    }

    private void openSpotForTrain(String trainNumber) {
        if (!hasCompletedFirstCheck) {
            return;
        }
        showSpotView(trainNumber);
    }

    @Override
    public boolean onCreateOptionsMenu(Menu menu) {
        getMenuInflater().inflate(R.menu.main, menu);
        MenuItem exitItem = menu.findItem(R.id.action_exit);
        if (exitItem != null) {
            SpannableString s = new SpannableString(exitItem.getTitle());
            s.setSpan(new ForegroundColorSpan(ContextCompat.getColor(this, R.color.kze_closed_signal)), 0, s.length(), 0);
            exitItem.setTitle(s);
        }
        return true;
    }

    @Override
    public boolean onOptionsItemSelected(MenuItem item) {
        if (item.getItemId() == R.id.action_exit) {
            finish();
            return true;
        }
        return super.onOptionsItemSelected(item);
    }

    @Override
    protected void onResume() {
        super.onResume();
        loadBannerAd();
    }

    @Override
    protected void onDestroy() {
        if (launchOverlay != null) {
            launchOverlay.cancelAnimation();
        }
        destroyWebViews();
        super.onDestroy();
    }

    private void destroyWebViews() {
        for (WebView webView : activeWebViews) {
            try {
                webView.stopLoading();
                if (webView.getParent() instanceof ViewGroup) {
                    ((ViewGroup) webView.getParent()).removeView(webView);
                }
                webView.destroy();
            } catch (Exception ignored) {
            }
        }
        activeWebViews.clear();
        buttonWebViewMap.clear();
        trainNumberChipMap.clear();
        allSpotChips.clear();
    }

    private void populateDynamicButtons(List<String> trains) {
        LinearLayout manualButtonsContainer = findViewById(R.id.manual_buttons_container);
        LinearLayout buttonsContainer = findViewById(R.id.buttons_container);
        LinearLayout webViewContainer = findViewById(R.id.webview_container);
        ProgressBar progressBar = findViewById(R.id.progress_bar);
        View spotPlaceholder = findViewById(R.id.spot_placeholder);
        TextView tvSpotNoTrains = findViewById(R.id.tv_spot_no_trains);

        destroyWebViews();
        manualButtonsContainer.removeAllViews();
        buttonsContainer.removeAllViews();
        webViewContainer.removeAllViews();
        spotPlaceholder.setVisibility(View.VISIBLE);
        progressBar.setVisibility(View.GONE);

        if (!trains.isEmpty()) {
            addManualSourceChip(manualButtonsContainer, webViewContainer, progressBar, spotPlaceholder,
                    getString(R.string.manual_source_1), URL_MANUAL_NTES);
            addManualSourceChip(manualButtonsContainer, webViewContainer, progressBar, spotPlaceholder,
                    getString(R.string.manual_source_2), URL_MANUAL_REDBUS);
            addManualSourceChip(manualButtonsContainer, webViewContainer, progressBar, spotPlaceholder,
                    getString(R.string.manual_source_3), URL_MANUAL_MMT);
            addManualSourceChip(manualButtonsContainer, webViewContainer, progressBar, spotPlaceholder,
                    getString(R.string.manual_source_4), URL_MANUAL_RAILMITRA);
            tvSpotNoTrains.setVisibility(View.GONE);
        } else {
            tvSpotNoTrains.setVisibility(View.VISIBLE);
        }

        for (String trainNumber : trains) {
            TextView chip = createSpotChip(trainNumber, false);
            buttonsContainer.addView(chip);
            allSpotChips.add(chip);
            trainNumberChipMap.put(trainNumber, chip);

            WebView webView = createConfiguredWebView(progressBar, trainNumber);
            webViewContainer.addView(webView);
            activeWebViews.add(webView);
            buttonWebViewMap.put(chip, webView);

            chip.setOnClickListener(v -> {
                selectSpotChip(chip);
                spotPlaceholder.setVisibility(View.GONE);
                hideAllWebViews(webViewContainer);
                progressBar.setVisibility(View.VISIBLE);
                WebView selectedWebView = buttonWebViewMap.get(chip);
                if (selectedWebView != null) {
                    selectedWebView.setVisibility(View.VISIBLE);
                    selectedWebView.loadUrl(URL_TRAIN_PRIMARY_PREFIX + trainNumber);
                }
            });
        }
    }

    private void addManualSourceChip(
            LinearLayout manualButtonsContainer,
            LinearLayout webViewContainer,
            ProgressBar progressBar,
            View spotPlaceholder,
            String label,
            String url
    ) {
        TextView chip = createSpotChip(label, true);
        manualButtonsContainer.addView(chip);
        allSpotChips.add(chip);

        WebView webView = createConfiguredWebView(progressBar, null);
        webViewContainer.addView(webView);
        activeWebViews.add(webView);

        chip.setOnClickListener(v -> {
            selectSpotChip(chip);
            spotPlaceholder.setVisibility(View.GONE);
            hideAllWebViews(webViewContainer);
            progressBar.setVisibility(View.VISIBLE);
            webView.setVisibility(View.VISIBLE);
            webView.loadUrl(url);
        });
    }

    private TextView createSpotChip(String label, boolean isManualSource) {
        TextView chip = new TextView(this);
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.WRAP_CONTENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
        );
        params.setMargins(0, 0, dp(8), 0);
        chip.setLayoutParams(params);
        chip.setText(label);
        chip.setGravity(Gravity.CENTER);
        chip.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12.5f);
        chip.setPadding(dp(12), dp(7), dp(12), dp(7));
        chip.setBackgroundResource(isManualSource ? R.drawable.bg_chip_manual : R.drawable.bg_chip_train);
        chip.setTextColor(ContextCompat.getColor(
                this,
                isManualSource ? R.color.kze_chip_manual_fg : R.color.kze_chip_fg
        ));
        chip.setTag(isManualSource);
        return chip;
    }

    private void selectSpotChip(TextView selected) {
        for (TextView chip : allSpotChips) {
            boolean isSelected = chip == selected;
            boolean isManual = Boolean.TRUE.equals(chip.getTag());
            chip.setSelected(isSelected);
            int colorRes;
            if (isSelected) {
                colorRes = isManual ? R.color.kze_on_secondary : R.color.kze_chip_selected_fg;
            } else {
                colorRes = isManual ? R.color.kze_chip_manual_fg : R.color.kze_chip_fg;
            }
            chip.setTextColor(ContextCompat.getColor(this, colorRes));
        }
    }

    private WebView createConfiguredWebView(ProgressBar progressBar, String fallbackTrainNumber) {
        WebView webView = new WebView(this);
        webView.setLayoutParams(new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.MATCH_PARENT
        ));
        webView.setWebViewClient(new WebViewClient() {
            @Override
            public void onPageFinished(WebView view, String url) {
                super.onPageFinished(view, url);
                progressBar.setVisibility(View.GONE);
            }

            @Override
            public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                super.onReceivedError(view, request, error);
                if (fallbackTrainNumber != null) {
                    view.loadUrl(URL_TRAIN_FALLBACK_PREFIX + fallbackTrainNumber);
                }
            }
        });
        webView.getSettings().setJavaScriptEnabled(true);
        webView.getSettings().setDomStorageEnabled(true);
        webView.setVisibility(View.GONE);
        return webView;
    }

    private static void hideAllWebViews(LinearLayout webViewContainer) {
        for (int i = 0; i < webViewContainer.getChildCount(); i++) {
            webViewContainer.getChildAt(i).setVisibility(View.GONE);
        }
    }

    private int dp(int value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }

    private void loadBannerAd() {
        if (mAdView1 != null && mAdView2 != null) {
            AdRequest adRequest = new AdRequest.Builder().build();
            mAdView1.loadAd(adRequest);
            mAdView2.loadAd(adRequest);
        } else {
            Log.e("AdView", "AdView is null. Make sure the view is initialized properly.");
        }
    }

    private void sendEmail() {
        Intent emailIntent = new Intent(Intent.ACTION_SEND);
        emailIntent.setType("message/rfc822");
        String feedbackEmail = getString(R.string.feedback_email);
        emailIntent.putExtra(Intent.EXTRA_EMAIL, new String[]{feedbackEmail});
        try {
            startActivity(Intent.createChooser(emailIntent, "Send email..."));
        } catch (android.content.ActivityNotFoundException e) {
            e.printStackTrace();
        }
    }

    @Override
    public boolean onSupportNavigateUp() {
        NavController navController = Navigation.findNavController(this, R.id.nav_host_fragment_content_main);
        return NavigationUI.navigateUp(navController, mAppBarConfiguration) || super.onSupportNavigateUp();
    }

    private void getGateStatus() {
        new Thread(new Runnable() {
            @Override
            public void run() {
                try {
                    Python py = Python.getInstance();
                    PyObject pyObj = py.getModule("main");

                    OutputCapture capture = new OutputCapture(message -> {
                        String text = message == null ? "" : message.toString();
                        runOnUiThread(() -> {
                            if (isFinishing() || isDestroyed()) {
                                return;
                            }
                            if (GateStatusParser.isValidJson(text)) {
                                renderTrainRows(GateStatusParser.parseTrainTable(text));
                            } else {
                                renderHtml(text);
                            }
                        });
                    });

                    String cacheDirPath = getCacheDir().getAbsolutePath();
                    Log.d("CacheDirPath", cacheDirPath);

                    PyObject pyCapture = PyObject.fromJava(capture);
                    // Approved single-call fix: capture return value directly instead of running main.run_application() twice.
                    PyObject result = pyObj.callAttr("run_application", pyCapture, cacheDirPath);

                    List<String> parsedTrainNumbers = new ArrayList<>();
                    if (result != null) {
                        for (PyObject obj : result.asList()) {
                            String number = obj.toString();
                            parsedTrainNumbers.add(number);
                            Log.d("TrainNumbers", number);
                        }
                    }

                    runOnUiThread(() -> {
                        if (isFinishing() || isDestroyed()) {
                            return;
                        }
                        trainNumbers.clear();
                        trainNumbers.addAll(parsedTrainNumbers);
                        trainStatusAdapter.updateSpottableNumbers(trainNumbers);
                        finishStatusCheckUi(true);
                    });

                } catch (Exception e) {
                    FirebaseCrashlytics.getInstance().recordException(e);
                    FirebaseCrashlytics.getInstance().log("Error occurred while fetching gate status");
                    FirebaseCrashlytics.getInstance().setCustomKey("CacheDirPath", getCacheDir().getAbsolutePath());
                    FirebaseCrashlytics.getInstance().setCustomKey("ThreadName", Thread.currentThread().getName());

                    Log.e("GateStatusError", "Error occurred in getGateStatus", e);

                    runOnUiThread(() -> {
                        if (isFinishing() || isDestroyed()) {
                            return;
                        }
                        finishStatusCheckUi(false);
                        Toast.makeText(getApplicationContext(), getString(R.string.label_failed_load), Toast.LENGTH_SHORT).show();
                    });
                }
            }
        }).start();
    }

    public static class OutputCapture {
        private final OutputHandler handler;

        public OutputCapture(OutputHandler handler) {
            this.handler = handler;
        }

        public void write(String message) {
            handler.onOutput(message);
        }

        public void write(int message) {
            handler.onOutput(String.valueOf(message));
        }

        public void write(byte[] message) {
            handler.onOutput(new String(message));
        }

        public void write(byte[] message, int offset, int length) {
            handler.onOutput(new String(message, offset, length));
        }

        public void write(Object message) {
            handler.onOutput(message);
        }

        public void flush() {
        }
    }

    @FunctionalInterface
    public interface OutputHandler {
        void onOutput(Object message);
    }

    private void renderHtml(String htmlContent) {
        GateStatusParser.ParsedStatus parsed = GateStatusParser.parseHtmlStatus(htmlContent);

        if (parsed.parsedSuccessfully) {
            AutoTransition transition = new AutoTransition();
            transition.setDuration(240);
            TransitionManager.beginDelayedTransition(mainContentContainer, transition);

            cardEmptyState.setVisibility(View.GONE);
            containerResults.setVisibility(View.VISIBLE);

            if (parsed.kottikulam != null) {
                cardGateKottikulam.setVisibility(View.VISIBLE);
                boolean animateKottikulam = lastKottikulamOpen != null && lastKottikulamOpen != parsed.kottikulam.isOpen;
                applyGateCard(
                        cardGateKottikulam,
                        pillKottikulamState,
                        dotKottikulamState,
                        tvKottikulamBadge,
                        tvKottikulamReason,
                        rowKottikulamUpdated,
                        tvKottikulamUpdated,
                        barrierKottikulam,
                        parsed.kottikulam,
                        animateKottikulam
                );
                lastKottikulamOpen = parsed.kottikulam.isOpen;
            } else {
                cardGateKottikulam.setVisibility(View.GONE);
            }

            boolean animateIqbal = lastIqbalOpen != null && lastIqbalOpen != parsed.iqbal.isOpen;
            boolean animateKushal = lastKushalOpen != null && lastKushalOpen != parsed.kushalnagar.isOpen;

            applyGateCard(
                    cardGateIqbal,
                    pillIqbalState,
                    dotIqbalState,
                    tvIqbalBadge,
                    tvIqbalReason,
                    rowIqbalUpdated,
                    tvIqbalUpdated,
                    barrierIqbal,
                    parsed.iqbal,
                    animateIqbal
            );
            applyGateCard(
                    cardGateKushal,
                    pillKushalState,
                    dotKushalState,
                    tvKushalBadge,
                    tvKushalReason,
                    rowKushalUpdated,
                    tvKushalUpdated,
                    barrierKushal,
                    parsed.kushalnagar,
                    animateKushal
            );

            lastIqbalOpen = parsed.iqbal.isOpen;
            lastKushalOpen = parsed.kushalnagar.isOpen;

            if (parsed.hasUnknownTrain) {
                cardUnknownWarning.setVisibility(View.VISIBLE);
                tvUnknownWarning.setText(R.string.status_unknown_default);
            } else {
                cardUnknownWarning.setVisibility(View.GONE);
            }

            if (!parsed.disclaimer.isEmpty()) {
                tvDisclaimer.setText(parsed.disclaimer);
            } else {
                tvDisclaimer.setText(R.string.status_disclaimer_default);
            }

            if (parsed.noTrainsWindow) {
                cardNoTrains.setVisibility(View.VISIBLE);
                sectionTrainsHeader.setVisibility(View.GONE);
                rvTrains.setVisibility(View.GONE);
                trainStatusAdapter.submitData(new ArrayList<>(), trainNumbers);
            } else {
                cardNoTrains.setVisibility(View.GONE);
            }
        } else if (!parsed.fallbackText.isEmpty()) {
            cardFallbackMessage.setVisibility(View.VISIBLE);
            CharSequence existing = gateStatusResult.getText();
            if (existing == null || existing.length() == 0) {
                gateStatusResult.setText(parsed.fallbackText);
            } else {
                gateStatusResult.append("\n" + parsed.fallbackText);
            }
        }
    }

    private void renderTrainRows(List<GateStatusParser.TrainRow> rows) {
        if (rows == null || rows.isEmpty()) {
            sectionTrainsHeader.setVisibility(View.GONE);
            rvTrains.setVisibility(View.GONE);
            return;
        }
        pendingTrainRows.clear();
        pendingTrainRows.addAll(rows);

        AutoTransition transition = new AutoTransition();
        transition.setDuration(220);
        TransitionManager.beginDelayedTransition(mainContentContainer, transition);

        cardNoTrains.setVisibility(View.GONE);
        sectionTrainsHeader.setVisibility(View.VISIBLE);
        tvTrainCount.setText(String.valueOf(rows.size()));
        rvTrains.setVisibility(View.VISIBLE);
        trainStatusAdapter.submitData(pendingTrainRows, trainNumbers);
    }

    private void applyGateCard(
            MaterialCardView card,
            View pill,
            View dot,
            TextView badge,
            TextView reason,
            View updatedRow,
            TextView updated,
            RailwayGateBarrierView barrier,
            GateStatusParser.GatePrediction prediction,
            boolean animateBarrier
    ) {
        boolean isOpen = prediction.isOpen;
        int strokeColor = ContextCompat.getColor(this, isOpen ? R.color.kze_open_stroke : R.color.kze_closed_stroke);
        int fgColor = ContextCompat.getColor(this, isOpen ? R.color.kze_open_fg : R.color.kze_closed_fg);
        int dotColor = ContextCompat.getColor(this, isOpen ? R.color.kze_open_signal : R.color.kze_closed_signal);

        card.setStrokeColor(strokeColor);
        pill.setBackgroundResource(isOpen ? R.drawable.bg_pill_open : R.drawable.bg_pill_closed);
        ViewCompat.setBackgroundTintList(dot, ColorStateList.valueOf(dotColor));
        badge.setText(isOpen ? R.string.status_predicted_open : R.string.status_predicted_closed);
        badge.setTextColor(fgColor);

        reason.setText(prediction.reason.isEmpty() ? "—" : prediction.reason);

        if (prediction.statusAsOf.isEmpty()) {
            updatedRow.setVisibility(View.GONE);
        } else {
            updatedRow.setVisibility(View.VISIBLE);
            updated.setText(prediction.statusAsOf);
        }

        barrier.setGateState(isOpen, animateBarrier);
    }

    public AdSize getAdSize() {
        DisplayMetrics displayMetrics = getResources().getDisplayMetrics();
        int adWidthPixels = displayMetrics.widthPixels;

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            WindowMetrics windowMetrics = this.getWindowManager().getCurrentWindowMetrics();
            adWidthPixels = windowMetrics.getBounds().width();
        } else {
            DisplayMetrics metrics = getResources().getDisplayMetrics();
            adWidthPixels = metrics.widthPixels;
        }

        float density = displayMetrics.density;
        int adWidth = (int) (adWidthPixels / density);
        return AdSize.getCurrentOrientationAnchoredAdaptiveBannerAdSize(this, adWidth);
    }
}
