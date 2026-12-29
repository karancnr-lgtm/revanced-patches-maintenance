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
        raise SystemExit(f"Expected one anchor in {relative_path}; found {count}")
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
    '"Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15) AppleWebKit/605.1.15) Version/18.0 Safari/605.1.15"',
    '"Mozilla/5.0 (Macintosh; Intel Mac OS X 15_7_3) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.0 Safari/605.1.15"',
)

replace_once(
    "extensions/shared/library/src/main/java/app/revanced/extension/shared/spoof/requests/PlayerRoutes.java",
    "static String createInnertubeBody(ClientType clientType, String videoId) {",
    "static String createInnertubeBody(ClientType clientType, String videoId, String visitorId) {",
)
replace_once(
    "extensions/shared/library/src/main/java/app/revanced/extension/shared/spoof/requests/PlayerRoutes.java",
    'client.put("clientVersion", clientType.clientVersion);',
    'client.put("clientVersion", clientType.clientVersion);\n            if (visitorId != null && !visitorId.isEmpty()) client.put("visitorData", visitorId);',
)
replace_once(
    "extensions/shared/library/src/main/java/app/revanced/extension/shared/spoof/requests/PlayerRoutes.java",
    "static HttpURLConnection getPlayerResponseConnectionFromRoute(Route.CompiledRoute route, ClientType clientType) throws IOException {",
    "static HttpURLConnection getPlayerResponseConnectionFromRoute(Route.CompiledRoute route, ClientType clientType, String visitorId) throws IOException {",
)
replace_once(
    "extensions/shared/library/src/main/java/app/revanced/extension/shared/spoof/requests/PlayerRoutes.java",
    'connection.setRequestProperty("X-YouTube-Client-Version", clientType.clientVersion);',
    'connection.setRequestProperty("X-YouTube-Client-Version", clientType.clientVersion);\n        if (visitorId != null && !visitorId.isEmpty()) connection.setRequestProperty("X-Goog-Visitor-Id", visitorId);',
)
replace_once(
    "extensions/shared/library/src/main/java/app/revanced/extension/shared/spoof/requests/StreamingDataRequest.java",
    "import java.io.IOException;",
    "import android.net.Uri;\n\nimport java.io.IOException;",
)
replace_once(
    "extensions/shared/library/src/main/java/app/revanced/extension/shared/spoof/requests/StreamingDataRequest.java",
    "import app.revanced.extension.shared.innertube.PlayerResponseOuterClass.StreamingData;",
    "import app.revanced.extension.shared.innertube.PlayerResponseOuterClass.StreamingData;\nimport app.revanced.extension.shared.innertube.PlayerResponseOuterClass.Format;",
)
replace_once(
    "extensions/shared/library/src/main/java/app/revanced/extension/shared/spoof/requests/StreamingDataRequest.java",
    "    private static volatile ClientType lastSpoofedClientType;",
    """    private static volatile ClientType lastSpoofedClientType;

    // A response with pcm2=yes is signed for an attestation experiment that this spoof client
    // cannot complete. Discard its visitor ID and fetch again with a fresh visionOS visitor ID.
    private static final ThreadLocal<Boolean> newVisitorIdOnThread = ThreadLocal.withInitial(() -> false);
    private static final int VISITOR_ID_ATTEMPTS = 3;""",
)
replace_once(
    "extensions/shared/library/src/main/java/app/revanced/extension/shared/spoof/requests/StreamingDataRequest.java",
    """            HttpURLConnection connection = PlayerRoutes.getPlayerResponseConnectionFromRoute(route, clientType);""",
    """            String visitorId = clientType == ClientType.VISIONOS
                    ? VisitorIdRequester.getVisitorId(clientType) : playerHeaders.get("X-Goog-Visitor-Id");
            if (visitorId == null || visitorId.isEmpty()) visitorId = playerHeaders.get("X-Goog-Visitor-Id");
            HttpURLConnection connection = PlayerRoutes.getPlayerResponseConnectionFromRoute(route, clientType, visitorId);""",
)
replace_once(
    "extensions/shared/library/src/main/java/app/revanced/extension/shared/spoof/requests/StreamingDataRequest.java",
    """                String value = playerHeaders.get(key);

                if (value != null) {""",
    """                String value = key.equals("X-Goog-Visitor-Id") && clientType == ClientType.VISIONOS
                        ? visitorId : playerHeaders.get(key);

                if (value != null && !(key.equals("X-Goog-Visitor-Id") && clientType == ClientType.VISIONOS)) {""",
)
replace_once(
    "extensions/shared/library/src/main/java/app/revanced/extension/shared/spoof/requests/StreamingDataRequest.java",
    "String innerTubeBody = PlayerRoutes.createInnertubeBody(clientType, videoId);",
    "String innerTubeBody = PlayerRoutes.createInnertubeBody(clientType, videoId, visitorId);",
)
replace_once(
    "extensions/shared/library/src/main/java/app/revanced/extension/shared/spoof/requests/StreamingDataRequest.java",
    """            StreamingData streamingData = playerResponse.getStreamingData();
            if (streamingData.getAdaptiveFormatsCount() == 0) {""",
    """            StreamingData streamingData = playerResponse.getStreamingData();
            if (clientType == ClientType.VISIONOS) {
                for (Format format : streamingData.getAdaptiveFormatsList()) {
                    if ("yes".equals(Uri.parse(format.getUrl()).getQueryParameter("pcm2"))) {
                        Logger.printDebug(() -> "VisionOS visitor ID is in pcm2 attestation experiment; refreshing: " + videoId);
                        VisitorIdRequester.discardVisitorId(clientType);
                        newVisitorIdOnThread.set(true);
                        return null;
                    }
                }
            }
            if (streamingData.getAdaptiveFormatsCount() == 0) {""",
)
replace_once(
    "extensions/shared/library/src/main/java/app/revanced/extension/shared/spoof/requests/StreamingDataRequest.java",
    """            HttpURLConnection connection = send(clientType, videoId, playerHeaders, showErrorToast);
            if (connection != null) {
                byte[] playerResponseBuffer = buildPlayerResponseBuffer(clientType, connection);
                if (playerResponseBuffer != null) {""",
    """            newVisitorIdOnThread.set(false);
            HttpURLConnection connection = send(clientType, videoId, playerHeaders, showErrorToast);
            byte[] playerResponseBuffer = connection == null ? null : buildPlayerResponseBuffer(clientType, connection);
            for (int attempt = 1; attempt < VISITOR_ID_ATTEMPTS && Boolean.TRUE.equals(newVisitorIdOnThread.get()); attempt++) {
                newVisitorIdOnThread.set(false);
                connection = send(clientType, videoId, playerHeaders, showErrorToast);
                playerResponseBuffer = connection == null ? null : buildPlayerResponseBuffer(clientType, connection);
            }
            newVisitorIdOnThread.set(false);
            if (playerResponseBuffer != null) {""",
)
visitor = root / "extensions/shared/library/src/main/java/app/revanced/extension/shared/spoof/requests/VisitorIdRequester.java"
if visitor.exists():
    raise SystemExit(f"Refusing to overwrite {visitor}")
visitor.write_text("""package app.revanced.extension.shared.spoof.requests;

import org.json.JSONObject;
import java.io.IOException;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.ConcurrentHashMap;
import java.util.Map;
import app.revanced.extension.shared.Logger;
import app.revanced.extension.shared.spoof.ClientType;

/** Fetches and caches visitor IDs issued specifically to spoof clients. */
final class VisitorIdRequester {
    private static final String API = "https://youtubei.googleapis.com/youtubei/v1/visitor_id?prettyPrint=false&fields=responseContext.visitorData";
    private static final Map<ClientType, String> CACHE = new ConcurrentHashMap<>();
    private VisitorIdRequester() {}

    static String getVisitorId(ClientType client) {
        String cached = CACHE.get(client);
        if (cached != null && !cached.isEmpty()) return cached;
        String fresh = fetch(client);
        if (fresh != null && !fresh.isEmpty()) CACHE.put(client, fresh);
        return fresh;
    }

    static void discardVisitorId(ClientType client) {
        CACHE.remove(client);
    }

    private static String fetch(ClientType client) {
        HttpURLConnection connection = null;
        try {
            JSONObject clientContext = new JSONObject();
            clientContext.put("clientName", client.clientName);
            clientContext.put("clientVersion", client.clientVersion);
            clientContext.put("deviceMake", client.deviceMake);
            clientContext.put("deviceModel", client.deviceModel);
            clientContext.put("osName", client.osName);
            clientContext.put("osVersion", client.osVersion);
            JSONObject context = new JSONObject().put("client", clientContext);
            JSONObject body = new JSONObject().put("context", context);
            connection = (HttpURLConnection) new URL(API).openConnection();
            connection.setRequestMethod("POST");
            connection.setConnectTimeout(10000);
            connection.setReadTimeout(10000);
            connection.setDoOutput(true);
            connection.setRequestProperty("Content-Type", "application/json");
            connection.setRequestProperty("User-Agent", client.userAgent);
            connection.setRequestProperty("X-YouTube-Client-Name", String.valueOf(client.id));
            connection.setRequestProperty("X-YouTube-Client-Version", client.clientVersion);
            byte[] bytes = body.toString().getBytes(StandardCharsets.UTF_8);
            connection.setFixedLengthStreamingMode(bytes.length);
            connection.getOutputStream().write(bytes);
            if (connection.getResponseCode() != HttpURLConnection.HTTP_OK) {
                Logger.printDebug(() -> "Visitor ID request failed for " + client + ": HTTP " + connectionStatus(connection));
                return null;
            }
            JSONObject response = new JSONObject(app.revanced.extension.shared.requests.Requester.parseString(connection));
            return response.getJSONObject("responseContext").optString("visitorData", null);
        } catch (Exception ex) {
            Logger.printDebug(() -> "Failed to fetch visitor ID for " + client + ": " + ex.getMessage());
            return null;
        } finally {
            if (connection != null) connection.disconnect();
        }
    }

    private static int connectionStatus(HttpURLConnection connection) {
        try { return connection.getResponseCode(); } catch (IOException ignored) { return -1; }
    }
}
""", encoding="utf-8")

print("Applied: IPv4 routing, visionOS 1.02, Kids fallback, visitor-ID refresh retries, and refusal diagnostics.")
