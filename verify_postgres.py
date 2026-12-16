"""Optional reproducibility check using PostgreSQL's native grants, offline.

Only an empty per-run temporary cluster is accepted. Nothing connects to a host.
The test role and tables are fictional and disappear with the cluster.
"""
from pathlib import Path
import json
import re
import shutil
import subprocess
import tempfile
from datetime import datetime, timezone
import os
from policy import evidence, assess, LIVE

SLOTS = ("assignment", "restricted", "roster")
PHASES = ("baseline", "direct", "group_start", "group", "repair")


def sql():
    lines = ["CREATE ROLE sc_reader NOLOGIN INHERIT;", "CREATE ROLE sc_team NOLOGIN;"]
    for name in SLOTS:
        lines += [f"CREATE TABLE sc_{name} (revision uuid NOT NULL);",
                  f"INSERT INTO sc_{name} VALUES (gen_random_uuid());"]
        # SECURITY INVOKER is explicit. Only a native insufficient_privilege is a denial.
        lines.append(f"""CREATE FUNCTION check_{name}() RETURNS text LANGUAGE plpgsql SECURITY INVOKER AS $sc$ DECLARE v uuid; BEGIN SELECT revision INTO STRICT v FROM sc_{name}; RETURN v::text; EXCEPTION WHEN insufficient_privilege THEN RETURN 'denied'; END $sc$;""")
    lines += ["GRANT SELECT ON sc_assignment, sc_roster TO sc_reader;",
              "GRANT SELECT ON sc_assignment TO sc_team;"]
    transitions = [
        [], ["REVOKE SELECT ON sc_assignment FROM sc_reader;"],
        ["GRANT SELECT ON sc_assignment TO sc_reader;", "GRANT sc_team TO sc_reader;"],
        ["REVOKE SELECT ON sc_assignment FROM sc_reader;"],
        ["REVOKE sc_team FROM sc_reader;"]
    ]
    for phase,changes in zip(PHASES,transitions):
        lines.extend(changes)
        for slot in SLOTS:
            lines.append(f"UPDATE sc_{slot} SET revision = gen_random_uuid();")
        lines.append("SET ROLE sc_reader;")
        for slot in SLOTS:
            lines.append(f"SELECT concat_ws('|', 'sc', '{phase}', '{slot}', current_user, has_table_privilege('sc_{slot}', 'SELECT')::text, check_{slot}()) AS observation;")
        lines.append("RESET ROLE;")
        # Confirm the actual revision independently, after each read.
        for slot in SLOTS:
            lines.append(f"SELECT concat_ws('|','owner','{phase}','{slot}',revision::text) AS expected FROM sc_{slot};")
    return "\n".join(lines)+"\n"


def reduce_log(log):
    rows = re.findall(r'\bobservation = "(sc\|[^"]+)"',log)
    checks = re.findall(r'\bexpected = "(owner\|[^"]+)"',log)
    if len(rows)!=15 or len(checks)!=15:
        raise ValueError("Expected 15 reader observations and 15 revision checks")
    table = {p:[] for p in PHASES}
    seen = set()
    for (phase,slot),row,check in zip(((p,s) for p in PHASES for s in SLOTS),rows,checks):
        tag,p,s,actor,acl,value = row.split('|')
        _,cp,cs,revision = check.split('|')
        if (p,s)!=(phase,slot) or (cp,cs)!=(p,s) or actor!="sc_reader":
            raise ValueError("Inconsistent observation point")
        if not re.fullmatch(r"[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}",revision) or revision in seen:
            raise ValueError("Fresh sample revision required")
        seen.add(revision)
        if value=="denied" and acl=="false":
            outcome="denied"
        elif value==revision and acl=="true":
            outcome="original" if phase in ("baseline","group_start") else "fresh"
        else:
            raise ValueError("Privilege, revision or response could not be reconciled")
        table[phase].append(outcome)
    return {"direct":evidence(table["baseline"],table["direct"]),
            "group":evidence(table["group_start"],table["group"]),
            "repair":evidence(table["group_start"],table["repair"])}


def programs():
    found = shutil.which("initdb")
    if not found and os.name=="nt":
        found=next((str(v) for v in sorted((Path(os.environ["ProgramFiles"])/"PostgreSQL").glob("*/bin/initdb.exe"),reverse=True)),None)
    if not found:
        raise RuntimeError("Install PostgreSQL 17 or place its bin directory on PATH.")
    init=Path(found).resolve()
    binary=init.with_name("postgres"+init.suffix)
    return init,binary


def crosscheck(reference):
    init,binary=programs()
    version=subprocess.check_output([str(binary),"--version"],text=True,timeout=30)
    v=re.search(r"PostgreSQL\) (\d+(?:\.\d+)+)",version)
    if not v:
        raise RuntimeError("Unexpected version response")
    with tempfile.TemporaryDirectory(prefix="scopecheck_pg_") as tmp:
        path=Path(tmp)/"cluster"
        subprocess.run([str(init),"-D",str(path),"-U","sc_owner","-E","UTF8","--locale=C",
                        "--auth=reject","--no-sync","--no-instructions"],stdin=subprocess.DEVNULL,
                       stdout=subprocess.DEVNULL,check=True,timeout=720)
        proc=subprocess.run([str(binary),"--single","-D",str(path),"postgres"],input=sql(),
                            capture_output=True,text=True,timeout=120,check=True)
        if re.search(r"\b(?:ERROR|FATAL|PANIC):",proc.stderr):
            raise RuntimeError("PostgreSQL did not complete the local exercise")
        observations=reduce_log(proc.stdout)
    agreement = {k:observations[k]==reference["cases"][k]["evidence"] for k in LIVE}
    return {"engine":"PostgreSQL "+v[1],"mode":"disposable offline cluster",
            "time_utc":datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "observations":observations,"comparisons":agreement,"reads":15,
            "findings":{k:assess(observations[k])["status"] for k in LIVE}}


if __name__=="__main__":
    from run import run
    print(json.dumps(crosscheck(run()),indent=2))
