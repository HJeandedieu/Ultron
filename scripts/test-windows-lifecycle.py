"""Non-destructive Windows acceptance checks; all app data is temporary."""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
import threading
import time
import urllib.request

import psutil
from websockets.sync.client import connect


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", default=str(Path(os.environ["LOCALAPPDATA"]) / "Ultron/ultron.exe"))
    parser.add_argument("--report", required=True)
    parser.add_argument("--require-csp", action="store_true")
    args = parser.parse_args()
    exe = Path(args.exe).resolve(strict=True)
    for process in psutil.process_iter(["name"]):
        if (process.info["name"] or "").lower() in {"ultron.exe", "ultron-backend.exe"}:
            raise RuntimeError("Close Ultron and its development backend before testing.")
    data = Path(tempfile.mkdtemp(prefix="ultron-acceptance-"))
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    report = {"executable": str(exe), "sha256": hashlib.sha256(exe.read_bytes()).hexdigest(), "tests": []}
    process = None
    pages = []
    diagnostic_port = 0
    launch_logs = []
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
    user32.GetWindowTextW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int]
    user32.PostMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]

    def record(name, **result):
        report["tests"].append({"name": name, **result})
        print(name, json.dumps(result), flush=True)

    def wait(condition, timeout=20):
        started = time.monotonic()
        last_error = None
        while time.monotonic() - started < timeout:
            try:
                result = condition()
                if result:
                    return result
            except Exception as error:
                last_error = str(error)
            time.sleep(0.1)
        raise RuntimeError(f"Condition timed out: {last_error}")

    def backends():
        owned = []
        for child in psutil.process_iter(["name"]):
            try:
                if child.info["name"].lower() == "ultron-backend.exe" and child.environ().get("APPDATA") == str(data):
                    owned.append(child)
            except psutil.Error:
                pass
        return owned

    class Page:
        def __init__(self, label="dashboard"):
            with opener.open(f"http://127.0.0.1:{diagnostic_port}/json/list", timeout=2) as response:
                targets = json.load(response)
            target = next(t for t in targets if t.get("type") == "page"
                          and "tauri.localhost" in t.get("url", "")
                          and (("window=hud" in t.get("url", "")) == (label == "hud")))
            self.context = connect(target["webSocketDebuggerUrl"], proxy=None)
            self.socket = self.context.__enter__()
            self.sequence = 0
            pages.append(self)

        def evaluate(self, expression):
            self.sequence += 1
            self.socket.send(json.dumps({"id": self.sequence, "method": "Runtime.evaluate", "params": {
                "expression": expression, "returnByValue": True, "awaitPromise": True}}))
            while True:
                response = json.loads(self.socket.recv())
                if response.get("id") == self.sequence:
                    if "error" in response or "exceptionDetails" in response.get("result", {}):
                        raise RuntimeError(str(response))
                    return response.get("result", {}).get("result", {}).get("value")

    def release_pages():
        for page in pages:
            try:
                page.context.__exit__(None, None, None)
            except Exception:
                pass
        pages.clear()

    def launch():
        nonlocal diagnostic_port
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            diagnostic_port = listener.getsockname()[1]
        environment = os.environ.copy()
        environment.update(APPDATA=str(data), LOCALAPPDATA=str(data),
                           WEBVIEW2_USER_DATA_FOLDER=str(data / "webview"),
                           WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS=f"--remote-debugging-port={diagnostic_port} --remote-debugging-address=127.0.0.1")
        launched = subprocess.Popen([str(exe)], cwd=exe.parent, env=environment, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, text=True, creationflags=0x08000000)
        def drain_output():
            for line in launched.stdout:
                if any(word in line for word in ("panicked", "error", "failed", "ERROR")):
                    launch_logs.append(line.strip())
        threading.Thread(target=drain_output, daemon=True).start()
        return launched

    def close(label):
        started = time.monotonic()
        matches = []

        @ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_ssize_t)
        def visit(hwnd, _):
            pid = ctypes.c_ulong()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            title = ctypes.create_unicode_buffer(256)
            user32.GetWindowTextW(hwnd, title, 256)
            if pid.value == process.pid and title.value == "Ultron Control Center":
                matches.append(hwnd)
                if not user32.PostMessageW(hwnd, 0x0112, 0xF060, 0):
                    raise RuntimeError("Could not send native Close")
            return 1

        user32.EnumWindows.argtypes = [type(visit), ctypes.c_ssize_t]
        user32.EnumWindows(visit, 0)
        assert len(matches) == 1, "Expected one test dashboard"
        process.wait(timeout=12)
        time.sleep(0.5)
        remaining = len(backends())
        record(label, exit_code=process.returncode, seconds=round(time.monotonic() - started, 3), remaining_backends=remaining)
        assert process.returncode == 0 and remaining == 0
        release_pages()
        def webviews_closed():
            for child in psutil.process_iter(["name"]):
                try:
                    if (child.info["name"] or "").lower() == "msedgewebview2.exe" and child.environ().get("APPDATA") == str(data):
                        return False
                except psutil.Error:
                    pass
            return True
        wait(webviews_closed, timeout=15)
        time.sleep(1)

    def toggle_hud():
        for key in (0x11, 0x10, 0x20):
            user32.keybd_event(key, 0, 0, 0)
            time.sleep(0.05)
        for key in (0x20, 0x10, 0x11):
            user32.keybd_event(key, 0, 2, 0)
            time.sleep(0.05)
        time.sleep(0.5)

    connection = "const c=await window.__TAURI_INTERNALS__.invoke('get_backend_connection');"
    history = "(async()=>{" + connection + "return await (await fetch(c.baseUrl+'/api/logs',{headers:{'X-Ultron-Token':c.sessionToken}})).json()})()"
    try:
        expected_theme = "light"
        for trial in range(3):
            started = time.monotonic()
            process = launch()
            page = wait(Page)
            wait(lambda: "Welcome back" in (page.evaluate("document.body.innerText") or ""))
            wait(lambda: "Live updates: connected" in page.evaluate("document.body.innerText"))
            wait(lambda: page.evaluate("localStorage.getItem('ultron-theme')") == expected_theme)
            duration = round(time.monotonic() - started, 3)
            record(f"startup_{trial + 1}", seconds=duration, within_10_seconds=duration <= 10)
            assert duration <= 10, "Startup exceeded target"
            actual_theme = page.evaluate("document.documentElement.classList.contains('dark') ? 'dark' : 'light'")
            saved_theme = page.evaluate("localStorage.getItem('ultron-theme')")
            record(f"theme_{trial + 1}", actual=actual_theme, saved=saved_theme, origin=page.evaluate("location.origin"))
            assert actual_theme == expected_theme, f"Theme preference did not survive reopening: expected {expected_theme}, actual {actual_theme}, saved {saved_theme}"
            if trial == 0:
                page.evaluate("document.querySelector('button[aria-label=Settings]').click()")
                wait(lambda: page.evaluate("!!document.querySelector('input[value=dark]')"))
                page.evaluate("document.querySelector('input[value=dark]').click()")
                wait(lambda: page.evaluate("localStorage.getItem('ultron-theme')==='dark'"))
                expected_theme = "dark"
                wait(lambda: page.evaluate("(async()=>await window.__TAURI_INTERNALS__.invoke('read_theme'))()") == "dark")
            close(f"normal_close_{trial + 1}")

        process = launch()
        page = wait(Page)
        wait(lambda: "Welcome back" in (page.evaluate("document.body.innerText") or ""))
        unauthorized = page.evaluate("(async()=>{" + connection + "return (await fetch(c.baseUrl+'/api/logs')).status})()")
        assert unauthorized == 401
        record("backend_authentication", missing_token_rejected=True)
        if args.require_csp:
            policy = page.evaluate("(async()=> (await fetch(location.href)).headers.get('content-security-policy'))()")
            assert policy and "object-src 'none'" in policy and "unsafe-eval" not in policy
            page.evaluate("window.__policyViolations=[];document.addEventListener('securitypolicyviolation',e=>window.__policyViolations.push(e.effectiveDirective));fetch('https://example.invalid/',{signal:AbortSignal.timeout(2000)}).catch(()=>{});")
            wait(lambda: page.evaluate("window.__policyViolations.includes('connect-src')"))
            record("production_csp", present=True, external_connection_blocked=True)

        result = page.evaluate("(async()=>{" + connection + "return await (await fetch(c.baseUrl+'/api/command',{method:'POST',headers:{'X-Ultron-Token':c.sessionToken,'Content-Type':'application/json'},body:JSON.stringify({prompt:'Check system status',surface:'dashboard'})})).json()})()")
        assert result["status"] == "success"
        before = [row["command_id"] for row in page.evaluate(history) if row.get("command_id")]
        owned = backends()
        assert len(owned) == 1
        old_pid = owned[0].pid
        owned[0].kill()
        owned[0].wait(timeout=5)
        wait(lambda: page.evaluate("[...document.querySelectorAll('button')].some(b=>b.textContent.includes('Recover local service'))"))
        page.evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent.includes('Recover local service')).click()")
        wait(lambda: "Live updates: connected" in page.evaluate("document.body.innerText") and len(backends()) == 1)
        after = [row["command_id"] for row in page.evaluate(history) if row.get("command_id")]
        assert before == after and backends()[0].pid != old_pid
        record("backend_recovery", replaced_backend=True, no_command_resubmission=True)

        hud = wait(lambda: Page("hud"))
        wait(lambda: hud.evaluate("!!document.querySelector('#commandPrompt')"))
        assert hud.evaluate("document.documentElement.classList.contains('dark')")
        hud.evaluate("""window.__realFetch=window.fetch; window.__commandRequests=0;
            window.fetch=async function(url,options){
              if(String(url).endsWith('/api/command')){
                window.__commandRequests++;
                await window.__realFetch.call(window,url,options);
                return new Promise((resolve,reject)=>{
                  const abort=()=>reject(new DOMException('Controlled lost response','AbortError'));
                  if(options.signal.aborted) abort(); else options.signal.addEventListener('abort',abort,{once:true});
                });
              }
              return window.__realFetch.call(window,url,options);
            };
            const input=document.querySelector('#commandPrompt');
            Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(input,'Check system status');
            input.dispatchEvent(new Event('input',{bubbles:true}));""")
        wait(lambda: hud.evaluate("!document.querySelector('button[aria-label=\"Run command\"]').disabled"))
        timeout_started = time.monotonic()
        hud.evaluate("document.querySelector('form').requestSubmit();document.querySelector('form').requestSubmit()")
        wait(lambda: "Outcome unknown" in hud.evaluate("document.body.innerText"), timeout=8)
        timeout_seconds = round(time.monotonic() - timeout_started, 3)
        hud.evaluate("document.querySelector('form').requestSubmit()")
        assert hud.evaluate("window.__commandRequests") == 1
        assert hud.evaluate("document.querySelector('button[aria-label=\"Run command\"]').disabled")
        hud.evaluate("window.fetch=window.__realFetch")
        toggle_hud()
        wait(lambda: hud.evaluate("window.__TAURI_INTERNALS__.invoke('plugin:window|is_visible',{label:'hud'})"))
        hud.evaluate("document.querySelector('button[aria-label=\"Hide HUD\"]').click()")
        wait(lambda: not hud.evaluate("window.__TAURI_INTERNALS__.invoke('plugin:window|is_visible',{label:'hud'})"))
        time.sleep(0.5)
        toggle_hud()
        wait(lambda: hud.evaluate("window.__TAURI_INTERNALS__.invoke('plugin:window|is_visible',{label:'hud'})"))
        assert "Outcome unknown" in hud.evaluate("document.body.innerText")
        hud.evaluate("window.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}))")
        wait(lambda: not hud.evaluate("window.__TAURI_INTERNALS__.invoke('plugin:window|is_visible',{label:'hud'})"))
        after_hud = [row["command_id"] for row in page.evaluate(history) if row.get("command_id")]
        assert len(after_hud) == len(after) + 1
        record("hud_controlled_timeout", seconds=timeout_seconds, one_request=True,
               saved_once=True, resubmission_blocked=True, unknown_preserved_after_reopen=True,
               dark_theme_synchronized=True)

        page.evaluate("(async()=>{" + connection + "window.__commandInFlight=true;fetch(c.baseUrl+'/api/command',{method:'POST',headers:{'X-Ultron-Token':c.sessionToken,'Content-Type':'application/json'},body:JSON.stringify({prompt:'Check system status',surface:'dashboard'})}).finally(()=>window.__commandInFlight=false)})()")
        time.sleep(0.2)
        assert page.evaluate("window.__commandInFlight")
        close("close_during_command")
        process = launch()
        wait(backends)
        close("close_during_startup")
        process = launch()
        page = wait(Page)
        wait(lambda: "Welcome back" in (page.evaluate("document.body.innerText") or ""))
        rows = page.evaluate(history)
        assert any(row.get("command_id") == result["command_id"] for row in rows)
        record("history_and_theme_persistence", completed_command_preserved=True,
               dark_theme_preserved=page.evaluate("document.documentElement.classList.contains('dark')"))
        assert page.evaluate("document.documentElement.classList.contains('dark')")
        close("final_close")
        report["passed"] = True
    except Exception as error:
        report["passed"] = False
        report["error"] = str(error)
        report["diagnostic_errors"] = launch_logs[-10:]
        report["process_exit_code"] = process.poll() if process else None
        if pages:
            try:
                report["last_screen"] = pages[-1].evaluate("document.body.innerText")
            except Exception:
                pass
        raise
    finally:
        release_pages()
        if process and process.poll() is None:
            process.kill()
            process.wait()
        for child in backends():
            try:
                child.kill()
                child.wait(timeout=5)
            except psutil.Error:
                pass
        time.sleep(2)
        if data.resolve().parent == Path(tempfile.gettempdir()).resolve() and data.name.startswith("ultron-acceptance-"):
            try:
                shutil.rmtree(data)
            except PermissionError:
                report["retained_temporary_directory"] = str(data)
        destination = Path(args.report)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
