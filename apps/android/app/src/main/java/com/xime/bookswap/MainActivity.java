package com.xime.bookswap;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.graphics.Bitmap;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.View;
import android.webkit.CookieManager;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.widget.ProgressBar;

import com.google.firebase.FirebaseApp;
import com.google.firebase.messaging.FirebaseMessaging;

/**
 * BookSwap for Android: opens the live BookSwap app full screen.
 * Keeps the sign-in cookie, lets students pick a book photo, and opens
 * outside links (email, GitHub) in the phone's browser.
 */
public class MainActivity extends Activity {

    private static final String APP_URL = "https://bookswap-p04-atuq2z9hmqnqmnc3rvgxzt.streamlit.app/";
    private static final int PICK_FILE = 41;

    private WebView webView;
    private ProgressBar progress;
    private ValueCallback<Uri[]> fileCallback;
    private boolean started = false;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        FrameLayout root = new FrameLayout(this);
        webView = new WebView(this);
        progress = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        progress.setIndeterminate(true);
        root.addView(webView, new FrameLayout.LayoutParams(-1, -1));
        root.addView(progress, new FrameLayout.LayoutParams(-1, 12));
        setContentView(root);

        WebSettings settings = webView.getSettings();
        settings.setJavaScriptEnabled(true);          // Streamlit is a JavaScript app
        settings.setDomStorageEnabled(true);
        settings.setDatabaseEnabled(true);
        settings.setMediaPlaybackRequiresUserGesture(true);
        settings.setUserAgentString(settings.getUserAgentString() + " BookSwapApp/1.0");

        CookieManager cookies = CookieManager.getInstance();   // keeps students signed in
        cookies.setAcceptCookie(true);
        cookies.setAcceptThirdPartyCookies(webView, true);

        webView.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri uri = request.getUrl();
                String host = uri.getHost() == null ? "" : uri.getHost();
                boolean inApp = ("https".equals(uri.getScheme()))
                        && (host.endsWith("streamlit.app") || host.endsWith("streamlit.io"));
                if (inApp) {
                    return false;
                }
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, uri));
                } catch (ActivityNotFoundException ignored) {
                }
                return true;
            }

            @Override
            public void onPageStarted(WebView view, String url, Bitmap favicon) {
                progress.setVisibility(View.VISIBLE);
            }

            @Override
            public void onPageFinished(WebView view, String url) {
                progress.setVisibility(View.GONE);
                CookieManager.getInstance().flush();
            }
        });

        webView.setWebChromeClient(new WebChromeClient() {
            // "Add a photo" on List a book
            @Override
            public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback, FileChooserParams params) {
                if (fileCallback != null) {
                    fileCallback.onReceiveValue(null);
                }
                fileCallback = callback;
                try {
                    startActivityForResult(params.createIntent(), PICK_FILE);
                } catch (ActivityNotFoundException e) {
                    fileCallback = null;
                    return false;
                }
                return true;
            }
        });

        // Notifications: ask once (Android 13+), and set up the "Book requests" channel
        BookSwapMessagingService.createChannel(this);
        if (Build.VERSION.SDK_INT >= 33
                && checkSelfPermission("android.permission.POST_NOTIFICATIONS") != android.content.pm.PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"}, 7);
        }

        if (savedInstanceState != null) {
            webView.restoreState(savedInstanceState);
            started = true;
        } else {
            openBookSwap();
        }
    }

    /** Opens BookSwap with this phone's notification address, so BookSwap knows where to send alerts. */
    private void openBookSwap() {
        String saved = getSharedPreferences("bookswap", MODE_PRIVATE).getString("device_token", null);
        if (FirebaseApp.getApps(this).isEmpty()) {
            start(saved);
            return;
        }
        // Don't keep the student waiting: open after 3 seconds even if Firebase is slow
        new Handler(Looper.getMainLooper()).postDelayed(() -> start(saved), 3000);
        FirebaseMessaging.getInstance().getToken().addOnCompleteListener(task -> {
            String token = task.isSuccessful() ? task.getResult() : saved;
            if (token != null) {
                getSharedPreferences("bookswap", MODE_PRIVATE).edit().putString("device_token", token).apply();
            }
            start(token);
        });
    }

    private void start(String token) {
        if (started) {
            return;
        }
        started = true;
        if (token != null) {
            // Also as a cookie, so BookSwap gets it even if the link loses ?device=
            CookieManager cookies = CookieManager.getInstance();
            cookies.setCookie(APP_URL, "bookswap_device=" + token + "; path=/; max-age=31536000; Secure; SameSite=Lax");
            cookies.flush();
        }
        webView.loadUrl(token == null ? APP_URL : APP_URL + "?device=" + Uri.encode(token));
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        if (requestCode == PICK_FILE && fileCallback != null) {
            fileCallback.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(resultCode, data));
            fileCallback = null;
            return;
        }
        super.onActivityResult(requestCode, resultCode, data);
    }

    @Override
    public void onBackPressed() {
        if (webView.canGoBack()) {
            webView.goBack();
        } else {
            super.onBackPressed();
        }
    }

    @Override
    protected void onSaveInstanceState(Bundle outState) {
        super.onSaveInstanceState(outState);
        webView.saveState(outState);
    }

    @Override
    protected void onPause() {
        super.onPause();
        CookieManager.getInstance().flush();
    }
}
