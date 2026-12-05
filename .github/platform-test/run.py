"""Platform test of one Sniff installer on a GitHub runner (Windows or macOS). Used by .github/workflows/platform-test.yml.

    python run.py hw --out DIR                                   # the runner's hardware only
    python run.py installer --installer FILE --label NAME --docs DIR --out DIR

`installer` installs from the real installer, launches the app like a user, and times first run, indexing, search, ask,
the MCP server and the uninstall. Every phase is wrapped: a failure is recorded in result.json (failures) and the next
phase still runs. Standard library only, so it needs no environment. Wall-clock seconds, measured on the runner."""
import argparse
import json
import os
import platform
import queue
import shutil
import statistics
import subprocess
import sys
import threading
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

WIN, MAC = sys.platform == "win32", sys.platform == "darwin"
API = "http://127.0.0.1:8765"
R: dict = {"failures": [], "phases": {}}
OUT = Path(".")


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def run(cmd, **kw):
    kw.setdefault("capture_output", True)
    kw.setdefault("text", True)
    return subprocess.run(cmd, **kw)


def phase(name):
    """Run the function; record its seconds, and its error instead of raising."""
    def deco(fn):
        def wrapped(*a, **k):
            log(f"== {name}")
            t = time.monotonic()
            try:
                return fn(*a, **k)
            except Exception as e:
                log(f"FAILED {name}: {e!r}")
                R["failures"].append({"phase": name, "error": repr(e), "trace": traceback.format_exc()[-1500:]})
            finally:
                R["phases"][name] = round(time.monotonic() - t, 2)
                save()
        return wrapped
    return deco


def save():
    (OUT / "result.json").write_text(json.dumps(R, indent=2, default=str), encoding="utf-8")


def api(method, path, body=None, timeout=30):
    """(status, parsed json or text, seconds)"""
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json"})
    t = time.perf_counter()  # Windows monotonic() ticks every 15.6 ms
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw, status = r.read().decode("utf-8", "replace"), r.status
    except urllib.error.HTTPError as e:
        raw, status = e.read().decode("utf-8", "replace"), e.code
    dt = time.perf_counter() - t
    try:
        return status, json.loads(raw), dt
    except ValueError:
        return status, raw, dt


def poll(fn, timeout, every=0.5):
    """Seconds until fn() is truthy, or None on timeout."""
    t = time.monotonic()
    while time.monotonic() - t < timeout:
        try:
            if fn():
                return time.monotonic() - t
        except Exception:
            pass
        time.sleep(every)
    return None


def tree_size(p: Path) -> int:
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file() and not f.is_symlink()) if p.exists() else 0


def hardware() -> dict:
    h = {"os": platform.platform(), "machine": platform.machine(), "cores": os.cpu_count(),
         "image": f"{os.environ.get('ImageOS', '')} {os.environ.get('ImageVersion', '')}".strip()}
    if WIN:
        ps = lambda q: run(["powershell", "-NoProfile", "-Command", q]).stdout.strip()
        h["cpu"] = ps("(Get-CimInstance Win32_Processor | Select-Object -First 1).Name")
        h["ram_gb"] = round(int(ps("(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory")) / 2**30, 1)
        h["screen"] = ps("Add-Type -AssemblyName System.Windows.Forms; $b=[System.Windows.Forms.SystemInformation]::VirtualScreen; \"$($b.Width)x$($b.Height)\"")
    elif MAC:
        h["cpu"] = run(["sysctl", "-n", "machdep.cpu.brand_string"]).stdout.strip()
        h["ram_gb"] = round(int(run(["sysctl", "-n", "hw.memsize"]).stdout) / 2**30, 1)
        h["physical_cores"] = int(run(["sysctl", "-n", "hw.physicalcpu"]).stdout)
    return h


def shot(name: str, delay: float = 0) -> None:
    """Whole-screen PNG. Records whether the runner session could capture."""
    time.sleep(delay)
    dest = OUT / "screenshots" / f"{name}.png"
    dest.parent.mkdir(exist_ok=True)
    if WIN:
        ps = ("Add-Type -AssemblyName System.Windows.Forms,System.Drawing;"
              "$b=[System.Windows.Forms.SystemInformation]::VirtualScreen;"
              "$bmp=New-Object System.Drawing.Bitmap $b.Width,$b.Height;"
              "$g=[System.Drawing.Graphics]::FromImage($bmp);"
              "$g.CopyFromScreen($b.Location,[System.Drawing.Point]::Empty,$b.Size);"
              "$bmp.Save($env:SHOT,[System.Drawing.Imaging.ImageFormat]::Png)")
        p = run(["powershell", "-NoProfile", "-Command", ps], env={**os.environ, "SHOT": str(dest)})
    else:
        p = run(["screencapture", "-x", str(dest)])
    ok = dest.exists() and dest.stat().st_size > 0
    R.setdefault("screenshots", {})[name] = {"ok": ok, "bytes": dest.stat().st_size if ok else 0,
                                             "error": (p.stderr or p.stdout).strip()[-300:] if not ok else ""}
    log(f"screenshot {name}: {'ok' if ok else 'FAILED'} {R['screenshots'][name]['error']}")


def percentile(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(q * (len(xs) - 1))))]


# ---------------------------------------------------------------- install

def app_dir() -> Path:
    """The installed app folder (Windows: the folder of Sniff.exe, macOS: Sniff.app)."""
    if MAC:
        return Path("/Applications/Sniff.app")
    for base in (os.environ.get("LOCALAPPDATA", ""), os.environ.get("ProgramFiles", ""), os.environ.get("ProgramFiles(x86)", "")):
        if base and (Path(base) / "Sniff" / "Sniff.exe").exists():
            return Path(base) / "Sniff"
    raise FileNotFoundError("Sniff.exe not found under LOCALAPPDATA or Program Files")


def data_home() -> Path:
    return Path.home() / "Library" / "Application Support" / "Sniff" if MAC else Path(os.environ["LOCALAPPDATA"]) / "Sniff"


def backend_exe() -> Path:
    name = "sniff-backend.exe" if WIN else "sniff-backend"
    hits = list(app_dir().rglob(name))
    if not hits:
        raise FileNotFoundError(f"{name} not found in {app_dir()}")
    return hits[0]


@phase("install")
def install(installer: Path):
    R["installer"] = {"file": installer.name, "mb": round(installer.stat().st_size / 2**20, 1)}
    t = time.monotonic()
    if WIN:
        p = run([str(installer), "/S"])
        R["installer"]["exit_code"] = p.returncode
    else:
        mnt = Path("/tmp/sniff-dmg")
        mnt.mkdir(exist_ok=True)
        run(["hdiutil", "attach", "-nobrowse", "-readonly", "-mountpoint", str(mnt), str(installer)], check=True)
        try:
            run(["cp", "-R", str(mnt / "Sniff.app"), "/Applications/"], check=True)
        finally:
            run(["hdiutil", "detach", str(mnt)])
        run(["xattr", "-cr", "/Applications/Sniff.app"])
    R["installer"]["install_seconds"] = round(time.monotonic() - t, 2)
    if WIN:
        q = "$s=Get-AuthenticodeSignature $env:F; \"$($s.Status) | $($s.SignerCertificate.Subject)\""
        R["installer"]["signature"] = run(["powershell", "-NoProfile", "-Command", q], env={**os.environ, "F": str(installer)}).stdout.strip()
    else:
        sh = lambda c: (lambda p: (p.stdout + p.stderr).strip())(run(c, shell=True))
        R["installer"]["signature"] = sh("codesign -dvv /Applications/Sniff.app 2>&1 | grep -E 'Signature|TeamIdentifier|Authority'")
        R["installer"]["gatekeeper"] = sh("spctl -a -vv /Applications/Sniff.app 2>&1")
    d = app_dir()
    R["installer"].update(installed_to=str(d), installed_mb=round(tree_size(d) / 2**20, 1))
    try:
        R["installer"]["backend_exe"] = str(backend_exe())
    except FileNotFoundError as e:
        R["installer"]["backend_exe"] = str(e)


# ---------------------------------------------------------------- launch and first run

def mac_diagnostics():
    """The app did not start: what the system says about it, for the write-up."""
    def sh(c):
        p = run(c, shell=True, timeout=120)
        return f"$ {c}\n{p.stdout}{p.stderr}\n"
    app = "/Applications/Sniff.app"
    support = "~/Library/Application\\ Support"
    out = [sh("ps aux | grep -i -E 'sniff|llama' | grep -v grep"), sh(f"file {app}/Contents/MacOS/*"),
           sh(f"codesign -dvv {app} 2>&1 | head -20"), sh(f"spctl -a -vv {app}"), sh(f"xattr -lr {app} | head"),
           sh(f"ls -la ~/Library/Logs/DiagnosticReports {support} 2>&1 | head -30"),
           sh("log show --last 4m --style compact --predicate 'process == \"Sniff\" OR process == \"sniff-backend\" OR "
              "process == \"launchservicesd\" OR process == \"amfid\" OR eventMessage CONTAINS \"Sniff\"' 2>&1 | tail -60"),
           sh(f"(perl -e 'alarm 15; exec @ARGV' {app}/Contents/MacOS/Sniff 2>&1 | head -40); ls {support}/Sniff 2>&1 | head")]
    (OUT / "mac-diagnostics.txt").write_text("\n".join(out), encoding="utf-8")
    shot("01b-after-timeout")


def launch():
    if MAC:
        p = run(["open", "-a", "Sniff"])
        r = R.setdefault("first_run", {})["open_result"] = {"rc": p.returncode, "out": (p.stdout + p.stderr).strip()[-300:]}
        if p.returncode:  # shell-copied apps are not in Launch Services yet on a runner (Finder registers a dragged one): register, retry
            lsr = "/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister"
            run([lsr, "-f", "/Applications/Sniff.app"])
            p = run(["open", "-a", "Sniff"])
            r["retry_after_lsregister"] = {"rc": p.returncode, "out": (p.stdout + p.stderr).strip()[-300:]}
        return p
    if WIN:
        # the runner's own console window covers the desktop: minimise it so the screenshots show the app
        run(["powershell", "-NoProfile", "-Command", "(New-Object -ComObject Shell.Application).MinimizeAll()"])
        return subprocess.Popen([str(app_dir() / "Sniff.exe")], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


@phase("first_run")
def first_run():
    f = R.setdefault("first_run", {})
    t0 = time.monotonic()
    launch()
    up = poll(lambda: api("GET", "/setup", timeout=2)[0] == 200, 120, 0.2)
    f["launch_to_backend_seconds"] = round(time.monotonic() - t0, 2) if up is not None else None
    if up is None:
        shot("01-launch")
        if MAC:
            mac_diagnostics()
        raise RuntimeError("the back end did not answer GET /setup within 120 s")
    f["setup_at_launch"] = api("GET", "/setup")[1]
    shot("01-launch", delay=3)
    t1 = time.monotonic()
    api("POST", "/setup/download")
    samples = []

    def done():
        s = api("GET", "/setup", timeout=5)[1]
        samples.append((round(time.monotonic() - t1, 1), sum(m["have"] for m in s["models"]), s.get("error")))
        return s["ready"]

    ok = poll(done, 900, 1)
    f["download_seconds"] = round(ok, 1) if ok is not None else None
    f["download_bytes"] = samples[-1][1] if samples else 0
    f["download_errors_seen"] = sorted({s[2] for s in samples if s[2]})[:5]
    f["download_samples"] = samples[::max(1, len(samples) // 40)]
    if ok is None:
        raise RuntimeError(f"the first-run download did not finish in 900 s: {samples[-1] if samples else None}")
    srv = poll(lambda: api("GET", "/setup", timeout=5)[1]["servers"], 180, 0.5)
    f["download_done_to_servers_seconds"] = round(srv, 1) if srv is not None else None
    f["launch_to_servers_seconds"] = round(time.monotonic() - t0, 1) if srv is not None else None
    f["setup_final"] = api("GET", "/setup")[1]
    shot("02-setup-done", delay=2)
    if srv is None:
        raise RuntimeError("the embedding server did not come up (servers stayed false for 180 s)")


# ---------------------------------------------------------------- indexing, search, ask

@phase("indexing")
def indexing(docs: Path):
    f = R["indexing"] = {}
    folder = Path.home() / "Documents" / "SniffTest"
    shutil.rmtree(folder, ignore_errors=True)
    shutil.copytree(docs, folder)
    n = sum(1 for p in folder.rglob("*") if p.is_file())
    f.update(folder=str(folder), files_on_disk=n)
    t0 = time.monotonic()
    status, body, _ = api("POST", "/watch", {"folder": str(folder)})
    f["watch_status"] = status
    if status != 200:
        raise RuntimeError(f"POST /watch -> {status} {str(body)[:300]}")
    series, marks = [], {}

    def tick():
        s = api("GET", "/index/status", timeout=10)[1]
        files, el = s["files"], round(time.monotonic() - t0, 1)
        series.append((el, files["found"], files["searchable"], files["read"], files["errors"], s.get("queued"), s.get("running")))
        if files["searchable"] >= 1:
            marks.setdefault("first_file_searchable_seconds", el)
        if files["found"] >= n and files["searchable"] + files["errors"] >= n:
            marks.setdefault("all_files_searchable_seconds", el)
        if "all_files_searchable_seconds" in marks and s.get("queued") == 0 and not s.get("running"):
            marks.setdefault("all_facts_read_seconds", el)
            return True
        return False

    poll(tick, 900, 0.5)
    f.update(marks)
    f["final"] = api("GET", "/index/status")[1]
    f["series"] = series[::max(1, len(series) // 60)]
    f["watch"] = api("GET", "/watch")[1]
    shot("03-indexed", delay=1)
    if "all_facts_read_seconds" not in marks:
        raise RuntimeError(f"indexing did not finish in 900 s: {f['final']}")


QUERIES = ["electricity bill", "passport", "fee voucher", "receipt", "insurance", "warranty", "tenancy agreement",
           "certificate", "due date", "bank statement"]


@phase("search")
def search():
    f = R["search"] = {"queries": {}}
    lat = []
    for q in QUERIES:
        times, hits = [], None
        for _ in range(3):
            st, body, dt = api("GET", "/search?" + urllib.parse.urlencode({"q": q}), timeout=60)
            times.append(dt * 1000)
            if hits is None:
                hits = {"status": st, "hits": len(body) if isinstance(body, list) else None,
                        "top": (body[0].get("title") or body[0].get("name")) if isinstance(body, list) and body else None}
        f["queries"][q] = {**hits, "ms": [round(x) for x in times]}
        lat += times
    f["n_requests"] = len(lat)
    f["p50_ms"], f["p95_ms"], f["max_ms"] = round(percentile(lat, .5)), round(percentile(lat, .95)), round(max(lat))
    f["queries_with_hits"] = sum(1 for v in f["queries"].values() if v["hits"])
    st, body, dt = api("POST", "/ask", {"question": "How much was my electricity bill?"}, timeout=120)
    f["ask"] = {"status": st, "seconds": round(dt, 2), "answer": (body.get("answer") if isinstance(body, dict) else str(body))[:600],
                "route": body.get("route") if isinstance(body, dict) else None}


# ---------------------------------------------------------------- MCP

@phase("mcp")
def mcp():
    f = R["mcp"] = {}
    exe = backend_exe()
    t0 = time.monotonic()
    err = open(OUT / "mcp-stderr.log", "w")
    p = subprocess.Popen([str(exe), "--mcp"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=err, text=True, bufsize=1)
    q: queue.Queue = queue.Queue()
    threading.Thread(target=lambda: [q.put(line) for line in p.stdout], daemon=True).start()

    def call(msg, want_id=None, timeout=60):
        p.stdin.write(json.dumps(msg) + "\n")
        p.stdin.flush()
        if want_id is None:
            return None
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            try:
                r = json.loads(q.get(timeout=1))
            except queue.Empty:
                continue
            if r.get("id") == want_id:
                return r
        raise TimeoutError(f"no reply to {msg['method']} in {timeout} s")

    try:
        r = call({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
            "protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "platform-test", "version": "1"}}}, 1)
        f["initialize_seconds"] = round(time.monotonic() - t0, 2)
        f["server"] = r.get("result", {}).get("serverInfo")
        call({"jsonrpc": "2.0", "method": "notifications/initialized"})
        r = call({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, 2)
        f["tools_list_seconds"] = round(time.monotonic() - t0, 2)
        f["tools"] = [t["name"] for t in r.get("result", {}).get("tools", [])]
        f["works"] = bool(f["tools"])
    finally:
        p.kill()
        err.close()


# ---------------------------------------------------------------- uninstall

def stop_app() -> list:
    """Stop the app the way a user can (Windows: end Sniff.exe alone, as a crash would; macOS: Quit) and return the
    helper processes still running afterwards, then stop everything."""
    left = []
    if WIN:
        run(["taskkill", "/F", "/IM", "Sniff.exe"])
        time.sleep(4)
        tl = run(["tasklist"]).stdout.lower()
        left = [n for n in ("sniff-backend.exe", "llama-server.exe") if n in tl]
        for n in ("Sniff.exe", "sniff-backend.exe", "llama-server.exe"):
            run(["taskkill", "/F", "/T", "/IM", n])
    else:
        run(["osascript", "-e", 'tell application "Sniff" to quit'])
        time.sleep(5)
        ps = run(["ps", "-axo", "command"]).stdout
        left = [n for n in ("sniff-backend", "llama-server") if any(n in l and "ps -axo" not in l for l in ps.splitlines())]
        for n in ("Sniff", "sniff-backend", "llama-server"):
            run(["pkill", "-f", n])
    time.sleep(1)
    return left


@phase("relaunch")
def relaunch():
    """The second start, with the models on disk: what the user sees every day."""
    f = R["relaunch"] = {"helpers_left_after_stopping_app": stop_app()}
    t0 = time.monotonic()
    p = launch()
    if MAC and p.returncode:
        raise RuntimeError(f"open -a failed: {p.stderr}")
    up = poll(lambda: api("GET", "/setup", timeout=2)[0] == 200, 120, 0.2)
    f["launch_to_backend_seconds"] = round(time.monotonic() - t0, 2) if up is not None else None
    srv = poll(lambda: api("GET", "/setup", timeout=5)[1]["servers"], 180, 0.2)
    f["launch_to_servers_seconds"] = round(time.monotonic() - t0, 2) if srv is not None else None
    f["setup"] = api("GET", "/setup")[1]
    shot("04-second-launch", delay=2)


def leftovers() -> list:
    """Anything with 'sniff' in its name or path in the places an app writes to."""
    roots = [Path.home() / "Library"] if MAC else [Path(os.environ[k]) for k in ("LOCALAPPDATA", "APPDATA") if k in os.environ]
    if WIN:
        roots += [Path(os.environ["APPDATA"]) / "Microsoft/Windows/Start Menu/Programs", Path.home() / "Desktop"]
    out = []
    for root in roots:
        if not root.exists():
            continue
        for dirpath, dirs, files in os.walk(root):
            depth = len(Path(dirpath).relative_to(root).parts)
            hit = [d for d in dirs + files if "sniff" in d.lower() or "pk.edu.nu" in d.lower()]
            for h in hit:
                p = Path(dirpath) / h
                out.append({"path": str(p), "mb": round(tree_size(p) / 2**20, 1) if p.is_dir() else round(p.stat().st_size / 2**20, 2)})
                if p.is_dir():
                    out[-1]["children"] = {c.name: round(tree_size(c) / 2**20, 1) if c.is_dir() else round(c.stat().st_size / 2**20, 2) for c in list(p.iterdir())[:20]}
            if depth >= 3:
                dirs[:] = []
            dirs[:] = [d for d in dirs if not ("sniff" in d.lower() or "pk.edu.nu" in d.lower())  # listed, not walked
                       and not os.path.isjunction(Path(dirpath) / d)]  # Windows' "Application Data" junction loops back
    if WIN:
        for key in (r"HKCU\Software\Microsoft\Windows\CurrentVersion\Run", r"HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall"):
            p = run(["reg", "query", key, "/s", "/f", "sniff", "/d"])
            out += [{"registry": key, "match": l.strip()} for l in p.stdout.splitlines() if "sniff" in l.lower()]
    return out


@phase("uninstall")
def uninstall():
    f = R["uninstall"] = {}
    d = app_dir()
    f["helpers_left_after_stopping_app"] = stop_app()
    # the data folders after this run, with their sizes (what a user's uninstall would have to deal with)
    f["data_before"] = {str(p): round(tree_size(p) / 2**20, 1) for p in [data_home()] if p.exists()}
    t = time.monotonic()
    if WIN:
        un = d / "uninstall.exe"
        f["uninstaller_exists"] = un.exists()
        run([str(un), "/S"])  # NSIS copies itself to %TEMP% and returns at once: wait until the program is gone
        gone = poll(lambda: not (d / "Sniff.exe").exists(), 120, 0.5)
        poll(lambda: run(["tasklist", "/FI", "IMAGENAME eq uninstall.exe"]).stdout.find("uninstall.exe") < 0, 60, 1)
        f["uninstall_seconds"] = round(time.monotonic() - t, 2)
        f["program_removed"] = gone is not None
    else:
        shutil.rmtree(d)
        f["uninstall_seconds"] = round(time.monotonic() - t, 2)
        f["program_removed"] = not d.exists()
    time.sleep(2)
    f["left_behind"] = leftovers()


def collect_logs():
    dest = OUT / "app-logs"
    for src in (data_home() / "logs",):
        if src.exists():
            shutil.copytree(src, dest, dirs_exist_ok=True)


def main():
    global OUT
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["hw", "installer"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--installer")
    ap.add_argument("--label", default="")
    ap.add_argument("--docs")
    a = ap.parse_args()
    OUT = Path(a.out)
    OUT.mkdir(parents=True, exist_ok=True)
    R["label"], R["runner"] = a.label, hardware()
    log(R["runner"])
    if a.mode == "hw":
        return save()
    install(Path(a.installer))
    if "installed_to" in R.get("installer", {}):
        first_run()
        if R.get("first_run", {}).get("setup_final", {}).get("ready"):  # models on disk; indexing reports it if the server is missing
            indexing(Path(a.docs))
            search()
        else:
            R["failures"].append({"phase": "indexing+search", "error": "skipped: the first-run download never finished"})
        mcp()
        relaunch()
        collect_logs()
        uninstall()
    save()
    log("failures:", [x["phase"] for x in R["failures"]])


if __name__ == "__main__":
    main()
