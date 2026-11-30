import base64, io, os, subprocess, tarfile, urllib.request
os.makedirs("prev", exist_ok=True); os.makedirs("out", exist_ok=True)
args = []
for f, flag in (("danger_history", "--prev-danger"), ("stations_daily", "--prev-stations"), ("bulletins", "--prev-bulletins")):
    try:
        open(f"prev/{f}.json", "wb").write(urllib.request.urlopen(f"https://keirplaice.github.io/snow-watch/data/{f}.json", timeout=60).read())
        args += [flag, f"prev/{f}.json"]
    except Exception as e:
        print("no prev", f, e)
import time as _t; _t0 = _t.time()
code = "import faulthandler, sys, runpy; faulthandler.dump_traceback_later(420, repeat=True); sys.argv = ['scripts/snow_fetch.py', 'out'] + sys.argv[1:]; runpy.run_path('scripts/snow_fetch.py', run_name='__main__')"
subprocess.run(["timeout", "1500", "python3", "-u", "-c", code] + args, check=True)
print("ELAPSED", round(_t.time() - _t0))
b = io.BytesIO()
with tarfile.open(fileobj=b, mode="w:gz") as t:
    t.add("out")
s = base64.b64encode(b.getvalue()).decode()
for i in range(0, len(s), 8000):
    print("B64:" + s[i:i + 8000])
import json as _j
for f in ("stations_daily", "wind_summary", "danger_now", "regional", "problems", "outlook", "mountain_forecast", "past_week", "avalanche_reports", "bulletins"):
    try:
        rows = _j.load(open(f"out/{f}.json"))
    except Exception as e:
        print("MISS", f, e); continue
    sel = [r for r in rows if str(r.get("zone", "")).startswith("Arlberg")]
    if f == "stations_daily": sel = [r for r in sel if r["date"] >= "2026-11-28"]
    print("CNT", f, len(sel))
    for r in sel[:12]:
        print("ROW", f, _j.dumps(r, ensure_ascii=False)[:400])
