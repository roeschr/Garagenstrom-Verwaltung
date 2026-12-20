# Tests der Push-Meldungen des Servers (garagenstrom/server.py). Start: python3 -m unittest discover -s tests
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "garagenstrom"))
import server  # noqa: E402


class Verjaehrung(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = server.FILE
        server.FILE = os.path.join(self.tmp.name, "garagenstrom.json")
        data = {
            "people": [{"id": "p1", "ln": "Muster"}],
            "garages": [{"id": "g1", "no": "G001", "pid": "p1"}],
            "pay": {
                "2021-01-01|2021-12-31|g1": {"st": "offen", "due": "2022-02-01"},
                "2022-01-01|2022-12-31|g1": {"st": "offen", "due": "2023-02-01"},
                "2023-01-01|2023-12-31|g1": {"st": "bezahlt", "due": "2024-02-01"},
            },
        }
        with open(server.FILE, "w") as f:
            json.dump(data, f)

    def tearDown(self):
        server.FILE = self.old
        self.tmp.cleanup()

    def test_ab_oktober_warnen(self):
        f = server.push_findings("2026-10-01")
        self.assertIn("Verjährt am 31.12.2026, falls nichts unternommen wird: G001 Muster", f)
        self.assertIn("Bereits verjährt und noch offen: G001 Muster", f)

    def test_vor_oktober_nur_bereits_verjaehrte(self):
        f = server.push_findings("2026-09-30")
        self.assertFalse(any(x.startswith("Verjährt am") for x in f))
        self.assertIn("Bereits verjährt und noch offen: G001 Muster", f)

    def test_bezahlte_nie(self):
        f = server.push_findings("2027-12-01")
        self.assertFalse(any("2027" in x for x in f))


class AblesungVersorger(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = server.FILE
        server.FILE = os.path.join(self.tmp.name, "garagenstrom.json")
        self.data = {"meters": [{"id": "main", "g": "main"}], "readings": [], "abl": {"vdate": "2026-12-31"}}

    def tearDown(self):
        server.FILE = self.old
        self.tmp.cleanup()

    def f(self, today):
        with open(server.FILE, "w") as fh:
            json.dump(self.data, fh)
        return [x for x in server.push_findings(today) if "Versorger" in x]

    def test_zeitpunkte(self):
        self.assertEqual(self.f("2026-12-20"), [])
        self.assertEqual(self.f("2026-12-24"), ["Ablesung des Versorgers am 31.12.2026: Hauptzähler an dem Tag ablesen, melden und in der App eintragen"])
        self.assertEqual(self.f("2026-12-31"), ["Heute Ablesung des Versorgers: Hauptzähler ablesen, melden und in der App eintragen"])
        self.assertEqual(self.f("2027-01-05"), ["Hauptzählerstand zur Ablesung des Versorgers am 31.12.2026 fehlt noch in der App"])
        self.assertEqual(self.f("2027-01-20"), [])

    def test_erledigt_mit_stand(self):
        self.data["readings"] = [{"m": "main", "d": "2027-01-02", "v": 100}]
        self.assertEqual(self.f("2027-01-05"), [])
        self.assertEqual(self.f("2026-12-31"), [])


if __name__ == "__main__":
    unittest.main()
