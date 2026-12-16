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
            wait_for(lambda: js("document.body?.innerText.includes("+json.dumps(text)+")"))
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

    js("location.href='http://127.0.0.1:5173/login'")
    see("Demo login key")
    enter("input[name=key]",secret)
    click(".auth-submit")
    see("50,000")
    see("Sharma Electronics")
    page("assistant")
    see("ArthOS Assistant")
    enter("textarea", "Upcoming cash shortage?")
    click(".send-button")
    for text in ("12,000", "70,000", "8,000", "15,000", "7,000", "2,500"):
        see(text)
    page("recovery")
    see("Draft for approval")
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
    click(".app-footer button")
    see("Demo login key")
    js("const shop=document.querySelector('select');shop.value='1';shop.dispatchEvent(new Event('change',{bubbles:true}))")
    see("owner+gf")
    enter("input[name=key]", secret)
    click(".auth-submit")
    see("Gupta Fashion Store")
    see("Cash balance")
    page("reports")
    see("No runs yet")


def main():
    processes = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        temp = Path(folder)
        secret = secrets.token_urlsafe(40)
        db = temp / "demo.db"
        with sqlite3.connect("file:data/arthos.db?mode=ro", uri=True) as source, sqlite3.connect(db) as dest:
            source.backup(dest)
        dest.close()
        source.close()
        try:
            def start(command, cwd=".", **env):
                processes.append(subprocess.Popen(command, cwd=cwd, env={**os.environ, **env},
                    creationflags=subprocess.CREATE_NO_WINDOW, stdout=subprocess.DEVNULL))

            start([sys.executable,"-m","uvicorn","app.main:app","--port","8019","--log-level","warning"],
                  ARTHOS_DATABASE_URL="sqlite:///"+db.as_posix(), ARTHOS_DEMO_LOGIN_SECRET=secret,
                  GEMINI_API_KEY="", GEMINI_MODEL="")
            start(["node","node_modules/vite/bin/vite.js","--host","127.0.0.1","--strictPort"],
                  "../frontend", VITE_API_BASE_URL="http://127.0.0.1:8019/api/v1")
            for url in ("http://127.0.0.1:8019/ready","http://127.0.0.1:5173/"):
                wait_for(lambda: urlopen(url, timeout=2).status == 200)
                assert all(p.poll() is None for p in processes)
            start([r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe","--headless",
                   "--no-first-run","--disable-background-networking","--disable-sync","--window-size=1440,1080",
                   "--user-data-dir="+folder,"--remote-debugging-port=0","about:blank"])
            port = wait_for(lambda:(temp/"DevToolsActivePort").read_text().splitlines()[0])
            tabs = json.load(urlopen(f"http://127.0.0.1:{port}/json"))
            with connect(next(t["webSocketDebuggerUrl"] for t in tabs if t["type"]=="page"),
                         max_size=10**7) as ws:
                walkthrough(ws, secret)
        finally:
            for p in reversed(processes):
                if p.poll() is None:
                    p.terminate()
                    p.wait(10)


if __name__ == "__main__":
    main()
