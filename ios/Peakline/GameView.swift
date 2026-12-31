import SwiftUI
import UIKit
import WebKit
import os

let gameLog = Logger(subsystem: "com.peaklinegame.app", category: "game")

/// Full-screen web view running the bundled game from app://localhost/index.html.
struct GameView: UIViewRepresentable {
    func makeCoordinator() -> NativeBridge { NativeBridge() }

    func makeUIView(context: Context) -> WKWebView {
        let config = WKWebViewConfiguration()
        config.setURLSchemeHandler(BundleSchemeHandler(), forURLScheme: BundleSchemeHandler.scheme)
        config.allowsInlineMediaPlayback = true
        config.mediaTypesRequiringUserActionForPlayback = []

        let content = config.userContentController
        content.add(context.coordinator, name: "haptic")
        content.add(context.coordinator, name: "store")
        content.add(context.coordinator, name: "log")
        content.addUserScript(WKUserScript(source: NativeBridge.storageScript(),
                                           injectionTime: .atDocumentStart,
                                           forMainFrameOnly: true))

        let webView = WKWebView(frame: .zero, configuration: config)
        webView.isOpaque = false
        webView.backgroundColor = .black
        webView.scrollView.backgroundColor = .black
        webView.scrollView.isScrollEnabled = false
        webView.scrollView.bounces = false
        webView.scrollView.contentInsetAdjustmentBehavior = .never
        webView.navigationDelegate = context.coordinator
        #if DEBUG
        // iPhone connected to a Mac, then Safari > Develop > iPhone. Off in TestFlight and App Store builds.
        if #available(iOS 16.4, *) { webView.isInspectable = true }
        #endif
        webView.load(URLRequest(url: URL(string: "\(BundleSchemeHandler.scheme)://localhost/index.html")!))
        return webView
    }

    func updateUIView(_ uiView: WKWebView, context: Context) {}
}

/// Messages from the game: haptics, and a backup of its saved progress in UserDefaults.
final class NativeBridge: NSObject, WKScriptMessageHandler, WKNavigationDelegate {
    static let storageKey = "peakline.localStorage"

    private let light = UIImpactFeedbackGenerator(style: .light)
    private let medium = UIImpactFeedbackGenerator(style: .medium)
    private let heavy = UIImpactFeedbackGenerator(style: .heavy)
    private let notify = UINotificationFeedbackGenerator()

    func userContentController(_ controller: WKUserContentController, didReceive message: WKScriptMessage) {
        switch message.name {
        case "haptic":
            guard let kind = message.body as? String else { return }
            switch kind {
            case "land": light.impactOccurred()
            case "hit": medium.impactOccurred()
            case "crash": heavy.impactOccurred()
            case "win": notify.notificationOccurred(.success)
            default: break
            }
        case "store":
            guard let body = message.body as? [String: Any], let key = body["k"] as? String else { return }
            var all = UserDefaults.standard.dictionary(forKey: Self.storageKey) as? [String: String] ?? [:]
            if let value = body["v"] as? String { all[key] = value } else { all.removeValue(forKey: key) }
            UserDefaults.standard.set(all, forKey: Self.storageKey)
        case "log":
            gameLog.notice("\(String(describing: message.body), privacy: .public)")
        default:
            break
        }
    }

    // MARK: Load failures

    private var crashes = 0

    /// The web engine was killed (usually for using too much memory). Reload, and show why if it keeps happening.
    func webViewWebContentProcessDidTerminate(_ webView: WKWebView) {
        crashes += 1
        gameLog.error("web content process terminated (\(self.crashes, privacy: .public))")
        if crashes <= 2 { webView.reload() } else {
            webView.loadHTMLString(Self.errorPage("The game engine stopped \(crashes) times, most likely because it ran out of memory."), baseURL: nil)
        }
    }

    func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
        gameLog.error("load failed: \(error.localizedDescription, privacy: .public)")
        webView.loadHTMLString(Self.errorPage("The game files could not be opened: \(error.localizedDescription)"), baseURL: nil)
    }

    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
        gameLog.notice("page finished loading")
    }

    private static func errorPage(_ text: String) -> String {
        let safe = text.replacingOccurrences(of: "&", with: "&amp;").replacingOccurrences(of: "<", with: "&lt;")
        return "<meta name=viewport content='width=device-width'><body style='background:#cfe0ee;font:15px -apple-system;padding:32px;color:#0d2a45'><b>Peakline could not load.</b><p>\(safe)</p><p>Close the app and open it again. If this keeps happening, contact us from the Support link on the App Store page.</p></body>"
    }

    /// Runs before the game: restores any saved keys missing from localStorage,
    /// then mirrors every later localStorage write to the app.
    static func storageScript() -> String {
        let saved = UserDefaults.standard.dictionary(forKey: storageKey) as? [String: String] ?? [:]
        let data = (try? JSONSerialization.data(withJSONObject: saved)) ?? Data("{}".utf8)
        let json = String(data: data, encoding: .utf8) ?? "{}"
        return """
        (function(){
          var saved = \(json);
          try { for (var k in saved) { if (localStorage.getItem(k) === null) localStorage.setItem(k, saved[k]); } } catch (e) {}
          var S = Storage.prototype, set = S.setItem, rem = S.removeItem;
          function post(m){ try { window.webkit.messageHandlers.store.postMessage(m); } catch (e) {} }
          S.setItem = function(k, v){ set.call(this, k, v); if (this === window.localStorage) post({k: String(k), v: String(v)}); };
          S.removeItem = function(k){ rem.call(this, k); if (this === window.localStorage) post({k: String(k)}); };
        })();
        """
    }
}

/// Serves files from the app bundle's Web folder under app://localhost/ so the page has a
/// proper origin (localStorage, WebGL textures) and works with no network.
final class BundleSchemeHandler: NSObject, WKURLSchemeHandler {
    static let scheme = "app"
    private let root = Bundle.main.resourceURL!.appendingPathComponent("Web", isDirectory: true).standardizedFileURL

    func webView(_ webView: WKWebView, start task: WKURLSchemeTask) {
        guard let url = task.request.url else { return }
        var path = url.path
        if path.isEmpty || path == "/" { path = "/index.html" }
        let file = root.appendingPathComponent(String(path.dropFirst())).standardizedFileURL
        guard file.path.hasPrefix(root.path), let data = try? Data(contentsOf: file) else {
            task.didFailWithError(URLError(.fileDoesNotExist))
            return
        }
        let headers = ["Content-Type": Self.mimeType(file.pathExtension),
                       "Content-Length": String(data.count),
                       "Cache-Control": "no-cache"]
        let response = HTTPURLResponse(url: url, statusCode: 200, httpVersion: "HTTP/1.1", headerFields: headers)!
        task.didReceive(response)
        task.didReceive(data)
        task.didFinish()
    }

    func webView(_ webView: WKWebView, stop task: WKURLSchemeTask) {}

    private static func mimeType(_ ext: String) -> String {
        switch ext.lowercased() {
        case "html": return "text/html; charset=utf-8"
        case "js": return "text/javascript; charset=utf-8"
        case "css": return "text/css; charset=utf-8"
        case "json": return "application/json"
        case "jpg", "jpeg": return "image/jpeg"
        case "png": return "image/png"
        case "woff2": return "font/woff2"
        case "md", "txt": return "text/plain; charset=utf-8"
        default: return "application/octet-stream"
        }
    }
}
