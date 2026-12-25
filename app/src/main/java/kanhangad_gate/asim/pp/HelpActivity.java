package kanhangad_gate.asim.pp;

import android.os.Bundle;
import android.util.Log;
import android.view.MenuItem;

import androidx.appcompat.app.AppCompatActivity;

import com.google.android.gms.ads.AdRequest;
import com.google.android.gms.ads.AdView;
import com.google.android.gms.ads.MobileAds;
import com.google.android.gms.ads.initialization.InitializationStatus;
import com.google.android.gms.ads.initialization.OnInitializationCompleteListener;

public class HelpActivity extends AppCompatActivity {
    private AdView mAdView1;
    private AdView mAdView2;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_help);

        if (getSupportActionBar() != null) {
            getSupportActionBar().setTitle(R.string.help_title);
            getSupportActionBar().setDisplayHomeAsUpEnabled(true);
        }

        MobileAds.initialize(this, new OnInitializationCompleteListener() {
            @Override
            public void onInitializationComplete(InitializationStatus initializationStatus) {
                loadBannerAd();
            }
        });

        mAdView1 = findViewById(R.id.adView);
        mAdView2 = findViewById(R.id.adView2);
    }

    @Override
    public boolean onOptionsItemSelected(MenuItem item) {
        if (item.getItemId() == android.R.id.home) {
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

    private void loadBannerAd() {
        if (mAdView1 != null && mAdView2 != null) {
            AdRequest adRequest = new AdRequest.Builder().build();
            mAdView1.loadAd(adRequest);
            mAdView2.loadAd(adRequest);
        } else {
            Log.e("AdView", "AdView is null. Make sure the view is initialized properly.");
        }
    }
}
