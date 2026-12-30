"""Watch today's NSE and BSE bhavcopy files every 15 minutes until 18:30 IST and write a report.

    python3 -I monitor.py <report.md>

Every distinct version of a file is kept under data/<date>/.
"""

import csv
import hashlib
import io
import json
import statistics
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

IST = timezone(timedelta(hours=5, minutes=30))
HERE = Path(__file__).resolve().parent
REPORT = Path(sys.argv[1])
TODAY = datetime.now(IST).date()
DATA = HERE / "data" / f"{TODAY}"
END = datetime.now(IST).replace(hour=18, minute=30, second=0, microsecond=0)
HISTORY_DAYS = 92
HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/143.0 Safari/537.36",
    "Referer": "https://www.bseindia.com/",
}
NSE = "https://nsearchives.nseindia.com"
SOURCES = {
    "NSE bhavcopy": lambda d: f"{NSE}/content/cm/BhavCopy_NSE_CM_0_0_0_{d:%Y%m%d}_F_0000.csv.zip",
    "NSE full bhavdata (with delivery)": lambda d: f"{NSE}/products/content/sec_bhavdata_full_{d:%d%m%Y}.csv",
    "NSE PR zip": lambda d: f"{NSE}/archives/equities/bhavcopy/pr/PR{d:%d%m%y}.zip",
    "BSE bhavcopy": lambda d: f"https://www.bseindia.com/download/BhavCopy/Equity/BhavCopy_BSE_CM_0_0_0_{d:%Y%m%d}_F_0000.CSV",
}
PRICE_COLUMNS = {
    "OpnPric", "HghPric", "LwPric", "ClsPric", "LastPric", "PrvsClsgPric", "SttlmPric",
    "OPEN_PRICE", "HIGH_PRICE", "LOW_PRICE", "CLOSE_PRICE", "LAST_PRICE", "PREV_CLOSE", "AVG_PRICE",
}


def fetch(name, day):
    """Return (status, bytes, last_modified in IST). Status is published, absent or error: ..."""
    try:
        with urllib.request.urlopen(urllib.request.Request(SOURCES[name](day), headers=HEADERS), timeout=60) as r:
            body, stamp = r.read(), r.headers.get("Last-Modified")
    except urllib.error.HTTPError as e:
        return ("absent" if e.code == 404 else f"error: HTTP {e.code}"), None, None
    except Exception as e:
        return f"error: {type(e).__name__}", None, None
    # BSE answers 200 with an HTML page for a file that does not exist.
    if not body.startswith((b"PK", b"TradDt", b"SYMBOL")):
        return "absent", None, None
    return "published", body, parsedate_to_datetime(stamp).astimezone(IST) if stamp else None


def rows(name, body):
    """Rows keyed by instrument, so two versions of a file can be compared."""
    if name == "NSE PR zip":
        with zipfile.ZipFile(io.BytesIO(body)) as z:
            return {(member, line): {} for member in z.namelist()
                    for line in z.read(member).decode("latin-1").splitlines()}
    if body.startswith(b"PK"):
        with zipfile.ZipFile(io.BytesIO(body)) as z:
            body = z.read(z.namelist()[0])
    out = {}
    for r in csv.DictReader(io.StringIO(body.decode("utf-8-sig", "replace")), skipinitialspace=True):
        key = (r["SYMBOL"], r["SERIES"]) if "SYMBOL" in r else (r["TckrSymb"], r["SctySrs"], r["FinInstrmId"])
        out[key] = r
    return out


def compare(name, old, new):
    a, b = rows(name, old), rows(name, new)
    added, removed = sorted(b.keys() - a.keys()), sorted(a.keys() - b.keys())
    if name == "NSE PR zip":
        members = sorted({k[0] for k in added + removed})
        return f"lines added {len(added)}, removed {len(removed)}, in {', '.join(members) or 'no file'}"
    changed = [(k, c) for k in a.keys() & b.keys()
               for c in [[f for f in a[k] if a[k][f] != b[k].get(f)]] if c]
    price = [(k, c) for k, c in changed if PRICE_COLUMNS & set(c)]
    text = f"rows added {len(added)}, removed {len(removed)}, changed {len(changed)} (price changed in {len(price)})"
    if added:
        text += "; added: " + ", ".join(k[0] for k in added[:10])
    for k, columns in sorted(price)[:10]:
        text += f"; {k[0]} " + ", ".join(f"{f} {a[k][f]}->{b[k][f]}" for f in columns if f in PRICE_COLUMNS)
    others = sorted({f for _, c in changed for f in c} - PRICE_COLUMNS)
    if others:
        text += f"; other columns changed: {', '.join(others)}"
    return text


def history():
    out = {name: [] for name in SOURCES}
    for back in range(HISTORY_DAYS, 0, -1):
        day = TODAY - timedelta(days=back)
        if day.weekday() >= 5:
            continue
        for name in SOURCES:
            status, _, stamp = fetch(name, day)
            if status == "published" and stamp:
                out[name].append((day, stamp))
            time.sleep(0.3)
    return out


def clock(minutes):
    return f"{int(minutes) // 60:02d}:{int(minutes) % 60:02d}"


def write_report(state, checks, past, final):
    lines = [f"# NSE and BSE bhavcopy publish times, {TODAY:%d %b %Y}", "",
             "Times are IST. Upload time is the server's `Last-Modified` header, which shows the latest upload of a file.",
             f"Checked every 15 minutes from {checks[0]['at']:%H:%M} to {checks[-1]['at']:%H:%M}"
             + ("." if final else " (still running; this is a partial report)."), "",
             "Each source is one file holding every stock, so all prices in it are published together.", "",
             "## Today", "",
             "| File | Upload time of first version seen | First seen at check | Latest upload time | Versions | Rows |",
             "|---|---|---|---|---|---|"]
    for name, versions in state.items():
        if not versions:
            lines.append(f"| {name} | not published by {checks[-1]['at']:%H:%M} | - | - | 0 | - |")
            continue
        first, last = versions[0], versions[-1]
        lines.append(f"| {name} | {first['uploaded']} | {first['seen']} | {last['uploaded']} | {len(versions)} | {last['rows']} |")
    lines += ["", "## Changes after the first upload", ""]
    changes = [f"- **{name}**, re-uploaded {v['uploaded']} (seen {v['seen']}): {v['change']}"
               for name, versions in state.items() for v in versions[1:]]
    lines += changes or ["No file changed after it was first seen, up to the last check. A later change would not show here."]
    if past:
        lines += ["", f"## Past {HISTORY_DAYS} days", "",
                  "Only the latest upload of each file is visible. A file uploaded on a later day was replaced or added late; "
                  "these rows cannot say which.", "",
                  "| File | Days | Uploaded same day | Earliest | Median | Latest | Same day after 18:30 | Uploaded a later day |",
                  "|---|---|---|---|---|---|---|---|"]
        for name, entries in past.items():
            same = sorted(s.hour * 60 + s.minute for d, s in entries if s.date() == d)
            late = [(d, s) for d, s in entries if s.date() != d]
            times = [clock(same[0]), clock(statistics.median(same)), clock(same[-1])] if same else ["-"] * 3
            lines.append(f"| {name} | {len(entries)} | {len(same)} | {' | '.join(times)} "
                         f"| {sum(m > 18 * 60 + 30 for m in same)} | {len(late)} |")
        lines += ["", "Last five trading days:", "", "| Trade date | " + " | ".join(SOURCES) + " |",
                  "|---" * (len(SOURCES) + 1) + "|"]
        days = sorted({d for e in past.values() for d, _ in e})[-5:]
        for d in days:
            stamps = [dict(past[name]).get(d) for name in SOURCES]
            lines.append(f"| {d} | " + " | ".join(
                "-" if s is None else f"{s:%H:%M}" if s.date() == d else f"{s:%d %b %H:%M}" for s in stamps) + " |")
    agreement = cross_check(state)
    if agreement:
        lines += ["", "## NSE bhavcopy against full bhavdata", "", agreement]
    lines += ["", "## Check log", "", "| Check | " + " | ".join(SOURCES) + " |", "|---" * (len(SOURCES) + 1) + "|"]
    for c in checks:
        lines.append(f"| {c['at']:%H:%M} | " + " | ".join(c["status"][n] for n in SOURCES) + " |")
    lines += ["", "## Files watched", ""] + [f"- {name}: `{url(TODAY)}`" for name, url in SOURCES.items()]
    REPORT.write_text("\n".join(lines) + "\n")


def cross_check(state):
    a, b = state["NSE bhavcopy"], state["NSE full bhavdata (with delivery)"]
    if not (a and b):
        return ""
    x = rows("NSE bhavcopy", Path(a[-1]["file"]).read_bytes())
    y = rows("NSE full bhavdata (with delivery)", Path(b[-1]["file"]).read_bytes())
    x = {k[:2]: v for k, v in x.items()}
    pairs = [("OpnPric", "OPEN_PRICE"), ("HghPric", "HIGH_PRICE"), ("LwPric", "LOW_PRICE"), ("ClsPric", "CLOSE_PRICE")]
    common = x.keys() & y.keys()
    differ = [k for k in common if any(float(x[k][i] or 0) != float(y[k][j] or 0) for i, j in pairs)]
    return (f"{len(common)} instruments are in both; open, high, low or close differ for {len(differ)}. "
            f"Only in bhavcopy: {len(x.keys() - y.keys())}. Only in full bhavdata: {len(y.keys() - x.keys())}.")


def main():
    DATA.mkdir(parents=True, exist_ok=True)
    state, checks, past, digests = {name: [] for name in SOURCES}, [], None, {}
    start = datetime.now(IST)
    slots = [start]
    slot = start.replace(minute=start.minute // 15 * 15, second=0, microsecond=0)
    while slot < END:
        slot += timedelta(minutes=15)
        slots.append(slot)
    for slot in slots:
        while datetime.now(IST) < slot:
            time.sleep(min(20, max(1, (slot - datetime.now(IST)).total_seconds())))
        at, status = datetime.now(IST), {}
        for name in SOURCES:
            result, body, stamp = fetch(name, TODAY)
            status[name] = "not yet" if result == "absent" else result
            if body is None:
                continue
            digest = hashlib.sha256(body).hexdigest()
            versions = state[name]
            status[name] = "unchanged"
            if digest != digests.get(name):
                path = DATA / f"{name.split(' (')[0].replace(' ', '_')}_v{len(versions) + 1}"
                path.write_bytes(body)
                try:
                    count = len(rows(name, body))
                    change = compare(name, Path(versions[-1]["file"]).read_bytes(), body) if versions else ""
                except Exception as e:  # keep watching if a file cannot be parsed
                    count, change = "unreadable", f"could not compare: {type(e).__name__}: {e}"
                versions.append({"uploaded": f"{stamp:%d %b %H:%M:%S}" if stamp else "not given",
                                 "seen": f"{at:%H:%M}", "rows": count, "change": change, "file": str(path)})
                digests[name] = digest
                status[name] = "new file" if len(versions) == 1 else "CHANGED"
        checks.append({"at": at, "status": status})
        print(at.strftime("%H:%M"), status, flush=True)
        write_report(state, checks, past, final=False)
        if past is None:
            past = history()
            print("history done", {n: len(e) for n, e in past.items()}, flush=True)
        write_report(state, checks, past, final=slot == slots[-1])
        (DATA / "state.json").write_text(json.dumps(state, indent=1))
    summary = ", ".join(f"{n}: {v[0]['uploaded'][7:12] if v else 'not out'}" for n, v in state.items())
    print("done", summary, flush=True)
    subprocess.run(["notify-send", "-u", "critical", "Bhavcopy report ready", f"{summary}\n{REPORT}"])


if __name__ == "__main__":
    main()
