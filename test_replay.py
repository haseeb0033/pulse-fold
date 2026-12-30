import unittest
from app import app, DEMO
from engine import group, parse, terms


class Replay(unittest.TestCase):
    def setUp(self):
        self.a = parse(DEMO)[0]
        self.client = app.test_client()

    def test_boundaries(self):
        for change in [dict(environment="dev"),dict(service="x"),dict(region="x"),
                       dict(state="resolved"),dict(time="2026-12-30T04:10:01+00:00")]:
            self.assertEqual(len(group([self.a,dict(self.a, **change)])),2)

    def test_codes(self):
        self.assertEqual(len(group([dict(self.a,message=f"gateway failure {c}") for c in [502,503]])),2)

    def test_no_time_chaining(self):
        rows = [dict(self.a,time=f"2026-12-30T04:{m}:00Z") for m in ["00","10","11"]]
        self.assertEqual(len(group(rows)),2)

    def test_missing_offset_and_duplicate(self):
        for src in [DEMO.replace("+05:00",""),DEMO.replace("P2","P1"),"",DEMO.replace("warning","warn")]:
            self.assertEqual(self.client.post("/",data={"data":src}).status_code,400)

    def test_aliases(self):
        self.assertEqual(terms("DB pool full pod=a"), terms("Database pool exhausted pod=b"))

    def test_export(self):
        groups = self.client.post("/",data={"data":DEMO,"action":"export"}).json
        self.assertTrue(groups[0]["critical"])
        self.assertEqual(len(groups[0]["events"]),3)
        self.assertEqual(sorted(e["id"] for g in groups for e in g["events"]),
                         sorted(e["id"] for e in parse(DEMO)))

    def test_escape(self):
        result = self.client.post("/",data={"data":DEMO.replace("Checkout","<b>test</b>")})
        self.assertNotIn(b"<b>test</b>",result.data)

    def test_empty_tokens(self):
        self.assertEqual(len(group([dict(self.a,message="!")]*2)),2)
