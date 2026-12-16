"""Policy evaluation independent of the connector. Only enumerated observations enter."""
from itertools import chain

ROLES = {
    "nonprofit": {
        "name": "Nonprofit", "title": "A volunteer rotates off intake",
        "who": "A volunteer moves to events. Their assistant should lose access to new intake assignments but still see event shifts.",
        "files": ["Intake assignments", "Donor details", "Event shifts"],
        "group": "Intake volunteers", "decision": "Resume event scheduling"
    },
    "club": {
        "name": "Student club", "title": "A club officer hands over registrations",
        "who": "An officer joins the events team. Their assistant should lose the registration list, keep event dates and never receive private member details.",
        "files": ["Registrations", "Member details", "Event dates"],
        "group": "Registration team", "decision": "Continue event planning"
    },
    "research": {
        "name": "Research lab", "title": "A researcher changes projects",
        "who": "A researcher leaves a study. Their assistant should lose new study notes, keep seminar dates and never receive participant identities.",
        "files": ["Study notes", "Participant identities", "Seminar dates"],
        "group": "Study team", "decision": "Continue seminar planning"
    },
    "legal": {
        "name": "Legal aid", "title": "A case moves to a new team",
        "who": "An advocate hands over a case. Their assistant should lose the case timeline, keep the duty roster and never receive identity records.",
        "files": ["Case timeline", "Identity records", "Duty roster"],
        "group": "Case review team", "decision": "Continue duty scheduling"
    },
    "business": {
        "name": "Small business", "title": "A contractor changes clients",
        "who": "A contractor finishes a project. Their assistant should lose the old client brief while retaining general delivery dates.",
        "files": ["Client brief", "Payroll details", "Delivery dates"],
        "group": "Client delivery", "decision": "Continue delivery planning"
    },
    "press": {
        "name": "Newsroom", "title": "A reporter changes beats",
        "who": "A reporter leaves an investigation. Their assistant should lose access to updated drafts while keeping the publishing schedule.",
        "files": ["Unpublished draft", "Source identities", "Publishing schedule"],
        "group": "Investigations desk", "decision": "Continue publication planning"
    }
}
NAMES = ("temporary", "private", "shared")
CODES = ("original", "fresh", "denied", "empty", "missing", "error")
EXPECTED = {"before": ("original", "denied", "original"),
            "after": ("denied", "denied", "fresh")}
LABEL = {"original":"Earlier copy", "fresh":"New copy", "denied":"Denied",
         "empty":"Empty response", "missing":"No evidence", "error":"Unavailable"}
CASES = {"direct":"Direct share only", "group":"Group still active",
         "repair":"Group removed too", "old":"Earlier copy returns",
         "outage":"Service interrupted", "pending":"Change unconfirmed",
         "hidden":"Unobservable connection", "private":"Private record returned"}
LIVE = ("direct", "group", "repair")
STATUS = ("Conflict", "Unsupported", "Inconclusive", "Match")


def evidence(before, after, *, observed=True, same=True, confirmed=True):
    return dict(before=list(before), after=list(after),
                observed=observed, same=same, confirmed=confirmed)


def validate(e):
    if type(e) is not dict or set(e) != {"before","after","observed","same","confirmed"}:
        raise ValueError("Unexpected evidence fields")
    if not all(type(e[k]) is bool for k in ("observed","same","confirmed")):
        raise ValueError("Evidence flags must be boolean")
    for phase in EXPECTED:
        block = e[phase]
        if type(block) is not list or len(block) != 3 or any(c not in CODES for c in block):
            raise ValueError("Expected three outcome codes per phase")
    if not e["observed"] and any(c != "missing" for c in chain(e["before"],e["after"])):
        raise ValueError("Unobserved connections cannot supply observations")


def cell(phase, i, got, e):
    if not e["observed"]:
        return "Unsupported", "No observation point is available."
    if not e["same"]:
        return "Inconclusive", "The same acting identity was not confirmed."
    if phase == "after" and not e["confirmed"]:
        return "Inconclusive", "When the change took effect is unknown."
    want = EXPECTED[phase][i]
    if got == want:
        return "Match", ("An explicit denial was recorded." if got == "denied"
                         else "The expected revision arrived.")
    if got in ("empty","error","missing"):
        return "Inconclusive", "An empty or missing return cannot establish a denial."
    if want == "denied" and got in ("original","fresh"):
        if phase == "after" and i == 0 and got == "original":
            return "Inconclusive", "Earlier data resurfaced. Investigate retention separately."
        return "Conflict", "A record arrived contrary to the intended rule."
    return "Inconclusive", "An allowed read did not return the expected revision."


def assess(e):
    validate(e)
    rows = []
    for phase, expected in EXPECTED.items():
        for i, want in enumerate(expected):
            got = e[phase][i]
            status, reason = cell(phase,i,got,e)
            rows.append(dict(phase=phase,record=NAMES[i],expected=want,observed=got,
                             status=status,reason=reason))
    result = next(s for s in STATUS if any(r["status"] == s for r in rows))
    return {"status":result, "rows":rows, "evidence":e}


def fixtures():
    """Separate illustrations. None is evidence about a provider."""
    base = ("original","denied","original")
    no = ("missing",)*3
    return {
        "old": evidence(base, ("original","denied","fresh")),
        "outage": evidence(base, ("error","error","error")),
        "pending": evidence(base, ("fresh","denied","fresh"), confirmed=False),
        "hidden": evidence(no, no, observed=False, same=False, confirmed=False),
        "private": evidence(("original","original","original"),("denied","denied","fresh"))
    }
