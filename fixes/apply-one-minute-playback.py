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
    "extensions/shared/library/src/main/java/app/revanced/extension/shared/spoof/SpoofVideoStreamsPatch.java",
    "private static volatile ClientType preferredClient = ClientType.ANDROID_REEL_NO_AUTH;",
    "private static volatile ClientType preferredClient = ClientType.ANDROID_REEL_NO_AUTH;",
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
                VISIONOS
""",
)
replace_once(
    "extensions/youtube/src/main/java/app/revanced/extension/youtube/settings/Settings.java",
    'new EnumSetting<>("revanced_spoof_video_streams_client_type", ClientType.ANDROID_REEL_NO_AUTH, true, parent(SPOOF_VIDEO_STREAMS))',
    'new EnumSetting<>("revanced_spoof_video_streams_client_type", ClientType.ANDROID_REEL_NO_AUTH, true, parent(SPOOF_VIDEO_STREAMS))',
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


Version/26.0 Safari/605.1.15"',
)




print("Applied conservative playback diagnostics; restored the upstream default spoof client and removed unsupported client fallbacks and speculative visitor-ID retries.")
