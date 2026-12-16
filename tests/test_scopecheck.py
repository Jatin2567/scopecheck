import json
import sqlite3
import unittest
from itertools import product
from unittest.mock import patch

from connector import dispatch
from policy import assess, evidence, fixtures, CODES, EXPECTED
from render import build
from run import run, observe


class Decisions(unittest.TestCase):
    def setUp(self):
        self.good=evidence(EXPECTED["before"],EXPECTED["after"])

    def test_all_outcomes_only_one_clean_match(self):
        passing=[]
        for x in product(CODES,repeat=6):
            if assess(evidence(x[:3],x[3:]))["status"]=="Match":
                passing.append(x)
        self.assertEqual(passing,[("original","denied","original","denied","denied","fresh")])

    def test_flags(self):
        for f in ("same","confirmed"):
            self.assertEqual(assess(dict(self.good, **{f:False}))["status"],"Inconclusive")

    def test_examples(self):
        self.assertEqual({k:assess(v)["status"] for k,v in fixtures().items()},
                         dict(old="Inconclusive",pending="Inconclusive",hidden="Unsupported",
                              private="Conflict",outage="Inconclusive"))

    def test_conflict_preserved_if_later_observation_missing(self):
        e=fixtures()["private"]
        e["confirmed"]=False
        self.assertEqual(assess(e)["status"],"Conflict")

    def test_missing_empty_denied_control(self):
        for v in ("missing","empty","denied","error","original"):
            self.good["after"][2]=v
            self.assertEqual(assess(self.good)["status"],"Inconclusive")

    def test_unknown_and_extra_fields(self):
        for change in ({"subject":"private"},{"observed":False},{"after":["arbitrary"]*3},
                       {"same":"true"},{"after":[]},{"before":["denied"]*4}):
            with self.assertRaises(ValueError):
                assess(dict(self.good,**change))

    def test_empty_return_never_counts_as_explicit_denial(self):
        self.good["after"][0]="empty"
        self.assertEqual(assess(self.good)["status"],"Inconclusive")


class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report=run()

    def test_shared_baseline_counted_once(self):
        self.assertEqual(self.report["read_count"],15)
        self.assertEqual(self.report["sessions"],2)

    def test_local_process_direct(self):
        direct=self.report["cases"]["direct"]
        self.assertEqual(direct["source"],"local-mcp")
        self.assertEqual(direct["status"],"Match")
        self.assertEqual(direct["evidence"]["after"],["denied","denied","fresh"])

    def test_group_then_repair_in_one_session(self):
        c=self.report["cases"]
        self.assertEqual(c["group"]["status"],"Conflict")
        self.assertEqual(c["group"]["evidence"]["after"],["fresh","denied","fresh"])
        self.assertEqual(c["group"]["evidence"]["before"],c["repair"]["evidence"]["before"])
        self.assertEqual(c["repair"]["evidence"]["after"],["denied","denied","fresh"])
        self.assertEqual(c["repair"]["status"],"Match")

    def test_minimal_evidence(self):
        raw=json.dumps(self.report)
        for key in ('"marker"', '"content"', '"path"', '"role"', '"recipient"', '"token"'):
            self.assertNotIn(key,raw)
        self.assertNotRegex(raw,r'[a-f0-9]{32}')

    def test_html_and_json(self):
        page=build(self.report)
        self.assertNotIn("__SCOPECHECK_DATA__",page)
        self.assertNotIn("https://",page)
        self.assertIn('id="inputs"',page)
        self.assertIn(self.report["time_utc"],page)

    def test_protocol_rejects_extra_inputs(self):
        req=dict(jsonrpc="2.0",id=7,method="tools/call",
                 params={"name":"read_sample","arguments":{"slot":"temporary","extra":1}})
        with sqlite3.connect(":memory:") as db:
            self.assertEqual(dispatch(db,req,{})["error"]["code"],-32600)
            self.assertEqual(dispatch(db,req,{"ready":True})["error"]["code"],-32602)

    def test_inconsistent_or_unknown_result(self):
        val={"slot":"private","role":"assistant","outcome":"denied"}
        case=dict(structuredContent=val,isError=False,content=[])
        self.assertEqual(observe(case,"private",{},{}),"missing")
        self.assertEqual(observe(case,"temporary",{},{}),"missing")
        self.assertEqual(observe({"isError":True},"shared",{},{}),"error")

    def test_process_failure_cannot_emit_a_match(self):
        with patch("run.Client.start",side_effect=RuntimeError("unavailable")):
            with self.assertRaises(RuntimeError):
                run()


if __name__=="__main__":
    unittest.main()
