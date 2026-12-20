// Capture the local research page in WebKit for project documentation.
import AppKit
import WebKit

@MainActor final class Capture: NSObject, NSApplicationDelegate {
    let web: WKWebView = {
        let configuration = WKWebViewConfiguration()
        configuration.websiteDataStore = .nonPersistent()
        return WKWebView(frame: .zero, configuration: configuration)
    }()
    let window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 1440, height: 1050),
                          styleMask: [.borderless], backing: .buffered, defer: false)

    func applicationDidFinishLaunching(_ notification: Notification) {
        guard CommandLine.arguments.count == 3,
              let url = URL(string: CommandLine.arguments[1]),
              url.scheme == "http", ["127.0.0.1", "localhost"].contains(url.host ?? "") else {
            fputs("Usage: capture_research <loopback URL> <output.png>\n", stderr)
            exit(2)
        }
        window.contentView = web
        window.orderBack(nil)
        web.load(URLRequest(url: url))
        Task {
            do {
                for _ in 0..<150 {
                    let ready = try? await web.evaluateJavaScript(
                        "Boolean(document.querySelector('#content:not([hidden])') && document.querySelector('#matrix tr'))")
                    if ready as? Bool == true {
                        let interaction = try await web.evaluateJavaScript("""
                            (() => {
                              const policy = document.querySelector('#policy');
                              policy.value = 'trained_static'; policy.dispatchEvent(new Event('change'));
                              const matrix = document.querySelectorAll('#matrix tr').length === 2;
                              policy.value = 'adaptive'; policy.dispatchEvent(new Event('change'));
                              const budget = document.querySelector('#budget');
                              budget.value = '1'; budget.dispatchEvent(new Event('change'));
                              const sensitivity = document.querySelector('#sensitivity').textContent.includes('Coverage');
                              budget.value = '5'; budget.dispatchEvent(new Event('change'));
                              document.querySelector('#theme').click();
                              const theme = Boolean(document.documentElement.dataset.theme);
                              document.querySelector('#theme').click();
                              const example = document.querySelector('#explanation').textContent.includes('Queried outcomes');
                              return matrix && sensitivity && theme && example;
                            })()
                            """)
                        guard interaction as? Bool == true else {
                            throw NSError(domain: "Research interaction", code: 1)
                        }
                        let image = try await web.takeSnapshot(configuration: nil)
                        guard let tiff = image.tiffRepresentation,
                              let bitmap = NSBitmapImageRep(data: tiff),
                              let png = bitmap.representation(using: .png, properties: [:]) else {
                            throw NSError(domain: "Capture", code: 1)
                        }
                        try png.write(to: URL(fileURLWithPath: CommandLine.arguments[2]))
                        print("Captured local research dashboard.")
                        exit(0)
                    }
                    try await Task.sleep(nanoseconds: 100_000_000)
                }
                throw NSError(domain: "Capture timeout", code: 1)
            } catch {
                fputs("Capture failed: \(error.localizedDescription)\n", stderr)
                exit(1)
            }
        }
    }
}

@main struct Main {
    @MainActor static func main() {
        let app = NSApplication.shared
        let delegate = Capture()
        app.setActivationPolicy(.accessory)
        app.delegate = delegate
        withExtendedLifetime(delegate) { app.run() }
    }
}
