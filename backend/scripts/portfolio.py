"""Capture actual UI on an isolated synthetic database. Run from backend on Windows."""
import base64
import json
import time
from pathlib import Path

from scripts.demo_smoke import main, wait_for

OUT = Path("../assets/portfolio")
ORIGIN = "http://127.0.0.1:5187"


def capture(ws, secret):
    OUT.mkdir(parents=True, exist_ok=True)

    def cdp(method, **params):
        ws.send(json.dumps(dict(id=1, method=method, params=params)))
        while True:
            result = json.loads(ws.recv(timeout=25))
            if result.get("id") == 1:
                return result["result"]

    def js(expression):
        result = cdp("Runtime.evaluate", expression=expression, returnByValue=True, awaitPromise=True)
        if "exceptionDetails" in result:
            raise RuntimeError("Browser evaluation failed")
        return result["result"].get("value")

    def ready(selector):
        wait_for(lambda: js(f"!!document.querySelector({json.dumps(selector)})"))

    def click(selector):
        ready(selector)
        js(f"document.querySelector({json.dumps(selector)}).click()")

    def enter(selector, value):
        ready(selector)
        js("(()=>{const el=document.querySelector("+json.dumps(selector)+");"
           "Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el),'value').set.call(el,"
           +json.dumps(value)+");el.dispatchEvent(new Event('input',{bubbles:true}))})()")

    def size(w=1920, h=1080, scale=1):
        cdp("Emulation.setDeviceMetricsOverride", width=w, height=h, deviceScaleFactor=scale, mobile=False)

    def settle():
        js("document.fonts.ready.then(()=>true)")
        time.sleep(.65)
        assert js("document.documentElement.scrollWidth <= innerWidth"), js("[location.pathname,innerWidth,document.documentElement.scrollWidth,Array.from(document.querySelectorAll('*')).filter(x=>x.getBoundingClientRect().right>innerWidth).map(x=>x.tagName+'.'+x.classList).slice(0,12)]")

    def check_layouts():
        for mode in ["dark", "light"]:
            theme(mode)
            for width in [390, 768, 1440]:
                size(width, 844 if width == 390 else 910)
                settle()
                assert js("!!document.querySelector('.launcher')")
        size()
        settle()

    def snap(name):
        settle()
        assert not js("!!document.querySelector('input[type=password],input[name=key]')")
        data = cdp("Page.captureScreenshot", format="png")["data"]
        (OUT / (name + ".png")).write_bytes(base64.b64decode(data))
        print(name, flush=True)

    def page(name, selector):
        click(f'nav a[href="/{name}"]')
        ready(selector)
        js("scrollTo(0,0)")
        settle()

    def locale(language, code):
        js("(()=>{let e=document.querySelector('.topbar select');e.value='"+language+"';"
           "e.dispatchEvent(new Event('change',{bubbles:true}))})()")
        wait_for(lambda: js("document.documentElement.lang") == code)

    def theme(mode):
        if js("document.documentElement.dataset.theme") != mode:
            click(".theme-toggle")
        wait_for(lambda: js("document.documentElement.dataset.theme") == mode)

    size()
    cdp("Emulation.setScrollbarsHidden", hidden=True)
    cdp("Emulation.setEmulatedMedia", features=[{"name":"prefers-reduced-motion","value":"reduce"},
                                               {"name":"prefers-color-scheme","value":"light"}])
    cdp("Page.navigate", url=ORIGIN+"/")
    ready(".team-network")
    for width in [1440, 768, 390]:
        size(width,910)
        settle()
        click(".team-network button:nth-of-type(6)")
        wait_for(lambda: js("document.querySelectorAll('.team-network button')[5].ariaPressed==='true'"))
        js("document.querySelectorAll('.team-network button')[5].dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowRight',bubbles:true}))")
        wait_for(lambda: js("document.querySelectorAll('.team-network button')[0].ariaPressed==='true'"))
        assert js("getComputedStyle(document.querySelector('.team-core .spark')).animationName === 'none'")
    size()
    cdp("Page.navigate", url=ORIGIN+"/login")
    click("details summary")
    enter("input[name=key]", secret)
    click(".auth-submit")
    ready(".outlook")
    wait_for(lambda: js("document.body.innerText.includes('50,000')"))
    ready(".launcher")
    wait_for(lambda: js("!document.querySelector('.hello')"))
    theme("light")
    snap("02-dashboard")
    theme("dark")
    snap("07-dashboard-dark")
    theme("light")
    logo = js("document.querySelector('.launcher svg').outerHTML")
    marks = js("Array.from(document.querySelectorAll('.team-network button svg'),e=>e.outerHTML)")
    assert len(marks) == 6
    click(".launcher")
    ready(".popup")
    enter(".popup textarea", "What is my current cash balance?")
    click('.popup form button[aria-label="Send message"]')
    ready(".popup .execution-line")
    wait_for(lambda: js("document.querySelector('.popup').innerText.includes('50,000')"))
    snap("11-floating-munshi")
    js("document.querySelector('.popup').dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}))")
    wait_for(lambda: js("!document.querySelector('.popup') && document.activeElement.matches('.launcher')"))
    page("assistant", ".assistant-composer textarea")
    ready(".chat-message .execution-line")
    click(".reply-details summary")
    snap("03-munshi")
    click(".reply-details summary")
    enter(".assistant-composer textarea", "Yes, please.")
    click(".send-button")
    wait_for(lambda: js("document.querySelectorAll('.chat-message .execution-line').length === 2"))
    assert js("document.querySelector('.message-list').innerText.includes('70,000')")
    check_layouts()
    page("voice", ".voice-transcript textarea")
    locale("Hindi","hi")
    enter(".voice-transcript textarea", "अभी मेरे पास कितनी नकदी है?")
    click(".voice-transcript button")
    ready(".voice-response .execution-line")
    snap("06-multilingual-voice")
    check_layouts()
    locale("English","en")
    page("approvals", ".page-heading")
    snap("10-approvals")
    check_layouts()
    page("reports", ".activity-row")
    ready(".filter-toolbar .insignia")
    check_layouts()
    print("24 conversation, voice, approval and report layouts checked", flush=True)
    page("dashboard", ".outlook")
    ready(".activity-row")
    click(".team-network button:nth-of-type(2)")
    wait_for(lambda: js("document.querySelectorAll('.team-network button')[1].ariaPressed==='true'"))
    js("document.querySelector('.team-atlas').parentElement.scrollIntoView({block:'center'})")
    snap("04-team")
    js("scrollTo(0,0)")
    for language, code in [("Hindi","hi"),("Kannada","kn"),("English","en")]:
        locale(language,code)
        for mode in ["dark","light"]:
            theme(mode)
            for width in [1920,1440,1024,768,390]:
                size(width, 910)
                settle()
                assert js("!!document.querySelector('.launcher')")
    print("30 dashboard layouts checked", flush=True)
    size(390,844,2)
    js("scrollTo(0,0)")
    snap("08-mobile")
    click(".launcher")
    ready(".popup")
    settle()
    assert js("document.querySelector('.popup').getBoundingClientRect().top>=0")
    click(".launcher")
    size()
    cdp("Page.navigate", url="about:blank")
    wait_for(lambda: js("location.href==='about:blank'"))
    board = Path("scripts/portfolio.html")
    font = Path("../frontend/node_modules/@fontsource-variable/manrope/files/manrope-latin-wght-normal.woff2")
    face = "data:font/woff2;base64," + base64.b64encode(font.read_bytes()).decode()
    if board.is_file():
        for name in ["01-cover","05-architecture","09-roadmap","08-responsive"]:
            html = board.read_text("utf8").replace("{{view}}",name).replace("{{logo}}",logo)
            html = html.replace("{{font}}", face)
            for i, mark in enumerate(marks):
                html = html.replace("{{"+str(i)+"}}",mark)
            for shot in ["02-dashboard","07-dashboard-dark","08-mobile"]:
                if "{{"+shot+"}}" in html:
                    data = base64.b64encode((OUT/(shot+".png")).read_bytes()).decode()
                    html = html.replace("{{"+shot+"}}","data:image/png;base64,"+data)
            js("document.open();document.write("+json.dumps(html)+");document.close();true")
            js("Promise.all(Array.from(document.images,i=>i.decode())).then(()=>true)")
            snap(name)

        # Disposable contact sheet for local review.
        import tempfile
        tiles = "".join('<img width="620" height="345" style="object-fit:contain" src="data:image/png;base64,'
                        + base64.b64encode(p.read_bytes()).decode() + '">' for p in sorted(OUT.glob("*.png")))
        size(1860, 1400)
        js("document.open();document.write("+json.dumps('<body style="margin:0;background:#ddd">'+tiles)+");document.close();true")
        js("Promise.all(Array.from(document.images,i=>i.decode())).then(()=>true)")
        (Path(tempfile.gettempdir()) / 'arthos-review.png').write_bytes(
            base64.b64decode(cdp("Page.captureScreenshot", format="png")["data"]))


if __name__ == "__main__":
    main(capture)
