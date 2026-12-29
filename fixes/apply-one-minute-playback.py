#!/usr/bin/env python3
"""Apply the one-minute playback fix to a ReVanced Patches checkout."""
from pathlib import Path
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: apply-one-minute-playback.py <upstream-checkout>")
root = Path(sys.argv[1]).resolve()
if not (root / "gradlew").is_file():
    raise SystemExit(f"Not a ReVanced Patches checkout: {root}")

def replace_once(relative_path, old, new):
    path = root / relative_path
    source = path.read_text(encoding="utf-8")
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"Expected one anchor in {relative_path}; found {count}; anchor={old[:160]!r}")
    path.write_text(source.replace(old, new, 1), encoding="utf-8")

replace_once(
    "extensions/shared/library/src/main/java/app/revanced/extension/shared/spoof/ClientType.java",
    """    /**
     * Internal YT client for an unreleased YT client. May stop working at any time.
     */
    VISIONOS(101,""",
    """    /**
     * YouTube Kids client. Used as a final fallback for made-for-kids videos.
     */
    ANDROID_KIDS(
            18,
            "ANDROID_KIDS",
            "com.google.android.apps.youtube.kids",
            "Google",
            "Pixel 9 Pro Fold",
            "Android",
            "15",
            "35",
            "AP3A.241005.015.A2",
            "7.36.1",
            false,
            false,
            true,
            "Android Kids"
    ),
    /**
     * Internal YT client for an unreleased YT client. May stop working at any time.
     */
    VISIONOS(101,""",
)
replace_once(
    "extensions/shared/library/src/main/java/app/revanced/extension/shared/spoof/SpoofVideoStreamsPatch.java",
    "private static volatile ClientType preferredClient = ClientType.ANDROID_REEL_NO_AUTH;",
    "private static volatile ClientType preferredClient = ClientType.VISIONOS;",
)
replace_once(
    "extensions/shared/library/src/main/java/app/revanced/extension/shared/spoof/requests/PlayerRoutes.java",
    '"?fields=streamingData"',
    '"?fields=playabilityStatus,streamingData"',
)
replace_once(
    "extensions/shared/library/src/main/java/app/revanced/extension/shared/spoof/requests/PlayerRoutes.java",
    """        var connection = Requester.getConnectionFromCompiledRoute(YT_API_URL, route);

        connection.setRequestProperty("Content-Type", "application/json");""",
    """        var connection = Requester.getConnectionFromCompiledRoute(YT_API_URL, route);
        if (connection instanceof javax.net.ssl.HttpsURLConnection httpsConnection) {
            httpsConnection.setSSLSocketFactory(Ipv4PreferredSSLSocketFactory.getInstance());
        }

        connection.setRequestProperty("Content-Type", "application/json");""",
)
replace_once(
    "extensions/shared/library/src/main/java/app/revanced/extension/shared/spoof/requests/StreamingDataRequest.java",
    """            handleConnectionError("Playback error (App is outdated?) " + clientType + ": "
                            + responseCode + " response: " + connection.getResponseMessage(),
                    null, showErrorToasts);""",
    """            String errorBody = "";
            try {
                errorBody = app.revanced.extension.shared.requests.Requester.parseErrorString(connection);
            } catch (IOException ignored) {
                // The HTTP status remains useful even when the server sends no error body.
            }
            final String responseDetails = errorBody;
            Logger.printDebug(() -> "Spoof client " + clientType + " returned HTTP " + responseCode
                    + "; response body: " + responseDetails);
            handleConnectionError("Playback error (App is outdated?) " + clientType + ": "
                            + responseCode + " response: " + connection.getResponseMessage(),
                    null, showErrorToasts);""",
)
replace_once(
    "extensions/youtube/src/main/java/app/revanced/extension/youtube/patches/spoof/SpoofVideoStreamsPatch.java",
    "import static app.revanced.extension.shared.spoof.ClientType.ANDROID_CREATOR;",
    "import static app.revanced.extension.shared.spoof.ClientType.ANDROID_CREATOR;\nimport static app.revanced.extension.shared.spoof.ClientType.ANDROID_KIDS;",
)
replace_once(
    "extensions/youtube/src/main/java/app/revanced/extension/youtube/patches/spoof/SpoofVideoStreamsPatch.java",
    """                ANDROID_CREATOR,
                ANDROID_VR_1_43_32,
                VISIONOS
""",
    """                ANDROID_CREATOR,
                ANDROID_VR_1_43_32,
                VISIONOS,
                ANDROID_KIDS
""",
)
replace_once(
    "extensions/youtube/src/main/java/app/revanced/extension/youtube/settings/Settings.java",
    'new EnumSetting<>("revanced_spoof_video_streams_client_type", ClientType.ANDROID_REEL_NO_AUTH, true, parent(SPOOF_VIDEO_STREAMS))',
    'new EnumSetting<>("revanced_spoof_video_streams_client_type", ClientType.VISIONOS, true, parent(SPOOF_VIDEO_STREAMS))',
)

factory = root / "extensions/shared/library/src/main/java/app/revanced/extension/shared/spoof/requests/Ipv4PreferredSSLSocketFactory.java"
if factory.exists():
    raise SystemExit(f"Refusing to overwrite {factory}")
factory.write_text("""package app.revanced.extension.shared.spoof.requests;

import java.io.IOException;
import java.net.Inet4Address;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.util.ArrayList;
import java.util.List;

import javax.net.ssl.SSLSocket;
import javax.net.ssl.SSLSocketFactory;

/** Prefer IPv4 while retaining the hostname for TLS SNI and certificate checks. */
final class Ipv4PreferredSSLSocketFactory extends SSLSocketFactory {
    private static final int CONNECT_TIMEOUT_MILLISECONDS = 10_000;
    private static final Ipv4PreferredSSLSocketFactory INSTANCE = new Ipv4PreferredSSLSocketFactory();
    private final SSLSocketFactory delegate = (SSLSocketFactory) SSLSocketFactory.getDefault();

    private Ipv4PreferredSSLSocketFactory() {}
    static Ipv4PreferredSSLSocketFactory getInstance() { return INSTANCE; }

    @Override public String[] getDefaultCipherSuites() { return delegate.getDefaultCipherSuites(); }
    @Override public String[] getSupportedCipherSuites() { return delegate.getSupportedCipherSuites(); }
    @Override public Socket createSocket() throws IOException { return delegate.createSocket(); }
    @Override public Socket createSocket(Socket s, String h, int p, boolean a) throws IOException {
        return delegate.createSocket(s, h, p, a);
    }
    @Override public Socket createSocket(String h, int p) throws IOException { return connect(h, p, null, 0); }
    @Override public Socket createSocket(String h, int p, InetAddress l, int lp) throws IOException {
        return connect(h, p, l, lp);
    }
    @Override public Socket createSocket(InetAddress a, int p) throws IOException {
        return connect(a.getHostName(), p, null, 0);
    }
    @Override public Socket createSocket(InetAddress a, int p, InetAddress l, int lp) throws IOException {
        return connect(a.getHostName(), p, l, lp);
    }

    private Socket connect(String host, int port, InetAddress local, int localPort) throws IOException {
        InetAddress[] resolved = InetAddress.getAllByName(host);
        List<InetAddress> ordered = new ArrayList<>(resolved.length);
        for (InetAddress address : resolved) {
            if (address instanceof Inet4Address) ordered.add(0, address);
            else ordered.add(address);
        }
        IOException lastError = null;
        for (InetAddress address : ordered) {
            Socket raw = new Socket();
            try {
                if (local != null) raw.bind(new InetSocketAddress(local, localPort));
                raw.connect(new InetSocketAddress(address, port), CONNECT_TIMEOUT_MILLISECONDS);
                SSLSocket ssl = (SSLSocket) delegate.createSocket(raw, host, port, true);
                // Handshake here so a failed IPv4 route can fall back to IPv6.
                ssl.startHandshake();
                return ssl;
            } catch (IOException | RuntimeException error) {
                lastError = error instanceof IOException ? (IOException) error
                        : new IOException("TLS connection failed for " + host, error);
                try { raw.close(); } catch (IOException ignored) { /* try next address */ }
            }
        }
        if (lastError != null) throw lastError;
        throw new IOException("No IP addresses resolved for " + host);
    }
}
""", encoding="utf-8")


replace_once(
    "extensions/shared/library/src/main/java/app/revanced/extension/shared/spoof/ClientType.java",
    '"RealityDevice14,1"',
    '"RealityDevice17,1"',
)
replace_once(
    "extensions/shared/library/src/main/java/app/revanced/extension/shared/spoof/ClientType.java",
    '"1.3.21O771"',
    '"26.5.23O471"',
)
replace_once(
    "extensions/shared/library/src/main/java/app/revanced/extension/shared/spoof/ClientType.java",
    '"0.1"',
    '"1.02"',
)
replace_once(
    "extensions/shared/library/src/main/java/app/revanced/extension/shared/spoof/ClientType.java",
    '"Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Safari/605.1.15"',
    '"Mozilla/5.0 (Macintosh; Intel Mac OS X 15_7_3) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.0 Safari/605.1.15"',
)



replace_once(
    "extensions/shared/library/src/main/java/app/revanced/extension/shared/spoof/requests/PlayerRoutes.java",
    "static String createInnertubeBody(ClientType clientType, String videoId) {",
    "static String createInnertubeBody(ClientType clientType, String videoId, String visitorId) {",
)
replace_once(
    "extensions/shared/library/src/main/java/app/revanced/extension/shared/spoof/requests/PlayerRoutes.java",
    '            client.put("clientVersion", clientType.clientVersion);',
    '            client.put("clientVersion", clientType.clientVersion);\n            if (visitorId != null && !visitorId.isEmpty()) client.put("visitorData", visitorId);',
)
replace_once(
    "extensions/shared/library/src/main/java/app/revanced/extension/shared/spoof/requests/StreamingDataRequest.java",
    "    private static volatile ClientType lastSpoofedClientType;",
    """    private static volatile ClientType lastSpoofedClientType;
    private static final ThreadLocal<Boolean> visitorIdRefreshRequested =
            ThreadLocal.withInitial(() -> false);""",
)
replace_once(
    "extensions/shared/library/src/main/java/app/revanced/extension/shared/spoof/requests/StreamingDataRequest.java",
    "            String innerTubeBody = PlayerRoutes.createInnertubeBody(clientType, videoId);",
    """            String visitorId = VisitorIdRequester.getVisitorId(clientType);
            if (visitorId != null) connection.setRequestProperty("X-Goog-Visitor-Id", visitorId);
            String innerTubeBody = PlayerRoutes.createInnertubeBody(clientType, videoId, visitorId);""",
)
replace_once(
    "extensions/shared/library/src/main/java/app/revanced/extension/shared/spoof/requests/StreamingDataRequest.java",
    """            var playabilityStatus = playerResponse.getPlayabilityStatus();""",
    """            if (clientType == ClientType.VISIONOS && playerResponse.hasStreamingData()) {
                for (var format : playerResponse.getStreamingData().getAdaptiveFormatsList()) {
                    String streamUrl = format.getUrl();
                    if (streamUrl != null && streamUrl.matches("(?i).*[?&]pcm2=yes(?:&.*)?$")) {
                        Logger.printInfo(() -> "VisionOS visitor ID requires attestation; refreshing visitor ID");
                        VisitorIdRequester.discardVisitorId(clientType);
                        visitorIdRefreshRequested.set(true);
                        return null;
                    }
                }
            }

            var playabilityStatus = playerResponse.getPlayabilityStatus();""",
)
replace_once(
    "extensions/shared/library/src/main/java/app/revanced/extension/shared/spoof/requests/StreamingDataRequest.java",
    """        HttpURLConnection connection = send(clientType, videoId, playerHeaders, showErrorToast);
        if (connection == null) {
            // Network error or the client needs a login. Says nothing about the client itself,
            // so this does not count towards the cooldown.
            Logger.printInfo(() -> "Spoof client skipped (no response): " + clientType);
            return null;
        }

        byte[] playerResponseBuffer = buildPlayerResponseBuffer(clientType, connection);
        if (playerResponseBuffer == null) {
            clientCooldown.recordFailure(clientType, System.currentTimeMillis());
            Logger.printInfo(() -> "Spoof client rejected: " + clientType);
            return null;
        }

        clientCooldown.recordSuccess(clientType);
        lastSpoofedClientType = clientType;
        Logger.printInfo(() -> "Spoof client used: " + clientType
                + " multiAudio: " + clientType.supportsMultiAudioTracks);
        return playerResponseBuffer;""",
    """        for (int attempt = 0; attempt < 3; attempt++) {
            visitorIdRefreshRequested.set(false);
            HttpURLConnection connection = send(clientType, videoId, playerHeaders, showErrorToast);
            if (connection == null) {
                Logger.printInfo(() -> "Spoof client skipped (no response): " + clientType);
                return null;
            }

            byte[] playerResponseBuffer = buildPlayerResponseBuffer(clientType, connection);
            if (playerResponseBuffer != null) {
                clientCooldown.recordSuccess(clientType);
                lastSpoofedClientType = clientType;
                Logger.printInfo(() -> "Spoof client used: " + clientType
                        + " multiAudio: " + clientType.supportsMultiAudioTracks);
                return playerResponseBuffer;
            }

            if (!Boolean.TRUE.equals(visitorIdRefreshRequested.get())) {
                clientCooldown.recordFailure(clientType, System.currentTimeMillis());
                Logger.printInfo(() -> "Spoof client rejected: " + clientType);
                return null;
            }
            final int retryNumber = attempt + 2;
            Logger.printInfo(() -> "Retrying " + clientType + " with a fresh visitor ID, attempt " + retryNumber);
        }
        clientCooldown.recordFailure(clientType, System.currentTimeMillis());
        return null;""",
)
visitor_file = root / "extensions/shared/library/src/main/java/app/revanced/extension/shared/spoof/requests/VisitorIdRequester.java"
if visitor_file.exists():
    raise SystemExit(f"Refusing to overwrite {visitor_file}")
visitor_file.write_text("""package app.revanced.extension.shared.spoof.requests;

import org.json.JSONException;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.nio.charset.StandardCharsets;
import java.util.EnumMap;
import java.util.Map;

import app.revanced.extension.shared.Logger;
import app.revanced.extension.shared.requests.Requester;
import app.revanced.extension.shared.requests.Route;
import app.revanced.extension.shared.spoof.ClientType;

/**
 * Fetches and caches a distinct YouTube visitor ID for each spoof client.
 * A visitor ID rejected by the visionOS attestation experiment is discarded
 * and fetched again before the player response is retried.
 */
final class VisitorIdRequester {
    private static final String API_URL = "https://youtubei.googleapis.com/youtubei/v1/";
    private static final Route.CompiledRoute VISITOR_ID_ROUTE = new Route(
            Route.Method.POST,
            "visitor_id?prettyPrint=false&fields=responseContext.visitorData"
    ).compile();
    private static final Map<ClientType, String> CACHE = new EnumMap<>(ClientType.class);

    private VisitorIdRequester() {}

    static String getVisitorId(ClientType clientType) {
        synchronized (CACHE) {
            String cached = CACHE.get(clientType);
            if (cached != null && !cached.isEmpty()) return cached;
        }
        String fetched = fetch(clientType);
        if (fetched != null && !fetched.isEmpty()) {
            synchronized (CACHE) {
                CACHE.put(clientType, fetched);
            }
            return fetched;
        }
        return null;
    }

    static void discardVisitorId(ClientType clientType) {
        synchronized (CACHE) {
            CACHE.remove(clientType);
        }
    }

    private static String fetch(ClientType clientType) {
        HttpURLConnection connection = null;
        try {
            connection = Requester.getConnectionFromCompiledRoute(API_URL, VISITOR_ID_ROUTE);
            connection.setRequestProperty("Content-Type", "application/json");
            connection.setRequestProperty("User-Agent", clientType.userAgent);
            connection.setRequestProperty("X-YouTube-Client-Name", clientType.clientName);
            connection.setRequestProperty("X-YouTube-Client-Version", clientType.clientVersion);
            connection.setConnectTimeout(5000);
            connection.setReadTimeout(5000);
            connection.setDoOutput(true);

            JSONObject client = new JSONObject();
            client.put("clientName", clientType.clientName);
            client.put("clientVersion", clientType.clientVersion);
            client.put("deviceMake", clientType.deviceMake);
            client.put("deviceModel", clientType.deviceModel);
            client.put("osName", clientType.osName);
            client.put("osVersion", clientType.osVersion);
            if (clientType.androidSdkVersion != null) {
                client.put("androidSdkVersion", clientType.androidSdkVersion);
            }
            client.put("hl", "en");
            client.put("gl", "US");

            JSONObject context = new JSONObject();
            context.put("client", client);
            context.put("request", new JSONObject().put("useSsl", true));
            context.put("user", new JSONObject().put("lockedSafetyMode", false));
            byte[] body = new JSONObject().put("context", context).toString()
                    .getBytes(StandardCharsets.UTF_8);
            connection.setFixedLengthStreamingMode(body.length);
            connection.getOutputStream().write(body);

            if (connection.getResponseCode() != HttpURLConnection.HTTP_OK) {
                Logger.printDebug(() -> "Visitor ID request rejected for " + clientType);
                return null;
            }

            try (InputStream input = connection.getInputStream();
                 ByteArrayOutputStream output = new ByteArrayOutputStream()) {
                byte[] buffer = new byte[4096];
                int count;
                while ((count = input.read(buffer)) != -1) output.write(buffer, 0, count);
                JSONObject response = new JSONObject(output.toString(StandardCharsets.UTF_8.name()));
                return response.getJSONObject("responseContext").optString("visitorData", null);
            }
        } catch (IOException | JSONException | RuntimeException error) {
            Logger.printDebug(() -> "Could not fetch visitor ID for " + clientType + ": " + error.getMessage());
            return null;
        } finally {
            if (connection != null) connection.disconnect();
        }
    }
}
""", encoding="utf-8")

print("Applied visitor-ID retrieval, per-client caching, visionOS pcm2 detection, and up to three fresh-ID retries.")

print("Applied source-aligned playback changes plus per-client visitor-ID retrieval and visionOS attestation-triggered refresh/retry.")
