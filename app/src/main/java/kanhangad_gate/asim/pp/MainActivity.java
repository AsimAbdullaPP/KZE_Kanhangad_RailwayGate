package kanhangad_gate.asim.pp;

import android.content.Intent;
import android.graphics.Color;
import android.os.Bundle;
import android.text.SpannableString;
import android.text.style.ForegroundColorSpan;
import android.view.Menu;
import android.view.MenuItem;
import android.view.View;
import android.webkit.ValueCallback;
import android.webkit.WebResourceResponse;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.ProgressBar;
import android.widget.TextView;
import android.widget.ViewSwitcher;

import com.chaquo.python.PyObject;
import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;
import com.google.android.gms.ads.AdRequest;
import com.google.android.material.navigation.NavigationView;
import com.google.android.gms.ads.AdSize;
import com.google.android.gms.ads.AdView;
import com.google.android.gms.ads.MobileAds;
import com.google.android.gms.ads.initialization.OnInitializationCompleteListener;
import com.google.android.gms.ads.initialization.InitializationStatus;

import androidx.annotation.NonNull;
import androidx.appcompat.app.ActionBarDrawerToggle;
import androidx.appcompat.app.AppCompatActivity;
import androidx.drawerlayout.widget.DrawerLayout;
import androidx.navigation.NavController;
import androidx.navigation.Navigation;
import androidx.navigation.ui.AppBarConfiguration;
import androidx.navigation.ui.NavigationUI;
import android.util.DisplayMetrics;
import android.view.WindowMetrics;
import android.os.Build;
import android.Manifest;
import android.content.pm.PackageManager;
import androidx.core.app.ActivityCompat;
import androidx.core.content.ContextCompat;

import kanhangad_gate.asim.pp.databinding.ActivityMainBinding;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;
import android.text.Html;
import com.google.android.material.floatingactionbutton.FloatingActionButton;
import android.util.Log;
import com.google.firebase.crashlytics.FirebaseCrashlytics;
import com.google.firebase.FirebaseApp;
import android.widget.Toast;
import android.widget.LinearLayout; // Add this import statement
import android.webkit.WebView;
import android.webkit.WebViewClient;
import java.util.HashMap;
import android.webkit.WebSettings;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceError;
import android.webkit.WebChromeClient;
import android.webkit.ConsoleMessage;
import android.graphics.Bitmap;


public class MainActivity extends AppCompatActivity {
    private AppBarConfiguration mAppBarConfiguration;
    private ActivityMainBinding binding;
    private TextView gateStatusResult;
    private ProgressBar loadingIndicator;
    private AdView mAdView1;
    private AdView mAdView2;
    private static final int REQUEST_CODE = 100;
    private ViewSwitcher viewSwitcher; // Added ViewSwitcher reference
    private List<String> trainNumbers = new ArrayList<>();
    private HashMap<Button, WebView> buttonWebViewMap = new HashMap<>(); // Declare and initialize the map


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
        viewSwitcher = (ViewSwitcher) findViewById(R.id.viewSwitcher);
        setSupportActionBar(binding.appBarMain.toolbar);
        mAdView1 = findViewById(R.id.adView);
        mAdView2 = findViewById(R.id.adView2);
        gateStatusResult = findViewById(R.id.tv_gate_status_result);
        loadingIndicator = findViewById(R.id.loading_indicator);

        // Add these lines after initializing UI components
        Button btnSwitchToSecondary = findViewById(R.id.btn_switch_to_secondary);
        Button btnSwitchToMain = findViewById(R.id.btn_switch_to_main);
        btnSwitchToSecondary.setVisibility(View.GONE);  //hide initially
        btnSwitchToSecondary.setOnClickListener(v -> viewSwitcher.showNext());
        btnSwitchToMain.setOnClickListener(v -> viewSwitcher.showNext());

        // After initializing viewSwitcher
        //populateDynamicButtons(0); // Create buttons

        // Or call when switching layouts:
        btnSwitchToSecondary.setOnClickListener(v -> {
            viewSwitcher.showNext();
            //populateDynamicButtons(trainNumbers.size()); // Refresh buttons when switching
            populateDynamicButtons(trainNumbers);
        });

        Button checkGateStatusButton = findViewById(R.id.btn_check_gate_status);
        checkGateStatusButton.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View view) {
                gateStatusResult.setText("");
                loadingIndicator.setVisibility(View.VISIBLE);
                getGateStatus();
            }
        });

        FloatingActionButton sendEmailButton = findViewById(R.id.fab);
        sendEmailButton.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View view) {
                sendEmail();
            }
        });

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

    }

    // Merged menu handling for both exit and layout switching
    @Override
    public boolean onCreateOptionsMenu(Menu menu) {
        // Inflate both menus
        getMenuInflater().inflate(R.menu.main, menu); // For switch layout

        // Style the exit item
        MenuItem exitItem = menu.findItem(R.id.action_exit);
        SpannableString s = new SpannableString(exitItem.getTitle());
        s.setSpan(new ForegroundColorSpan(Color.RED), 0, s.length(), 0);
        exitItem.setTitle(s);

        return true;
    }

    @Override
    public boolean onOptionsItemSelected(MenuItem item) {
        int id = item.getItemId();

        if (id == R.id.action_exit) {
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

    private void populateDynamicButtons(List<String> trainNumbers) {
        // Get the containers from secondary layout
        LinearLayout manualButtonsContainer = findViewById(R.id.manual_buttons_container); // New container for manual buttons
        LinearLayout buttonsContainer = findViewById(R.id.buttons_container); // Existing container for dynamic buttons
        LinearLayout webViewContainer = findViewById(R.id.webview_container);
        ProgressBar progressBar = findViewById(R.id.progress_bar);

        // Clear existing views
        manualButtonsContainer.removeAllViews();
        buttonsContainer.removeAllViews();
        webViewContainer.removeAllViews();
        buttonWebViewMap.clear();

        // Create the "Manual Check" buttons
        if (!trainNumbers.isEmpty()) {
            // Manual Check 1
            Button manualCheckButton1 = new Button(this);
            manualCheckButton1.setLayoutParams(new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.WRAP_CONTENT,
                    LinearLayout.LayoutParams.WRAP_CONTENT
            ));
            manualCheckButton1.setText("Manual1");
            manualCheckButton1.setPadding(0, 0, 0, 0); // Smaller padding for smaller buttons
            manualCheckButton1.setTextSize(10); // Smaller text size
            manualCheckButton1.setBackgroundResource(R.drawable.btn_manual_style);
            manualButtonsContainer.addView(manualCheckButton1); // Add to manual container

            WebView manualWebView1 = new WebView(this);
            manualWebView1.setLayoutParams(new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.MATCH_PARENT,
                    LinearLayout.LayoutParams.MATCH_PARENT
            ));
            manualWebView1.setWebViewClient(new WebViewClient() {
                @Override
                public void onPageFinished(WebView view, String url) {
                    super.onPageFinished(view, url);
                    progressBar.setVisibility(View.GONE);
                }

                @Override
                public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                    super.onReceivedError(view, request, error);
                }
            });
            manualWebView1.getSettings().setJavaScriptEnabled(true);
            manualWebView1.getSettings().setDomStorageEnabled(true);
            webViewContainer.addView(manualWebView1);

            manualCheckButton1.setOnClickListener(v -> {
                for (int i = 0; i < webViewContainer.getChildCount(); i++) {
                    webViewContainer.getChildAt(i).setVisibility(View.GONE);
                }
                progressBar.setVisibility(View.VISIBLE);
                manualWebView1.setVisibility(View.VISIBLE);
                manualWebView1.loadUrl("https://enquiry.indianrail.gov.in/mntes/");
            });

            // Manual Check 2
            Button manualCheckButton2 = new Button(this);
            manualCheckButton2.setLayoutParams(new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.WRAP_CONTENT,
                    LinearLayout.LayoutParams.WRAP_CONTENT
            ));
            manualCheckButton2.setText("Manual2");
            manualCheckButton2.setPadding(0, 0, 0, 0); // Smaller padding
            manualCheckButton2.setTextSize(10); // Smaller text size
            manualCheckButton2.setBackgroundResource(R.drawable.btn_manual_style);
            manualButtonsContainer.addView(manualCheckButton2); // Add to manual container

            WebView manualWebView2 = new WebView(this);
            manualWebView2.setLayoutParams(new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.MATCH_PARENT,
                    LinearLayout.LayoutParams.MATCH_PARENT
            ));
            manualWebView2.setWebViewClient(new WebViewClient() {
                @Override
                public void onPageFinished(WebView view, String url) {
                    super.onPageFinished(view, url);
                    progressBar.setVisibility(View.GONE);
                }

                @Override
                public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                    super.onReceivedError(view, request, error);
                }
            });
            manualWebView2.getSettings().setJavaScriptEnabled(true);
            manualWebView2.getSettings().setDomStorageEnabled(true);
            webViewContainer.addView(manualWebView2);

            manualCheckButton2.setOnClickListener(v -> {
                for (int i = 0; i < webViewContainer.getChildCount(); i++) {
                    webViewContainer.getChildAt(i).setVisibility(View.GONE);
                }
                progressBar.setVisibility(View.VISIBLE);
                manualWebView2.setVisibility(View.VISIBLE);
                manualWebView2.loadUrl("https://www.redbus.in/railways/train-running-status");
            });

            // manual button 3
            Button manualCheckButton3 = new Button(this);
            manualCheckButton3.setLayoutParams(new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.WRAP_CONTENT,
                    LinearLayout.LayoutParams.WRAP_CONTENT
            ));
            manualCheckButton3.setText("Manual3");
            manualCheckButton3.setPadding(0, 0, 0, 0); // Smaller padding for smaller buttons
            manualCheckButton3.setTextSize(10); // Smaller text size
            manualCheckButton3.setBackgroundResource(R.drawable.btn_manual_style);
            manualButtonsContainer.addView(manualCheckButton3); // Add to manual container

            WebView manualWebView3 = new WebView(this);
            manualWebView3.setLayoutParams(new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.MATCH_PARENT,
                    LinearLayout.LayoutParams.MATCH_PARENT
            ));
            manualWebView3.setWebViewClient(new WebViewClient() {
                @Override
                public void onPageFinished(WebView view, String url) {
                    super.onPageFinished(view, url);
                    progressBar.setVisibility(View.GONE);
                }

                @Override
                public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                    super.onReceivedError(view, request, error);
                }
            });
            manualWebView3.getSettings().setJavaScriptEnabled(true);
            manualWebView3.getSettings().setDomStorageEnabled(true);
            webViewContainer.addView(manualWebView3);

            manualCheckButton3.setOnClickListener(v -> {
                for (int i = 0; i < webViewContainer.getChildCount(); i++) {
                    webViewContainer.getChildAt(i).setVisibility(View.GONE);
                }
                progressBar.setVisibility(View.VISIBLE);
                manualWebView3.setVisibility(View.VISIBLE);
                manualWebView3.loadUrl("https://www.makemytrip.com/railways/liveStatus/");
            });

            // manual 4
            Button manualCheckButton4 = new Button(this);
            manualCheckButton4.setLayoutParams(new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.WRAP_CONTENT,
                    LinearLayout.LayoutParams.WRAP_CONTENT
            ));
            manualCheckButton4.setText("Manual4");
            manualCheckButton4.setPadding(0, 0, 0, 0); // Smaller padding for smaller buttons
            manualCheckButton4.setTextSize(10); // Smaller text size
            manualCheckButton4.setBackgroundResource(R.drawable.btn_manual_style);
            manualButtonsContainer.addView(manualCheckButton4); // Add to manual container

            WebView manualWebView4 = new WebView(this);
            manualWebView4.setLayoutParams(new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.MATCH_PARENT,
                    LinearLayout.LayoutParams.MATCH_PARENT
            ));
            manualWebView4.setWebViewClient(new WebViewClient() {
                @Override
                public void onPageFinished(WebView view, String url) {
                    super.onPageFinished(view, url);
                    progressBar.setVisibility(View.GONE);
                }

                @Override
                public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                    super.onReceivedError(view, request, error);
                }
            });
            manualWebView4.getSettings().setJavaScriptEnabled(true);
            manualWebView4.getSettings().setDomStorageEnabled(true);
            webViewContainer.addView(manualWebView4);

            manualCheckButton4.setOnClickListener(v -> {
                for (int i = 0; i < webViewContainer.getChildCount(); i++) {
                    webViewContainer.getChildAt(i).setVisibility(View.GONE);
                }
                progressBar.setVisibility(View.VISIBLE);
                manualWebView4.setVisibility(View.VISIBLE);
                manualWebView4.loadUrl("https://www.railmitra.com/live-train-running-status/");
            });

        }

        // Iterate through the list and create a button for each train number
        for (String trainNumber : trainNumbers) {
            Button button = new Button(this);
            button.setLayoutParams(new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.WRAP_CONTENT,
                    LinearLayout.LayoutParams.WRAP_CONTENT
            ));
            button.setText(trainNumber);
            button.setPadding(16, 8, 16, 8);
            button.setTextSize(12);
            button.setBackgroundResource(R.drawable.btn_small_style);
            buttonsContainer.addView(button); // Add to dynamic buttons container

            // Create WebView for this button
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
                    view.loadUrl("https://runningstatus.in/status/" + trainNumber);
                }
            });
            webView.getSettings().setJavaScriptEnabled(true);
            webView.getSettings().setDomStorageEnabled(true);
            webView.setVisibility(View.GONE);
            webViewContainer.addView(webView);

            buttonWebViewMap.put(button, webView);

            button.setOnClickListener(v -> {
                for (int i = 0; i < webViewContainer.getChildCount(); i++) {
                    webViewContainer.getChildAt(i).setVisibility(View.GONE);
                }
                progressBar.setVisibility(View.VISIBLE);
                WebView selectedWebView = buttonWebViewMap.get(button);
                if (selectedWebView != null) {
                    selectedWebView.setVisibility(View.VISIBLE);
                    selectedWebView.loadUrl("https://www.goibibo.com/trains/app/trainstatus/results/?train=" + trainNumber);
                }
            });
        }
    }

    // Method to load the banner ad
    private void loadBannerAd() {
        // Create an AdRequest
        if (mAdView1 != null && mAdView2 != null) {  // Check if the AdView is not null
            AdRequest adRequest = new AdRequest.Builder().build();
            mAdView1.loadAd(adRequest);  // Load the ad
            mAdView2.loadAd(adRequest);
        } else {
            Log.e("AdView", "AdView is null. Make sure the view is initialized properly.");
        }
    }

    // New method to send an email
    private void sendEmail() {
        Intent emailIntent = new Intent(Intent.ACTION_SEND);
        emailIntent.setType("message/rfc822");
        //emailIntent.putExtra(Intent.EXTRA_EMAIL, new String[]{"assim019.developer@gmail.com"});
        String feedbackEmail = getString(R.string.feedback_email);
        emailIntent.putExtra(Intent.EXTRA_EMAIL, new String[]{feedbackEmail});
        //emailIntent.putExtra(Intent.EXTRA_SUBJECT, "Subject Here");
        //emailIntent.putExtra(Intent.EXTRA_TEXT, "Email body content here.");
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
                    // Initialize Python instance and get the module
                    Python py = Python.getInstance();
                    PyObject pyObj = py.getModule("main");

                    // Set up output capture to capture the Python script's output
                    OutputCapture capture = new OutputCapture(message -> {
                        runOnUiThread(() -> {
                            if (isValidJson(message.toString())) {
                                renderTable(parseJsonToTable(message.toString()));
                            } else {
                                renderHtml(message.toString());
                            }
                        });
                    });

                    // Get cache directory path
                    String cacheDirPath = getCacheDir().getAbsolutePath();
                    Log.d("CacheDirPath", cacheDirPath);

                    // Capture the output and pass the cache directory to Python script
                    PyObject pyCapture = PyObject.fromJava(capture);
                    pyObj.callAttr("run_application", pyCapture, cacheDirPath);

                    /* // Test crash (Force a crash for testing) - start
                    if (true) {
                        // Log before crash
                        FirebaseCrashlytics.getInstance().log("Before forced crash");

                        // This will be a **non-caught exception** (because it's in a background thread)
                        RuntimeException e = new RuntimeException("Test Crash: This is a forced crash for Firebase Crashlytics.");
                        FirebaseCrashlytics.getInstance().recordException(e);  // Manually record the exception as fatal

                        // Re-throw the exception in the main thread to make it fatal
                        runOnUiThread(new Runnable() {
                            @Override
                            public void run() {
                                throw e;  // Rethrow the exception on the main thread to ensure it's treated as a fatal crash
                            }
                        });
                    }
                    // test crash end */

                    runOnUiThread(() -> {
                        loadingIndicator.setVisibility(View.GONE);
                        // Enable the button if no exception occurs
                        Button btnSwitchToSecondary = findViewById(R.id.btn_switch_to_secondary);
                        btnSwitchToSecondary.setVisibility(View.VISIBLE);
                    });

                    PyObject pyModule = Python.getInstance().getModule("main");
                    PyObject result = pyModule.callAttr("run_application", pyCapture, cacheDirPath);

                    List<PyObject> pyList = result.asList();
                    trainNumbers.clear();
                    //List<String> trainNumbers = new ArrayList<>();

                    for (PyObject obj : pyList) {
                        trainNumbers.add(obj.toString());  // Use obj here
                        Log.d("TrainNumbers", obj.toString());
                    }

                } catch (Exception e) {
                    // Log the exception to Firebase Crashlytics
                    FirebaseCrashlytics.getInstance().recordException(e);
                    FirebaseCrashlytics.getInstance().log("Error occurred while fetching gate status");

                    // Optionally, log more custom data
                    FirebaseCrashlytics.getInstance().setCustomKey("CacheDirPath", getCacheDir().getAbsolutePath());
                    FirebaseCrashlytics.getInstance().setCustomKey("ThreadName", Thread.currentThread().getName());

                    // Also, log to Logcat (optional)
                    Log.e("GateStatusError", "Error occurred in getGateStatus", e);

                    // Ensure UI updates happen on the main thread in case of errors
                    runOnUiThread(() -> {
                        loadingIndicator.setVisibility(View.GONE);
                        // Optionally show an error message to the user
                        Toast.makeText(getApplicationContext(), "Failed to load gate status. Please try again.", Toast.LENGTH_SHORT).show();
                    });
                    // Send unsent reports immediately after the crash
                    //FirebaseCrashlytics.getInstance().sendUnsentReports();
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

        public void flush() {}
    }

    @FunctionalInterface
    public interface OutputHandler {
        void onOutput(Object message);
    }

    private boolean isValidJson(String message) {
        try {
            new JSONObject(message);
            return true;
        } catch (JSONException e1) {
            try {
                new JSONArray(message);
                return true;
            } catch (JSONException e2) {
                return false;
            }
        }
    }

    private List<List<Object>> parseJsonToTable(String jsonString) {
        List<List<Object>> tableData = new ArrayList<>();
        try {
            JSONArray jsonArray = new JSONArray(jsonString);
            for (int i = 0; i < jsonArray.length(); i++) {
                JSONObject jsonObject = jsonArray.getJSONObject(i);
                List<Object> row = new ArrayList<>();
                for (Iterator<String> keys = jsonObject.keys(); keys.hasNext(); ) {
                    String key = keys.next();
                    row.add(jsonObject.get(key));
                }
                tableData.add(row);
            }
        } catch (JSONException e) {
            e.printStackTrace();
        }
        return tableData;
    }

    // Render the table in the TextView
    private void renderTable(List<List<Object>> tableData) {
        StringBuilder tableString = new StringBuilder();

        // Add an empty line before appending the table
        tableString.append("\n");

        // Get the number of columns (header has same number of columns as data)
        int numColumns = tableData.get(0).size();

        // Calculate the maximum length for each column (including header and data rows)
        int[] columnWidths = new int[numColumns];

        // Calculate the max length for each column (header and data rows)
        for (int i = 0; i < numColumns; i++) {
            int maxLength = tableData.get(0).get(i).toString().length(); // Start with the header length
            for (int j = 1; j < tableData.size(); j++) { // Iterate through the data rows
                Object cell = tableData.get(j).get(i);
                if (cell != null) {
                    maxLength = Math.max(maxLength, cell.toString().length()); // Compare with data length
                }
            }
            columnWidths[i] = maxLength; // Store the maximum length for each column
        }

        // Generate the separator line based on the column widths
        StringBuilder separatorLine = new StringBuilder();
        for (int i = 0; i < numColumns; i++) {
            separatorLine.append("+");
            separatorLine.append("-".repeat(columnWidths[i] + 2)); // Add 2 for padding around the cell
        }
        separatorLine.append("+\n");

        // Append the header row with borders
        tableString.append(separatorLine);
        tableString.append("|");
        for (int i = 0; i < numColumns; i++) {
            String header = String.format(" %-"+(columnWidths[i])+"s ", tableData.get(0).get(i).toString());
            tableString.append(header + "|");
        }
        tableString.append("\n");
        tableString.append(separatorLine);

        // Loop through each row and append to the table
        for (int i = 1; i < tableData.size(); i++) { // Skip the header row
            List<Object> row = tableData.get(i);
            tableString.append("|");
            for (int j = 0; j < numColumns; j++) {
                // For each cell in the row, format it to fit the column width
                String cell = String.format(" %-"+(columnWidths[j])+"s ", row.get(j).toString());
                tableString.append(cell + "|");
            }
            tableString.append("\n");
        }
        tableString.append(separatorLine);

        // Append the formatted table to the existing content in the TextView
        runOnUiThread(() -> {
            gateStatusResult.append(tableString.toString());
        });
    }


    // Render HTML content in the TextView instead of WebView
    private void renderHtml(String htmlContent) {
        // Use Html.fromHtml() to display HTML content in the TextView
        runOnUiThread(() -> {
            // Set the TextView to visible and display HTML content
            gateStatusResult.setVisibility(View.VISIBLE);
            gateStatusResult.setText(Html.fromHtml(htmlContent, Html.FROM_HTML_MODE_LEGACY)); // Render HTML in TextView
        });
    }

    // Get the ad size with screen width.
    public AdSize getAdSize() {
        DisplayMetrics displayMetrics = getResources().getDisplayMetrics();
        int adWidthPixels = displayMetrics.widthPixels;

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            // For API 30 (Android 11) and above, use WindowMetrics
            WindowMetrics windowMetrics = this.getWindowManager().getCurrentWindowMetrics();
            adWidthPixels = windowMetrics.getBounds().width();
        } else {
            // For devices below API 30, use DisplayMetrics
            DisplayMetrics metrics = getResources().getDisplayMetrics();  // Renamed to avoid conflict
            adWidthPixels = metrics.widthPixels;
        }

        float density = displayMetrics.density;
        int adWidth = (int) (adWidthPixels / density);
        return AdSize.getCurrentOrientationAnchoredAdaptiveBannerAdSize(this, adWidth);
    }

}