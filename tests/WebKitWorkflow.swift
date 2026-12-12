// macOS integration test. Run against a local Compose instance with scripts/check-webkit.sh.
import AppKit
import WebKit

@MainActor final class Runner: NSObject, NSApplicationDelegate {
    let web:WKWebView = {
        let config=WKWebViewConfiguration()
        config.preferences.tabFocusesLinks = true
        config.websiteDataStore = .nonPersistent()
        return WKWebView(frame:.zero,configuration:config)
    }()
    let window=NSWindow(contentRect:NSRect(x:0,y:0,width:1440,height:1000),styleMask:[.borderless],backing:.buffered,defer:false)
    let origin=ProcessInfo.processInfo.environment["AIHPRA_ORIGIN"] ?? "http://127.0.0.1:8713"
    func js(_ script:String) async throws -> Any? { try await web.evaluateJavaScript(script.hasPrefix("Boolean(") ? script : script+";true") }
    func waitFor(_ condition:String) async throws {
        for _ in 0..<130 {
            if (try? await js("Boolean("+condition+")")) as? Bool == true {return}
            try await Task.sleep(nanoseconds:100_000_000)
        }
        let state = try? await web.evaluateJavaScript("JSON.stringify({page:location.pathname,heading:document.querySelector('main h1')?.textContent,errors:window.qaErrors,lastStatus:document.querySelector('#study-status')?.textContent,detail:document.querySelector('#study-detail h2')?.textContent,notice:document.querySelector('main > .error')?.textContent})")
        throw NSError(domain:"WebKitWorkflow",code:1,userInfo:[NSLocalizedDescriptionKey:"Condition failed: "+condition+"; "+(state as? String ?? "")])
    }
    func key(_ code: UInt16, _ chars: String) async throws {
        for type in [NSEvent.EventType.keyDown, .keyUp] {
            guard let event = NSEvent.keyEvent(with: type, location: .zero, modifierFlags: [],
                timestamp: ProcessInfo.processInfo.systemUptime, windowNumber: window.windowNumber,
                context: nil, characters: chars, charactersIgnoringModifiers: chars,
                isARepeat: false, keyCode: code) else { throw NSError(domain:"Keyboard event",code:1) }
            if type == .keyDown { web.keyDown(with:event) } else { web.keyUp(with:event) }
        }
        try await Task.sleep(nanoseconds:35_000_000)
    }
    func activateByKeyboard(_ selector: String) async throws {
        for _ in 0..<130 {
            if (try await js("Boolean(document.activeElement?.matches(\""+selector+"\"))")) as? Bool == true {
                try await key(36,"\r")
                return
            }
            try await key(48,"\t")
        }
        throw NSError(domain:"Keyboard route",code:1,userInfo:[NSLocalizedDescriptionKey:"Tab did not reach "+selector])
    }
    func keyboardReview() async throws {
        try await go("projects")
        try await waitFor("document.querySelector('#before')")
        window.makeFirstResponder(web)
        try await activateByKeyboard("#before")
        try await waitFor("document.querySelector('#promote-snapshot')")
        try await activateByKeyboard("details[data-control='csp'] > summary")
        try await waitFor("document.querySelector('details[data-control=csp]').open")
        try await activateByKeyboard("#promote-snapshot")
        try await waitFor("document.querySelector('#comparison-announcement').textContent.includes('Baseline promoted')")
        for (button, expected) in [("#after","1 improved"),("#lost","9 controls are incomparable")] {
            try await activateByKeyboard("a[href='#projects']")
            try await waitFor("document.querySelector('"+button+"')")
            try await activateByKeyboard(button)
            try await waitFor("document.querySelector('#compare-snapshot')")
            try await activateByKeyboard("#compare-snapshot")
            try await waitFor("document.querySelector('#comparison-announcement').textContent.includes('"+expected+"')")
        }
        try await go("projects")
        try await waitFor("document.querySelector('#migration-study')")
        try await activateByKeyboard("#migration-study")
        try await waitFor("document.querySelector('#migration-result').innerText.includes('incomparable')")
        try await activateByKeyboard("#migration-https")
        try await waitFor("document.querySelector('#promote-snapshot')")
        try await activateByKeyboard("#promote-snapshot")
        try await waitFor("document.querySelector('#comparison-announcement').textContent.includes('Baseline promoted')")
        try await go("projects")
        try await waitFor("document.querySelector('#migration-followup')")
        try await activateByKeyboard("#migration-followup")
        try await waitFor("document.querySelector('#compare-snapshot')")
        try await activateByKeyboard("#compare-snapshot")
        try await waitFor("document.querySelector('.comparison-output').innerText.includes('csp · improved')")
        print("PASS origin change withheld; new HTTPS baseline used for later repair")
        print("PASS native WebKit keyboard-only Atlas review, visible repair and unresolved 404")
    }
    func auditAccessibility(_ name:String) async throws {
        guard let path=ProcessInfo.processInfo.environment["AIHPRA_AXE"] else {return}
        let source=try String(contentsOfFile:path,encoding:.utf8)
        _=try await js(source)
        _=try await js("window.qaAxeResult=null;axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}}).then(r=>window.qaAxeResult=r.violations.map(v=>v.id+' '+v.nodes.map(n=>n.target.join(' ')).join(', ')).join(' | ')).catch(e=>window.qaAxeResult=e.message)")
        try await waitFor("window.qaAxeResult!==null")
        guard let issues=try await js("Boolean(true) && window.qaAxeResult") as? String else {throw NSError(domain:"No accessibility result",code:2)}
        if !issues.isEmpty {throw NSError(domain:"Accessibility",code:1,userInfo:[NSLocalizedDescriptionKey:name+" "+issues])}
        print("PASS automated accessibility "+name)
    }
    func go(_ route:String) async throws { _=try await js("location.hash='"+route+"'"); try await Task.sleep(nanoseconds:120_000_000) }
    func applicationDidFinishLaunching(_ n:Notification) {
        window.contentView=web
        web.configuration.userContentController.addUserScript(WKUserScript(source:"window.qaErrors=[];addEventListener('error',e=>{if(e.message)qaErrors.push(e.message)});addEventListener('unhandledrejection',e=>qaErrors.push(String(e.reason)));",injectionTime:.atDocumentStart,forMainFrameOnly:true))
        window.alphaValue=0.01
        window.orderBack(nil)
        Task { do {try await run();print("PASS WebKit workflow");exit(0)}
            catch {fputs("FAIL "+error.localizedDescription+"\n",stderr);exit(1)} }
    }
    func accountJourney() async throws {
        let base=URL(string:origin)!
        let state=try await json(base.appendingPathComponent("api/auth/session"))
        guard let local=state["previewInbox"] as? String,let inbox=URL(string:local),
              ["localhost","127.0.0.1"].contains(inbox.host ?? ""),["localhost","127.0.0.1"].contains(base.host ?? "") else {
            throw NSError(domain:"Use a loopback studio with its development inbox for browser QA",code:1)
        }
        let email="aihpra.qa."+UUID().uuidString.lowercased()+"@gmail.com"
        let first="QA-"+UUID().uuidString
        let second="QA-"+UUID().uuidString
        try await waitFor("document.querySelector('#email')")
        try await auditAccessibility("sign in")
        _=try await js("document.querySelector('a[href=\"#signup\"]').click()")
        try await waitFor("document.querySelector('#access-title')?.textContent==='Create an account'")
        try await auditAccessibility("create account")
        for width in [375,768,1440] {
            window.setContentSize(NSSize(width:width,height:900))
            try await waitFor("innerWidth==\(width) && document.documentElement.scrollWidth<=innerWidth+1")
        }
        func submitEmail() async throws {
            _=try await js("document.querySelector('#email').value='\(email)';document.querySelector('form').requestSubmit()")
            try await waitFor("document.querySelector('#preview-inbox')")
        }
        func followMail(_ purpose:String,_ password:String) async throws {
            var query=URLComponents(url:inbox.appendingPathComponent("api/v1/search"),resolvingAgainstBaseURL:false)!
            query.queryItems=[URLQueryItem(name:"query",value:"to:"+email)]
            let messages=try await json(query.url!)["messages"] as? [[String:Any]] ?? []
            let subject=purpose=="create" ? "Create your AIHPRA account" : "Reset your AIHPRA password"
            guard let id=messages.first(where:{$0["Subject"] as? String==subject})?["ID"] as? String else {
                throw NSError(domain:"Verification email missing from local SMTP inbox",code:1)
            }
            let mail=try await json(inbox.appendingPathComponent("api/v1/message/"+id))
            guard let text=mail["Text"] as? String,let link=text.split(whereSeparator:{$0.isWhitespace}).first(where:{$0.hasPrefix(origin+"/account#"+purpose+"/")}),let url=URL(string:String(link)) else {
                throw NSError(domain:"Verification message missing its link",code:1)
            }
            web.load(URLRequest(url:url))
            try await waitFor("document.querySelector('#confirm')")
            _=try await js("document.querySelector('#password').value='\(password)';document.querySelector('#confirm').value='\(password)';document.querySelector('form').requestSubmit()")
            try await waitFor("document.querySelector('#target')")
        }
        func signOut() async throws {
            _=try await js("document.querySelector('#signout').click()")
            try await waitFor("document.querySelector('#email')")
        }
        try await submitEmail()
        try await followMail("create",first)
        try await signOut()
        _=try await js("document.querySelector('#email').value='\(email)';document.querySelector('#password').value='\(first)';document.querySelector('form').requestSubmit()")
        try await waitFor("document.querySelector('#target')")
        try await signOut()
        _=try await js("document.querySelector('a[href=\"#forgot\"]').click()")
        try await waitFor("document.querySelector('#access-title')?.textContent==='Reset your password'")
        try await submitEmail()
        try await followMail("reset",second)
        print("PASS SMTP registration, verification, sign-out, password login and email recovery")
    }
    func json(_ url:URL) async throws -> [String:Any] {
        let (data,_)=try await URLSession.shared.data(from:url)
        return try JSONSerialization.jsonObject(with:data) as? [String:Any] ?? [:]
    }
    func capture(_ name:String) async throws {
        guard let path=ProcessInfo.processInfo.environment["AIHPRA_SCREENSHOTS"] else {return}
        let image=try await web.takeSnapshot(configuration:nil)
        guard let tiff=image.tiffRepresentation,let rep=NSBitmapImageRep(data:tiff),let png=rep.representation(using:.png,properties:[:]) else {throw NSError(domain:"Snapshot",code:1)}
        try png.write(to:URL(fileURLWithPath:path).appendingPathComponent(name+".png"))
    }
    func run() async throws {
        web.load(URLRequest(url:URL(string:origin+"/demo")!))
        try await waitFor("document.querySelector('#change')?.textContent==='Starting point'")
        for width in [375,768,1440] {
            window.setContentSize(NSSize(width:width,height:900))
            try await waitFor("innerWidth==\(width) && document.documentElement.scrollWidth<=innerWidth+1")
        }
        window.makeFirstResponder(web)
        for expected in ["improved", "incomparable", "Starting point"] {
            try await activateByKeyboard("#next")
            try await waitFor("document.querySelector('#change').textContent==='\(expected)'")
            try await waitFor("document.activeElement.id==='stage'")
        }
        try await auditAccessibility("guided review")
        print("PASS three guide widths, keyboard, comparison, focus and restart")
        web.load(URLRequest(url:URL(string:origin)!))
        try await accountJourney()
        try await waitFor("document.querySelector('#target')")
        try await auditAccessibility("console")
        for width in [375,768,1440] {
            window.setContentSize(NSSize(width:width,height:900))
            try await waitFor("innerWidth==\(width) && document.documentElement.scrollWidth<=innerWidth+1")
            print("PASS console width \(width)")
        }
        _=try await js("document.querySelector('#target').value='http://127.0.0.1';document.querySelector('form').requestSubmit()")
        try await waitFor("document.querySelector('#scan-status').classList.contains('error')")
        _=try await js("document.querySelector('.sample-trigger').click()")
        try await waitFor("document.querySelectorAll('.finding').length===9")
        try await waitFor("document.querySelectorAll('.capture-visuals figure').length===3 && document.querySelector('.ring-plot').textContent.includes('9')")
        try await capture("capture-charts")
        _=try await js("document.querySelector('[data-filter=review]').click()")
        try await waitFor("document.querySelectorAll('.finding:not([hidden])').length===4")
        _=try await js("let f=document.querySelector('[data-control=csp]');f.querySelector('summary').click();f.querySelector('.audit').click()")
        try await waitFor("f.querySelector('.audit-result').textContent.includes('supported')")
        _=try await js("f.querySelector('.nli').click()")
        try await waitFor("f.querySelector('.nli-output').textContent.includes('NLI-')")
        _=try await js("f.querySelector('.correlate').click();let code=document.querySelector('#source-code');code.value='private-review-marker\\nres.setHeader(\"Content-Security-Policy\", p)';code.dispatchEvent(new Event('input'))")
        try await waitFor("document.querySelector('.editor-open').dataset.line==='2'")
        _=try await js("const files=new DataTransfer();files.items.add(new File(['a\\nb\\nContent-Security-Policy'],'fixture.conf',{type:'text/plain'}));const picker=document.querySelector('#source-file');picker.files=files.files;picker.dispatchEvent(new Event('change'))")
        try await waitFor("document.querySelector('.editor-open')?.dataset.line==='3'")
        try await waitFor("!JSON.stringify(sessionStorage).includes('private-review-marker')")
        // Capture the generated download in memory to verify the actual exported artifact.
        _=try await js("let blob;URL.createObjectURL=(v)=>{blob=v;return 'blob:qa'};document.addEventListener('click',e=>{if(e.target.download)e.preventDefault()},true);document.querySelector('#download').click();blob.text().then(t=>window.exported=t)")
        try await waitFor("window.exported?.includes('Counterargument') && !window.exported.includes('private-review-marker')")
        _=try await js("document.querySelector('#json').click();blob.text().then(t=>window.exportJson=JSON.parse(t))")
        try await waitFor("window.exportJson?.checks?.length===9")
        try await waitFor("window.exported.includes('| Needs review | 4 |')")
        _=try await js("document.querySelector('#export-html').click();blob.text().then(t=>{window.chartExport=new DOMParser().parseFromString(t,'text/html')})")
        try await waitFor("window.chartExport?.querySelectorAll('.capture-visuals figure').length===3 && chartExport.querySelector('.ring-plot circle') && !chartExport.querySelector('script,img[src^=http],link[rel=stylesheet]')")
        try await waitFor("!window.chartExport.body.innerText.includes('private-review-marker')")
        _=try await js("f.querySelector('.audit-result a').click()")
        try await waitFor("document.querySelector('#trace')?.value.includes('csp')")
        _=try await js("let scenario=document.querySelector('#scenario');scenario.value='scope_drift';scenario.dispatchEvent(new Event('change'))")
        try await waitFor("document.querySelector('#verdict').textContent.includes('Scope overreach')")
        _=try await js("document.querySelector('#semantic').click();document.querySelector('#model-run').click()")
        try await waitFor("document.querySelector('#verdict').textContent.includes('NLI-')")
        try await auditAccessibility("lab")
        try await go("reports")
        _=try await js("document.querySelector('.recent').click()")
        try await waitFor("document.querySelector('#source-code')?.value===''")
        for width in [375,768,1440] {
            window.setContentSize(NSSize(width:width,height:900))
            try await waitFor("innerWidth==\(width) && document.documentElement.scrollWidth<=innerWidth+1")
            print("PASS report width \(width)")
        }
        try await auditAccessibility("report")
        try await go("participant/2")
        try await waitFor("document.querySelector('#session-releases')?.querySelectorAll('button').length===3")
        try await waitFor("!/(repair|missing|404|improved|incomparable)/i.test(document.querySelector('main').innerText)")
        _=try await js("document.querySelector('[data-release=B]').click()")
        try await waitFor("document.querySelector('#return-session') && document.querySelector('main').innerText.includes('404')")
        _=try await js("document.querySelector('#return-session').click()")
        try await waitFor("location.hash==='#participant/2' && document.querySelector('[data-release=C]')")
        try await auditAccessibility("neutral participant releases")
        try await keyboardReview()
        try await go("benchmarks")
        try await waitFor("document.querySelector('#study-rerun') && document.querySelector('#study-detail').innerText.includes('Withhold for review')")
        _=try await js("document.querySelector('#study-rerun').click()")
        try await waitFor("document.querySelector('#study-status')?.innerText.includes('Both archived fingerprints reproduced')")
        try await auditAccessibility("generated research replay")
        _=try await js("document.querySelector('#header-mode').click()")
        try await waitFor("document.querySelector('#fixture')?.options.length===31")
        try await auditAccessibility("external header fixtures")
        print("PASS research replay fingerprints and 31 external fixtures")
        try await go("projects")
        try await waitFor("document.querySelector('#before')")
        try await auditAccessibility("projects")
        _=try await js("document.querySelector('#before').click()")
        try await waitFor("document.querySelector('#promote-snapshot')")
        _=try await js("document.querySelector('#promote-snapshot').click()")
        try await waitFor("document.querySelector('#comparison-announcement').innerText.includes('Baseline promoted')")
        try await go("projects")
        try await waitFor("document.querySelector('#after')")
        _=try await js("document.querySelector('#after').click()")
        try await waitFor("document.querySelector('#compare-snapshot')")
        _=try await js("document.querySelector('#compare-snapshot').click()")
        try await waitFor("document.querySelector('.comparison-output').innerText.includes('csp · improved')")
        try await waitFor("document.querySelector('#comparison-announcement[role=status]')?.innerText.includes('1 improved')")
        try await waitFor("!document.querySelector('.comparison-output').closest('[aria-live],[role=status]')")

        _=try await js("document.querySelector('#compare-snapshot').closest('section').scrollIntoView({behavior:'instant',block:'start'})")
        try await waitFor("document.querySelector('.comparison-output figcaption')?.textContent.includes('Changes since baseline')")
        _=try await js("document.querySelector('#export-html').click();blob.text().then(t=>window.comparedExport=t)")
        try await waitFor("window.comparedExport?.includes('Changes since baseline')")
        try await capture("release-comparison")
        try await go("lab")
        try await waitFor("document.querySelector('#mutation')?.options.length===13")
        _=try await js("document.querySelector('#mutate').click()")
        try await waitFor("document.querySelector('#mutation-result').innerText.includes('out-of-scope')")
        _=try await js("document.querySelector('#mutation').closest('section').scrollIntoView({behavior:'instant',block:'start'})")
        try await capture("controlled-challenge")
        _=try await js("document.querySelector('#preview-config').click()")
        try await waitFor("document.querySelector('#apply-config')")
        _=try await js("document.querySelector('#apply-config').click()")
        try await waitFor("document.querySelector('#config-result').innerText.includes('/unavailable · incomparable') && document.querySelector('#config-result').innerText.includes('/guide · improved')")
        _=try await js("document.querySelector('#trial-conflict').click()")
        try await waitFor("document.querySelector('#trial-challenge').innerText.includes('conflicting-evidence')")
        _=try await js("document.querySelector('#trial-citation').click()")
        try await waitFor("document.querySelector('#trial-challenge').innerText.includes('citation_drift')")
        try await capture("static-reassessment")
        try await auditAccessibility("static configuration trial")
        try await go("benchmarks")
        try await waitFor("document.body.innerText.includes('Export pilot metrics')")
        try await waitFor("document.querySelector('.benchmark-plot')?.innerText.includes('198/252')")
        _=try await js("document.querySelector('#viva-case > summary').click()")
        try await waitFor("document.querySelector('#viva-case').innerText.includes('0.8342') && document.querySelector('#viva-case').innerText.includes('0.6972') && document.querySelector('#viva-case').innerText.includes('7/8')")
        try await auditAccessibility("examiner case 240")
        _=try await js("document.querySelector('#partial-examiner > summary')?.click()")
        try await waitFor("document.querySelector('#response-cases') && document.querySelector('#case-observation')?.innerText.includes('truncated')")
        _=try await js("let choice=document.querySelector('#response-cases');choice.value='classroom-audio';choice.dispatchEvent(new Event('change'))")
        try await waitFor("document.querySelector('#case-observation')?.innerText.includes('supported') && document.querySelector('#case-input')?.textContent.includes('<audio')")
        try await auditAccessibility("live response evidence replay")


        for width in [375,768,1440] {
            window.setContentSize(NSSize(width:width,height:900))
            try await waitFor("innerWidth==\(width) && document.documentElement.scrollWidth<=innerWidth+1")
        }
        _=try await js("document.querySelector('.benchmark-plot').scrollIntoView({block:'center'})")
        try await capture("benchmark-review-chart")
        _=try await js("window.scrollTo(0,0)")
        try await capture("benchmark-results")
        print("PASS explicit baseline promotion, comparable reassessment, controlled challenge and pilot evidence")
        for route in ["findings","evidence","remediation","agents","method","lab","console"] {
            try await go(route)
            try await waitFor("document.querySelector('h1')")
        }
        try await waitFor("qaErrors.length===0")
        print("PASS URL validation, report filters, both verifiers, source mapping, export, retention, trace challenge and navigation")
    }
}
@main struct Entry {
@MainActor static func main(){
let application=NSApplication.shared
application.setActivationPolicy(.accessory)
let runner=Runner()
application.delegate=runner
application.run()


}}
