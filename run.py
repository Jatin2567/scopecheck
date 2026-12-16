"""Run the fixed, local ScopeCheck exercise on a disposable synthetic workspace."""
from __future__ import annotations

import argparse
import json
import queue
import secrets
import sqlite3
import subprocess
import sys
import tempfile
import threading
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from policy import NAMES, CASES, LIVE, assess, evidence, fixtures

ROOT = Path(__file__).resolve().parent
VERSION = "2025-06-18"


class Client:
    """This runner starts only the bundled child and accepts no target or credentials."""
    def __init__(self, directory):
        self.number = 0
        self.lines = queue.Queue()
        self.p = subprocess.Popen(
            [sys.executable, "-I", "-B", str(ROOT / "connector.py")],
            cwd=directory, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            encoding="utf-8", bufsize=1)
        self.reader = threading.Thread(target=self._read,daemon=True)
        self.reader.start()

    def _read(self):
        for line in self.p.stdout:
            self.lines.put(line)
        self.lines.put(None)

    def close(self):
        try:
            self.p.stdin.close()
            self.p.wait(timeout=3)
        except (subprocess.TimeoutExpired, BrokenPipeError):
            self.p.kill()
            self.p.wait()
        finally:
            self.reader.join(timeout=1)
            self.p.stdout.close()

    def send(self, method, params=None, notify=False):
        req = {"jsonrpc":"2.0","method":method,"params":params or {}}
        if not notify:
            self.number += 1
            req["id"] = self.number
        self.p.stdin.write(json.dumps(req,separators=(",",":"))+"\n")
        self.p.stdin.flush()
        if notify:
            return
        try:
            line = self.lines.get(timeout=5)
        except queue.Empty as exc:
            raise RuntimeError("No local response in 5 seconds") from exc
        if not line:
            raise RuntimeError("Local process stopped")
        msg = json.loads(line)
        if (msg.get("jsonrpc") != "2.0" or msg.get("id") != self.number
                or "error" in msg or "result" not in msg):
            raise ValueError("Unexpected connector response")
        return msg["result"]

    def start(self):
        result = self.send("initialize", {"protocolVersion":VERSION, "capabilities":{},
            "clientInfo":{"name":"scopecheck","version":"0.4.0"}})
        if result.get("protocolVersion") != VERSION or "tools" not in result.get("capabilities",{}):
            raise ValueError("Cannot confirm the protocol")
        self.send("notifications/initialized", notify=True)
        tools = self.send("tools/list").get("tools", [])
        if [t.get("name") for t in tools] != ["read_sample"]:
            raise ValueError("Expected only the local sample reader")

    def read(self,slot):
        return self.send("tools/call",{"name":"read_sample","arguments":{"slot":slot}})


def observe(result,slot,old,new):
    """Compare opaque values in memory and retain only the outcome."""
    if not isinstance(result,dict) or result.get("isError") is not False:
        return "error"
    record = result.get("structuredContent")
    if not isinstance(record,dict) or record.get("role")!="assistant" or record.get("slot")!=slot:
        return "missing"
    if result.get("content") != [{"type":"text","text":json.dumps(record,separators=(",",":"))}]:
        return "missing"
    base = {"role","slot","outcome"}
    if record.get("outcome")=="denied" and set(record)==base:
        return "denied"
    if record.get("outcome")!="returned" or set(record)!=base|{"marker"}:
        return "missing"
    if record["marker"]==old[slot]:
        return "original"
    if new and record["marker"]==new[slot]:
        return "fresh"
    return "missing"


def rotate(db):
    fresh = {slot:secrets.token_hex(16) for slot in NAMES}
    with db:
        db.executemany("INSERT OR REPLACE INTO documents VALUES (?,?)",list(fresh.items()))
    return fresh


SCHEMA = """
            CREATE TABLE documents(slot TEXT PRIMARY KEY, marker TEXT);
            CREATE TABLE memberships(actor TEXT, team TEXT);
            CREATE TABLE grants(recipient TEXT, slot TEXT);
            INSERT INTO grants VALUES('assistant','temporary'),('assistant','shared'),
                                     ('project-team','temporary');
        """


def session(with_group, counts=None):
    """Hold one connection open across the handover and optional second change."""
    with tempfile.TemporaryDirectory(prefix="scopecheck_") as tmp, \
            closing(sqlite3.connect(Path(tmp)/"samples.sqlite")) as db:
        db.executescript(SCHEMA)
        if with_group:
            with db:
                db.execute("INSERT INTO memberships VALUES ('assistant','project-team')")
        original = rotate(db)
        with closing(Client(tmp)) as client:
            client.start()
            def sample(latest):
                values = [observe(client.read(s),s,original,latest) for s in NAMES]
                if counts is not None:
                    counts.append(len(values))
                return values
            pre = sample(None)
            with db:
                changed = db.execute("DELETE FROM grants WHERE recipient='assistant' AND slot='temporary'")
            if changed.rowcount != 1:
                raise RuntimeError("Direct grant change unconfirmed")
            # Markers are created after the removal commits, never in anticipation.
            post = sample(rotate(db))
            out = {"group" if with_group else "direct":evidence(pre,post)}
            if with_group:
                with db:
                    changed = db.execute("DELETE FROM memberships WHERE actor='assistant' AND team='project-team'")
                if changed.rowcount != 1:
                    raise RuntimeError("Team removal unconfirmed")
                out["repair"] = evidence(pre,sample(rotate(db)))
            return out


def lab_session():
    """Record all three-grant configurations in an isolated SQLite exercise."""
    from itertools import product

    with tempfile.TemporaryDirectory(prefix="scopecheck_lab_") as tmp, \
            closing(sqlite3.connect(Path(tmp) / "samples.sqlite")) as db:
        db.executescript(SCHEMA)
        with db:
            db.execute("INSERT INTO memberships VALUES ('assistant','project-team')")
        original = rotate(db)
        measured = {}
        with closing(Client(tmp)) as client:
            client.start()

            def take_sample(revision):
                return [observe(client.read(slot), slot, original, revision) for slot in NAMES]

            before = take_sample(None)
            if tuple(before) != ("original", "denied", "original"):
                raise RuntimeError("Cannot establish the lab baseline")
            for direct, group, shared in product((False, True), repeat=3):
                with db:
                    db.execute("DELETE FROM grants WHERE recipient='assistant'")
                    db.execute("DELETE FROM memberships")
                    if direct:
                        db.execute("INSERT INTO grants VALUES ('assistant','temporary')")
                    if group:
                        db.execute("INSERT INTO memberships VALUES ('assistant','project-team')")
                    if shared:
                        db.execute("INSERT INTO grants VALUES ('assistant','shared')")
                current = db.execute("""
                    SELECT EXISTS(SELECT 1 FROM grants WHERE recipient='assistant' AND slot='temporary'),
                           EXISTS(SELECT 1 FROM memberships WHERE actor='assistant' AND team='project-team'),
                           EXISTS(SELECT 1 FROM grants WHERE recipient='assistant' AND slot='shared')
                """).fetchone()
                if current != (direct, group, shared):
                    raise RuntimeError("The requested configuration could not be confirmed")
                key = "".join(map(str, current))
                observed = evidence(before, take_sample(rotate(db)))
                measured[key] = {
                    "grants": {"direct": direct, "group": group, "shared": shared},
                    **assess(observed),
                }
    return {"source": "local-mcp", "sessions": 1, "read_count": len(NAMES) * (1 + len(measured)),
            "time_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "states": measured}


def run():
    # The six settings illustrate one shared policy. Count the measurements only once.
    reads = []
    all_evidence = {**session(False,reads),**session(True,reads),**fixtures()}
    cases = {}
    for key in CASES:
        source = "local-mcp" if key in LIVE else "illustration"
        cases[key] = dict(source=source,**assess(all_evidence[key]))
    return {"format":"scopecheck/3","time_utc":datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "scope":"local synthetic exercises only","read_count":sum(reads),"sessions":2,"cases":cases,"lab":lab_session()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=ROOT/"results")
    parser.add_argument("--json-only",action="store_true",help="Skip the HTML report")
    parser.add_argument("--postgres",action="store_true",help="Also run a temporary offline PostgreSQL comparison")
    args=parser.parse_args()
    report=run()
    if args.postgres:
        from verify_postgres import crosscheck
        report["comparison"] = crosscheck(report)
        print(report["comparison"]["engine"],report["comparison"]["comparisons"])
    dest=args.output
    dest.mkdir(parents=True,exist_ok=True)
    (dest/"observations.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    print("Access lab    ", len(report["lab"]["states"]), "configurations,", report["lab"]["read_count"], "sample reads")
    for k,c in report["cases"].items():
        print(f"{c['source']:14} {k:10} {c['status']}")
    if not args.json_only:
        from render import build
        (dest/"ScopeCheck_Demo.html").write_text(build(report),encoding="utf8")
    print("Generated",dest)
    if args.postgres and not all(report["comparison"]["comparisons"].values()):
        raise SystemExit("One or more PostgreSQL observations differed. Review the report.")


if __name__=="__main__":
    main()
