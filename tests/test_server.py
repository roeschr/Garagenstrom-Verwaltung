# Tests für den Server (garagenstrom/server.py): Push-Meldungen und Dokumentenabgleich. Start: python3 -m unittest discover -s tests
import email.policy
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


class Dokumentenabgleich(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = (server.SHARE, server.ablage_dir, server.docs_file)
        server.SHARE = self.tmp.name
        root = os.path.join(self.tmp.name, "garagenstrom", "Dokumente")
        os.makedirs(os.path.join(root, "2026"))
        server.ablage_dir = lambda: root
        server.docs_file = lambda: os.path.join(root, "dokumente.json")
        for f in ("da.pdf", "neu.pdf"):
            with open(os.path.join(root, "2026", f), "wb") as fh:
                fh.write(b"%PDF-1.4")
        lst = [{"id": "a" * 12, "path": "garagenstrom/Dokumente/2026/da.pdf", "fn": "da.pdf"},
               {"id": "b" * 12, "path": "garagenstrom/Dokumente/2026/weg.pdf", "fn": "weg.pdf"}]
        with open(server.docs_file(), "w") as fh:
            json.dump(lst, fh)

    def tearDown(self):
        server.SHARE, server.ablage_dir, server.docs_file = self.old
        self.tmp.cleanup()

    def test_fehlend_und_verwaist(self):
        c = server.docs_check()
        self.assertEqual([x["fn"] for x in c["missing"]], ["weg.pdf"])
        self.assertEqual(c["orphan"], ["garagenstrom/Dokumente/2026/neu.pdf"])

    def test_aufnehmen(self):
        added = server.adopt_docs(["garagenstrom/Dokumente/2026/neu.pdf", "../../etc/passwd", "garagenstrom/Dokumente/2026/da.pdf"])
        self.assertEqual([x["fn"] for x in added], ["neu.pdf"])
        self.assertEqual(added[0]["sub"], "sonst")
        self.assertEqual(server.docs_check()["orphan"], [])


if __name__ == "__main__":
    unittest.main()


class FakeIMAP:
    """Nachgebautes IMAP-Postfach: merkt sich, was per APPEND abgelegt wurde."""
    folders = [b'(\\HasNoChildren) "/" "INBOX"', b'(\\HasNoChildren \\Sent) "/" "Sent Messages"', b'(\\HasNoChildren) "/" "Archive"']
    appended = []
    fail = None

    def __init__(self, host, port, ssl_context=None, timeout=None):
        self.host = host

    def login(self, user, pw):
        if FakeIMAP.fail == "login":
            raise server.imaplib.IMAP4.error("AUTHENTICATIONFAILED")
        return "OK", [b""]

    def list(self):
        return "OK", list(FakeIMAP.folders)

    def append(self, mailbox, flags, date, raw):
        if FakeIMAP.fail == "append":
            return "NO", [b"Mailbox does not exist"]
        FakeIMAP.appended.append((mailbox, flags, raw))
        return "OK", [b"APPEND completed"]

    def logout(self):
        pass


class FakeSMTP:
    sent = []

    def __init__(self, host, port, timeout=None):
        pass

    def ehlo(self):
        pass

    def has_extn(self, x):
        return True

    def starttls(self, context=None):
        pass

    def login(self, u, p):
        pass

    def send_message(self, msg, from_addr=None, to_addrs=None):
        FakeSMTP.sent.append((msg, to_addrs))

    def quit(self):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *a):
        pass


class Gesendet(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = (server.OPTS, server.imaplib.IMAP4_SSL, server.smtplib.SMTP)
        server.OPTS = os.path.join(self.tmp.name, "options.json")
        self.opts({})
        server.imaplib.IMAP4_SSL = FakeIMAP
        server.smtplib.SMTP = FakeSMTP
        FakeIMAP.appended, FakeIMAP.fail, FakeSMTP.sent = [], None, []
        os.environ.pop("GS_SENT_DIR", None)

    def tearDown(self):
        server.OPTS, server.imaplib.IMAP4_SSL, server.smtplib.SMTP = self.old
        FakeIMAP.folders = FakeIMAP.folders[:3]
        self.tmp.cleanup()

    def opts(self, extra):
        o = {"smtp_server": "smtp.mail.me.com", "smtp_port": 587, "smtp_benutzer": "ich@icloud.com", "smtp_passwort": "x",
             "kopie_an_mich": False, "imap_server": "imap.mail.me.com", "imap_port": 993}
        o.update(extra)
        with open(server.OPTS, "w") as f:
            json.dump(o, f)

    def send(self):
        return server.send_mail(["a@b.de"], "Abrechnung", "Hallo", b"%PDF-1.4 test", "Abrechnung.pdf")

    def test_mit_anhang_in_gesendet(self):
        sender, rcpt, err = self.send()
        self.assertEqual(err, "")
        self.assertEqual(len(FakeSMTP.sent), 1)
        self.assertEqual(len(FakeIMAP.appended), 1)
        box, flags, raw = FakeIMAP.appended[0]
        self.assertEqual(box, '"Sent Messages"')
        self.assertIn("Seen", flags)
        m = server.email.message_from_bytes(raw, policy=server.email.policy.default)
        self.assertEqual(m["Subject"], "Abrechnung")
        self.assertEqual(m["Message-ID"], FakeSMTP.sent[0][0]["Message-ID"])
        self.assertEqual([p.get_filename() for p in m.iter_attachments()], ["Abrechnung.pdf"])

    def test_ordner_ohne_kennzeichen_nach_namen(self):
        FakeIMAP.folders = [b'(\\HasNoChildren) "." "INBOX"', b'(\\HasNoChildren) "." "Gesendet"']
        self.send()
        self.assertEqual(FakeIMAP.appended[0][0], '"Gesendet"')

    def test_fehler_blockiert_versand_nicht(self):
        FakeIMAP.fail = "append"
        sender, rcpt, err = self.send()
        self.assertEqual(len(FakeSMTP.sent), 1)
        self.assertIn("nicht im Ordner „Gesendet“ abgelegt", err)
        self.assertIn("Mailbox does not exist", err)
        FakeIMAP.fail = "login"
        self.assertIn("AUTHENTICATIONFAILED", self.send()[2])

    def test_abschaltbar(self):
        self.opts({"in_gesendet_ablegen": False})
        self.assertEqual(self.send()[2], "")
        self.assertEqual(FakeIMAP.appended, [])
