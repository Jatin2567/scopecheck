"""Render one standalone report plus a content-free, manual decision worksheet."""
from pathlib import Path
import json
from policy import ROLES, CASES, LIVE, LABEL, STATUS, EXPECTED, CODES, cell


def build(report):
    # Reuse decision logic for the browser. No scoring service, file import or web requests.
    lookup = {}
    for flags in range(8):
        e={"observed":bool(flags&1),"same":bool(flags&2),"confirmed":bool(flags&4)}
        lookup[flags]=[{c:cell(p,i,c,e) for c in CODES} for p in EXPECTED for i in range(3)]
    payload={"roles":ROLES,"names":CASES,"live":LIVE,"labels":LABEL,"report":report,
             "priority":STATUS,"rules":lookup}
    template=Path(__file__).with_name("template.html").read_text(encoding="utf8")
    for name, filename in {"BASE":"base.css","THEME":"theme.css","BOARD":"board.html",
                           "CORE":"core.js","LAB":"lab.js","REVIEW":"review.js"}.items():
        component = Path(__file__).parent / "ui" / filename
        template = template.replace(f"__{name}__", component.read_text(encoding="utf8"))
    encoded=json.dumps(payload,separators=(",",":"),ensure_ascii=True).replace("<", r"\u003c")
    return template.replace("__SCOPECHECK_DATA__",encoded)
