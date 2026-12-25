package kanhangad_gate.asim.pp;

import android.os.Bundle;
import android.text.Html;
import android.text.method.LinkMovementMethod;
import android.widget.TextView;
import androidx.appcompat.app.AppCompatActivity;
import com.google.android.gms.ads.AdRequest;
import com.google.android.gms.ads.AdView;
import com.google.android.gms.ads.MobileAds;
import com.google.android.gms.ads.initialization.OnInitializationCompleteListener;
import com.google.android.gms.ads.initialization.InitializationStatus;
import android.util.Log;

public class AboutActivity extends AppCompatActivity {
    private AdView mAdView1;  // Declare the AdView
    private AdView mAdView2;
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_about);

        TextView aboutTextView = findViewById(R.id.tv_about);
        aboutTextView.setText(Html.fromHtml(getString(R.string.about_text), Html.FROM_HTML_MODE_LEGACY));
        aboutTextView.setMovementMethod(LinkMovementMethod.getInstance()); // Enable link clicking if any

        // Initialize the Google Mobile Ads SDK on the main thread
        MobileAds.initialize(this, new OnInitializationCompleteListener() {
            @Override
            public void onInitializationComplete(InitializationStatus initializationStatus) {
                // Initialization complete, you can load ads here
                loadBannerAd();  // Load the banner ad once initialization is complete
            }
        });

        // Initialize AdView
        mAdView1 = findViewById(R.id.adView); // Link to the AdView in the layout
        mAdView2 = findViewById(R.id.adView2);

    }

    @Override
    protected void onResume() {
        super.onResume();

        // Load the banner ad if needed
        loadBannerAd();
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
}
