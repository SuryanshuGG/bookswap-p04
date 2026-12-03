package com.xime.bookswap;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.os.Build;

import com.google.firebase.messaging.FirebaseMessagingService;
import com.google.firebase.messaging.RemoteMessage;

/**
 * Receives BookSwap notifications. When the app is closed, Android shows them by itself;
 * this class shows them while the app is open, and remembers a new phone address.
 */
public class BookSwapMessagingService extends FirebaseMessagingService {

    static final String CHANNEL_ID = "requests";

    static void createChannel(Context context) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            NotificationChannel channel = new NotificationChannel(
                    CHANNEL_ID, "Book requests", NotificationManager.IMPORTANCE_HIGH);
            channel.setDescription("New requests for your books, and answers to your requests");
            context.getSystemService(NotificationManager.class).createNotificationChannel(channel);
        }
    }

    @Override
    public void onNewToken(String token) {
        // Sent to BookSwap the next time the app opens
        getSharedPreferences("bookswap", MODE_PRIVATE).edit().putString("device_token", token).apply();
    }

    @Override
    public void onMessageReceived(RemoteMessage message) {
        RemoteMessage.Notification n = message.getNotification();
        String title = n != null && n.getTitle() != null ? n.getTitle() : message.getData().get("title");
        String body = n != null && n.getBody() != null ? n.getBody() : message.getData().get("body");
        if (title == null && body == null) {
            return;
        }
        createChannel(this);
        Intent open = new Intent(this, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        PendingIntent tap = PendingIntent.getActivity(this, 0, open, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
        Notification.Builder builder = Build.VERSION.SDK_INT >= Build.VERSION_CODES.O
                ? new Notification.Builder(this, CHANNEL_ID)
                : new Notification.Builder(this).setPriority(Notification.PRIORITY_HIGH);
        Notification notification = builder
                .setSmallIcon(R.drawable.ic_stat_book)
                .setColor(getResources().getColor(R.color.brand))
                .setContentTitle(title)
                .setContentText(body)
                .setStyle(new Notification.BigTextStyle().bigText(body))
                .setAutoCancel(true)
                .setContentIntent(tap)
                .build();
        getSystemService(NotificationManager.class).notify((int) System.currentTimeMillis(), notification);
    }
}
