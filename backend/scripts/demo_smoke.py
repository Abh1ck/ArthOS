"""Windows headless Edge walkthrough on a private copy of the synthetic database."""
import json
import os
from pathlib import Path
import secrets
import sqlite3
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen

from websockets.sync.client import connect


def wait_for(fn, timeout=30):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            if value := fn():
                return value
        except (OSError, ValueError):
            pass
        time.sleep(.3)
    raise TimeoutError("Demo check timed out")


def walkthrough(ws, secret):
    def js(expression):
        ws.send(json.dumps(dict(id=1, method="Runtime.evaluate",
                                params=dict(expression=expression, returnByValue=True))))
        while True:
            response = json.loads(ws.recv(timeout=10))
            if response.get("id") == 1:
                return response["result"]["result"].get("value")

    def see(text):
        try:
            wait_for(lambda: js("document.body?.innerText.toLowerCase().includes("+json.dumps(text.lower())+")"))
            print("OK", text.encode("ascii","replace"), flush=True)
        except TimeoutError:
            print(str(js("document.body?.innerText")).encode("ascii","replace")[:1200])
            raise

    def click(selector):
        wait_for(lambda: js("!!document.querySelector("+json.dumps(selector)+")"))
        js("document.querySelector("+json.dumps(selector)+").click()")

    def enter(selector, text):
        js("(()=>{const el=document.querySelector("+json.dumps(selector)+");"
           "Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el),'value').set.call(el,"
           +json.dumps(text)+");el.dispatchEvent(new Event('input',{bubbles:true}))})()")

    def page(name):
        click(f'nav a[href="/{name}"]')

    def cdp(method,**params):
        ws.send(json.dumps(dict(id=2,method=method,params=params)))
        while True:
            r=json.loads(ws.recv(timeout=10))
            if r.get("id")==2:
                return r["result"]
    def size(width):
        cdp("Emulation.setDeviceMetricsOverride",width=width,height=910,deviceScaleFactor=1,mobile=False)
        time.sleep(.4)
    def capture(name):
        import base64
        folder=Path("../docs/qa/phase9a")
        folder.mkdir(parents=True,exist_ok=True)
        (folder/(name+".jpg")).write_bytes(base64.b64decode(cdp("Page.captureScreenshot",format="jpeg",quality=78)["data"]))
    js("location.href='http://127.0.0.1:5187/'")
    see("Create account")
    size(1440)
    capture("welcome")
    size(390)
    assert js("document.documentElement.scrollWidth<=innerWidth")
    capture("welcome-mobile")
    size(1440)
    js("location.href='http://127.0.0.1:5187/login'")
    click("details summary")
    see("Demo login key")
    enter("input[name=key]",secret)
    click(".auth-submit")
    see("50,000")
    see("Sharma Electronics")
    size(1440)
    capture("overview")
    for language,code in [("Hindi","hi"),("Kannada","kn"),("English","en")]:
        js("(()=>{let e=document.querySelector('.topbar select');e.value='"+language+"';e.dispatchEvent(new Event('change',{bubbles:true}))})()")
        wait_for(lambda:js("document.documentElement.lang") == code)
        for theme in ["dark","light"]:
            if js("document.documentElement.dataset.theme")!=theme:
                click(".theme-toggle")
            wait_for(lambda:js("document.documentElement.dataset.theme")==theme)
            for width in [1920,1440,1280,768,390]:
                size(width)
                assert js("document.documentElement.scrollWidth<=innerWidth && !!document.querySelector('.launcher')"),(width,language,theme)
                if (code,theme,width) in [("kn","light",390),("hi","dark",768),("en","light",1440)]:
                    capture(f"{code}-{theme}-{width}")
    print("30 dashboard combinations passed",flush=True)
    size(1440)
    click(".launcher")
    time.sleep(.4)
    capture("munshi")
    enter(".popup textarea","record payment")
    click('.popup form button[aria-label="Send message"]')
    wait_for(lambda:js("document.querySelector('.pay select')?.options.length>1"))
    js("document.querySelector('.pay select').selectedIndex=1")
    enter(".pay input[name=amount]","1")
    enter(".pay input[name=reference]","QA-PENDING-001")
    click(".pay form button")
    see("Confirm entry")
    click(".pay .button-primary")
    see("Payment recorded")
    click(".launcher")
    page("assistant")
    see("Munshi")
    wait_for(lambda:js("!!document.querySelector('textarea')"))
    enter("textarea", "Upcoming cash shortage?")
    click(".send-button")
    for text in ("12,000", "70,000", "8,000", "15,000", "7,000", "2,500"):
        see(text)
    click(".launcher")
    enter(".popup textarea","Prepare a customer payment reminder")
    click('.popup form button[aria-label="Send message"]')
    wait_for(lambda:js("location.pathname==='/recovery'"))
    see("Draft for approval")
    wait_for(lambda:js("document.querySelector('#reminders')?.options.length>1"))
    for idx in range(1,1+min(80,js("document.querySelector('#reminders').options.length-1"))):
        js("(()=>{let e=document.querySelector('#reminders');e.selectedIndex="+str(idx)+";e.dispatchEvent(new Event('change',{bubbles:true}))})()")
        if js("document.body.innerText.includes('Consent recorded')"):
            break
    see("Consent recorded")
    click(".schedule details summary")
    see("Customer payment history")
    click(".schedule .row button")
    see("Call simulation")
    enter(".schedule input[placeholder]","Main paanch din baad payment karunga")
    click(".schedule .wide.stack button")
    click(".schedule .wide.stack button:nth-of-type(2)")
    wait_for(lambda:js("!!document.querySelector('#reminder-when').value"))
    click(".schedule > button")
    wait_for(lambda:js("!!document.querySelector('time') && !document.querySelector('.schedule')"))
    click("time ~ button")
    see("cancelled")
    click("tbody button")
    see("Unsent")
    page("approvals")
    see("Unsent")
    click(".activity-row button")
    see("approved")
    page("reconciliation")
    see("2,500")
    click("tbody button")
    see("Settlement evidence")
    see("DEMO-SH-invoice-0547-payment")
    see("Save review")
    assert js("!document.querySelector('select[name=decision] option[value=matched]')")
    page("security")
    see("4,999")
    js("[...document.querySelectorAll('tbody tr')].find(r=>r.innerText.includes('4,999')).querySelector('button').click()")
    see("Check for reuse")
    see("no ledger match")
    enter("input[name=ref]","unverified-demo")
    enter("input[name=amount]","4999")
    click("form button")
    see("unverified-demo")
    page("growth")
    see("Product profitability")
    see("Performance comparisons")
    see("5,28,288.17")
    click(".filter-toolbar button")
    see("deterministic")
    page("voice")
    see("Editable transcript")
    enter("textarea","बकाया कितना है?")
    js("const sel=document.querySelector('.voice-controls select');sel.value='Hindi';sel.dispatchEvent(new Event('change',{bubbles:true}))")
    click(".voice-transcript button")
    see("संभावित वसूली")
    page("assistant")
    click(".assistant-toolbar-actions button")
    see("बकाया")
    page("reports")
    see("Multilingual Voice Assistant")
    page("finance")
    see("Customers")
    see("Next")
    page("transactions")
    see("Next")
    click('a[href="/settings"]')
    see("Synthetic ledger only")
    for route in ["assistant","finance","recovery","reconciliation","security","growth","voice","transactions","reports","approvals","settings"]:
        page(route)
        wait_for(lambda:js("!!document.querySelector('.page-container :is(.panel,.assistant-workspace)')"))
        size(390)
        if not js("document.documentElement.scrollWidth<=innerWidth"):
            raise AssertionError((route,js("document.documentElement.scrollWidth")))
        if route in ("assistant","recovery"):
            capture(route+"-mobile")
        assert js("!!document.querySelector('.launcher')")
    size(1440)
    click(".launcher")
    enter(".popup textarea","Change language to Hindi")
    click('.popup form button[aria-label="Send message"]')
    see("Save changes")
    js("[...document.querySelectorAll('.popup button')].find(e=>e.innerText.includes('Hindi')).click()")
    wait_for(lambda:js("document.documentElement.lang==='hi'"))
    click(".launcher")
    js("location.reload()")
    wait_for(lambda:js("document.querySelector('.topbar select')?.value==='Hindi'"))
    for lang,code in [("Hindi","hi"),("Kannada","kn"),("English","en")]:
        js("(()=>{let e=document.querySelector('.topbar select');e.value='"+lang+"';e.dispatchEvent(new Event('change',{bubbles:true}))})()")
        wait_for(lambda:js("document.documentElement.lang")==code)
        for route in ["finance","recovery","reconciliation","security","growth","voice"]:
            page(route)
            wait_for(lambda:js("location.pathname==='/"+route+"' && !!document.querySelector('.page-container .panel')"))
            for width in (1440,390):
                size(width)
                assert js("document.documentElement.scrollWidth<=innerWidth && !!document.querySelector('.launcher')"),(lang,route,width)
    print("36 agent route, language and viewport checks passed",flush=True)
    size(1440)
    click(".app-footer button")
    click("details summary")
    see("Demo login key")
    js("const shop=document.querySelector('details select');shop.value='1';shop.dispatchEvent(new Event('change',{bubbles:true}))")
    see("owner+gf")
    enter("input[name=key]", secret)
    click(".auth-submit")
    see("Gupta Fashion Store")
    wait_for(lambda:js("!!document.querySelector('.topbar select')"))
    js("(()=>{let e=document.querySelector('.topbar select');e.value='English';e.dispatchEvent(new Event('change',{bubbles:true}))})()")
    wait_for(lambda:js("document.documentElement.lang")=="en")
    see("Cash balance")
    page("reports")
    see("No runs yet")
    click(".app-footer button")
    click('a[href="/register"]')
    see("Personal details")
    password=secrets.token_urlsafe(24)
    email="owner@example.com"
    for name,value in dict(name="Test Owner",phone="9876543210",email=email,password=password,confirm=password).items():
        enter(f"input[name={name}]",value)
    click(".access-card form button")
    see("Business name")
    for name in ("shop","category","nature","address","city"):
        enter(f"input[name={name}]","Sample Store")
    click(".access-card form button")
    see("Personalize")
    click(".access-card form button")
    see("Sample Store")
    click(".user-button")
    see("Change picture")
    enter("dialog input[name=shop]","Changed Store")
    click("dialog form button")
    see("Changed Store")
    js("""(()=>{const c=document.createElement('canvas');c.toBlob(b=>{let d=new DataTransfer();d.items.add(new File([b],'demo.png',{type:'image/png'}));let f=document.querySelector('input[type=file]'); f.files=d.files;f.dispatchEvent(new Event('change',{bubbles:true}))})})()""")
    see("Remove picture")
    click("dialog .icon-button")
    time.sleep(.45)
    click(".app-footer button")
    see("Sign in")
    enter("input[name=email]",email)
    enter("input[name=password]",password)
    click(".access-card form button")
    see("Changed Store")
    wait_for(lambda:js("!!document.querySelector('.user-button img')"))
    print("Owner registration, edit, avatar and re-login passed")


def main(walk=walkthrough):
    processes = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        temp = Path(folder)
        secret = secrets.token_urlsafe(40)
        db = temp / "demo.db"
        with sqlite3.connect("file:data/arthos.db?mode=ro", uri=True) as source, sqlite3.connect(db) as dest:
            source.backup(dest)
        dest.close()
        source.close()
        subprocess.run([sys.executable,"-m","alembic","upgrade","head"],check=True,
                       env={**os.environ,"ARTHOS_DATABASE_URL":"sqlite:///"+db.as_posix()})
        try:
            def start(command, cwd=".", **env):
                processes.append(subprocess.Popen(command, cwd=cwd, env={**os.environ, **env},
                    creationflags=subprocess.CREATE_NO_WINDOW, stdout=subprocess.DEVNULL))

            start([sys.executable,"-m","uvicorn","app.main:app","--port","8019","--log-level","warning"],
                  ARTHOS_DATABASE_URL="sqlite:///"+db.as_posix(), ARTHOS_DEMO_LOGIN_SECRET=secret,
                  ARTHOS_CORS_ORIGINS='["http://127.0.0.1:5187"]',GEMINI_API_KEY="", GEMINI_MODEL="", SARVAM_API_KEY="")
            start(["node","node_modules/vite/bin/vite.js","--host","127.0.0.1","--port","5187","--strictPort","--bypass-lock"],
                  "../frontend", VITE_API_BASE_URL="http://127.0.0.1:8019/api/v1")
            for url in ("http://127.0.0.1:8019/ready","http://127.0.0.1:5187/"):
                wait_for(lambda: urlopen(url, timeout=2).status == 200)
                assert all(p.poll() is None for p in processes)
            start([r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe","--headless",
                   "--no-first-run","--disable-background-networking","--disable-sync","--window-size=1440,1080",
                   "--user-data-dir="+folder,"--remote-debugging-port=0","about:blank"])
            port = wait_for(lambda:(temp/"DevToolsActivePort").read_text().splitlines()[0])
            tabs = json.load(urlopen(f"http://127.0.0.1:{port}/json"))
            with connect(next(t["webSocketDebuggerUrl"] for t in tabs if t["type"]=="page"),
                         max_size=10**7) as ws:
                walk(ws, secret)
        finally:
            for p in reversed(processes):
                if p.poll() is None:
                    p.terminate()
                    p.wait(10)


if __name__ == "__main__":
    main()
