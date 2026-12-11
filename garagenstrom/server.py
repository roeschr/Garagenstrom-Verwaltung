"""Garagenstrom – Server der Home-Assistant-App.

- liefert die Web-App aus und speichert alle Daten als JSON in /data (in HA-Backups enthalten)
- legt PDFs im Freigabeordner /share/<ablage>/<Jahr>/ ab und führt eine Liste dazu
- verschickt E-Mails mit PDF-Anhang über den eingestellten Postausgangsserver (SMTP)
"""
import base64, hashlib, json, os, re, smtplib, socket, ssl, threading, time, unicodedata, uuid
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

DATA = os.environ.get("GS_DATA", "/data")
WEB = os.environ.get("GS_WEB", "/app/www")
SHARE = os.environ.get("GS_SHARE", "/share")
OPTS = os.environ.get("GS_OPTIONS", os.path.join(DATA, "options.json"))
PORT = int(os.environ.get("GS_PORT", "8099"))
FILE = os.path.join(DATA, "garagenstrom.json")
OLD_DOCS = os.path.join(DATA, "dokumente.json")
BAK = os.path.join(DATA, "sicherungen")
KEEP = 60
MAXB = 25 * 1024 * 1024
LOCK = threading.Lock()
MAIL_RE = re.compile(r"^[^@\s,;<>]+@[^@\s,;<>]+\.[^@\s,;<>]+$")


def options():
    try:
        with open(OPTS, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def ablage_dir():
    rel = str(options().get("ablage") or "garagenstrom/Dokumente").strip().strip("/")
    parts = [p for p in rel.split("/") if p and p not in (".", "..")]
    return os.path.join(SHARE, *parts) if parts else os.path.join(SHARE, "garagenstrom")


def safe_name(name, ext=".pdf"):
    n = name.replace("Ä", "Ae").replace("Ö", "Oe").replace("Ü", "Ue").replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss")
    n = unicodedata.normalize("NFKD", n).encode("ascii", "ignore").decode()
    n = re.sub(r"[^A-Za-z0-9._ -]+", "-", n).strip(" .-") or "Dokument"
    if not n.lower().endswith(ext):
        n += ext
    return n[:120]


def current():
    try:
        with open(FILE, "rb") as f:
            raw = f.read()
    except FileNotFoundError:
        return None, "0"
    return raw, hashlib.sha1(raw).hexdigest()[:16]


def write_atomic(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def daily_backup(raw):
    os.makedirs(BAK, exist_ok=True)
    name = os.path.join(BAK, "garagenstrom-" + time.strftime("%Y-%m-%d") + ".json")
    if not os.path.exists(name):
        with open(name, "wb") as f:
            f.write(raw)
    files = sorted(x for x in os.listdir(BAK) if x.endswith(".json"))
    for old in files[:-KEEP]:
        os.remove(os.path.join(BAK, old))


def docs_file():
    """Die Dokumentenliste liegt neben den PDFs im Ablageordner, damit sie eine Neuinstallation der App übersteht."""
    path = os.path.join(ablage_dir(), "dokumente.json")
    if not os.path.exists(path) and os.path.exists(OLD_DOCS):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(OLD_DOCS, "rb") as f:
            write_atomic(path, f.read())
        os.replace(OLD_DOCS, OLD_DOCS + ".verschoben")
    return path


def docs_load():
    try:
        with open(docs_file(), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def store_doc(doc):
    """Legt ein PDF ab. doc = {fn, year, pdf (base64), meta{...}}. Gibt den Listeneintrag zurück."""
    pdf = base64.b64decode(doc.get("pdf") or "", validate=False)
    if not pdf.startswith(b"%PDF"):
        raise ValueError("kein PDF")
    year = re.sub(r"[^0-9]", "", str(doc.get("year") or time.strftime("%Y")))[:4] or time.strftime("%Y")
    folder = os.path.join(ablage_dir(), year)
    os.makedirs(folder, exist_ok=True)
    base = safe_name(str(doc.get("fn") or "Dokument"))
    meta = {k: v for k, v in (doc.get("meta") or {}).items() if k in ("kind", "key", "pid", "name", "gar", "amt", "period")}
    today = time.strftime("%Y-%m-%d")
    with LOCK:
        lst = docs_load()
        # Dasselbe Dokument heute schon abgelegt und noch nicht versendet: Datei ersetzen statt Kopie anlegen
        same = next((x for x in reversed(lst) if not x.get("mail") and x.get("time", "").startswith(today)
                     and all(x.get(k) == meta.get(k) for k in ("kind", "key", "period", "amt"))
                     and os.path.isfile(os.path.join(SHARE, x["path"]))), None)
        if same:
            write_atomic(os.path.join(SHARE, same["path"]), pdf)
            same["time"] = time.strftime("%Y-%m-%dT%H:%M:%S")
            write_atomic(docs_file(), json.dumps(lst, ensure_ascii=False, indent=1).encode("utf-8"))
            return dict(same), pdf, base
    stem, ext = os.path.splitext(base)
    path, i = os.path.join(folder, base), 1
    while os.path.exists(path):
        with open(path, "rb") as f:
            if f.read() == pdf:
                break
        i += 1
        path = os.path.join(folder, "%s-%d%s" % (stem, i, ext))
    if not os.path.exists(path):
        write_atomic(path, pdf)
    entry = {"id": uuid.uuid4().hex[:12], "path": os.path.relpath(path, SHARE), "fn": os.path.basename(path),
             "time": time.strftime("%Y-%m-%dT%H:%M:%S"), **meta}
    with LOCK:
        lst = docs_load()
        lst.append(entry)
        write_atomic(docs_file(), json.dumps(lst, ensure_ascii=False, indent=1).encode("utf-8"))
    return entry, pdf, base


def mail_config():
    o = options()
    user = str(o.get("smtp_benutzer") or "").strip()
    sender = str(o.get("absender_adresse") or "").strip() or user
    ok = bool(str(o.get("smtp_server") or "").strip() and user and o.get("smtp_passwort") and MAIL_RE.match(sender or ""))
    return o, user, sender, ok


def send_mail(to_list, subject, body, pdf, fn):
    o, user, sender, ok = mail_config()
    if not ok:
        raise RuntimeError("Der Mailversand ist noch nicht eingerichtet (Home Assistant → Apps → Garagenstrom → Konfiguration).")
    host = str(o.get("smtp_server")).strip()
    port = int(o.get("smtp_port") or 587)
    msg = EmailMessage()
    name = str(o.get("absender_name") or "").strip()
    msg["From"] = formataddr((name, sender)) if name else sender
    msg["To"] = ", ".join(to_list)
    msg["Subject"] = subject
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain=sender.split("@", 1)[1])
    msg.set_content(body)
    msg.add_attachment(pdf, maintype="application", subtype="pdf", filename=fn)
    rcpt = list(to_list) + ([sender] if o.get("kopie_an_mich", True) and sender not in to_list else [])
    ctx = ssl.create_default_context()
    local = host in ("localhost", "127.0.0.1")
    try:
        if port == 465:
            s = smtplib.SMTP_SSL(host, port, timeout=30, context=ctx)
        else:
            s = smtplib.SMTP(host, port, timeout=30)
            s.ehlo()
            if s.has_extn("starttls"):
                s.starttls(context=ctx)
                s.ehlo()
            elif not local:
                s.quit()
                raise RuntimeError("Der Mailserver bietet keine Verschlüsselung an. Aus Sicherheitsgründen wurde nicht gesendet.")
        with s:
            s.login(user, str(o.get("smtp_passwort")))
            s.send_message(msg, from_addr=sender, to_addrs=rcpt)
    except smtplib.SMTPAuthenticationError:
        raise RuntimeError("Anmeldung beim Mailserver fehlgeschlagen. Bitte Benutzername und app-spezifisches Passwort prüfen.")
    except smtplib.SMTPRecipientsRefused:
        raise RuntimeError("Der Mailserver hat die Empfängeradresse abgelehnt.")
    except (socket.gaierror, socket.timeout, ConnectionError, OSError) as e:
        if isinstance(e, smtplib.SMTPException):
            raise RuntimeError("Fehler beim Senden: %s" % e)
        raise RuntimeError("Mailserver %s:%d nicht erreichbar (%s)." % (host, port, e.__class__.__name__))
    return sender, rcpt


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=WEB, **k)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, fmt, *args):
        if self.command != "GET":
            print("%s %s" % (self.command, fmt % args), flush=True)

    def send_json(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def p(self):
        return self.path.split("?", 1)[0]

    def body_json(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0 or n > MAXB:
            raise ValueError("zu groß oder leer")
        return json.loads(self.rfile.read(n).decode("utf-8"))

    def do_GET(self):
        p = self.p()
        if p == "/api/data":
            raw, rev = current()
            return self.send_json(200, {"rev": rev, "data": json.loads(raw) if raw else None})
        if p == "/api/config":
            o, user, sender, ok = mail_config()
            return self.send_json(200, {"mail": ok, "from": sender, "bcc": bool(o.get("kopie_an_mich", True)),
                                        "ablage": os.path.relpath(ablage_dir(), SHARE), "share": os.path.isdir(SHARE)})
        if p == "/api/docs":
            return self.send_json(200, docs_load())
        m = re.fullmatch(r"/api/docs/([0-9a-f]{12})", p)
        if m:
            e = next((x for x in docs_load() if x.get("id") == m.group(1)), None)
            path = e and os.path.normpath(os.path.join(SHARE, e["path"]))
            if not e or not path.startswith(os.path.normpath(SHARE) + os.sep) or not os.path.isfile(path):
                return self.send_error(404)
            with open(path, "rb") as f:
                data = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "application/pdf")
            self.send_header("Content-Disposition", 'inline; filename="%s"' % e["fn"])
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        if p in ("/", "/index.html"):
            self.path = "/index.html"
            return super().do_GET()
        self.send_error(404)

    def do_HEAD(self):
        self.send_error(405)

    def do_POST(self):
        p = self.p()
        try:
            req = self.body_json()
        except Exception:
            return self.send_json(400, {"error": "Ungültige Anfrage"})
        if p == "/api/docs":
            try:
                entry, _, _ = store_doc(req)
            except Exception as e:
                return self.send_json(500, {"error": "Ablage fehlgeschlagen: %s" % e})
            return self.send_json(200, entry)
        if p == "/api/mail":
            to = [x.strip() for x in re.split(r"[,;]", str(req.get("to") or "")) if x.strip()]
            if not to or not all(MAIL_RE.match(x) for x in to):
                return self.send_json(400, {"error": "Bitte eine gültige Empfängeradresse eingeben."})
            subj = str(req.get("subj") or "").replace("\r", " ").replace("\n", " ").strip()[:300]
            body = str(req.get("body") or "")
            if not mail_config()[3]:
                return self.send_json(400, {"error": "Der Mailversand ist noch nicht eingerichtet (Home Assistant → Apps → Garagenstrom → Konfiguration)."})
            try:
                entry, pdf, att = store_doc(req.get("doc") or {})
            except Exception as e:
                return self.send_json(500, {"error": "Ablage fehlgeschlagen: %s" % e})
            try:
                sender, rcpt = send_mail(to, subj, body, pdf, att)
            except RuntimeError as e:
                return self.send_json(502, {"error": str(e), "doc": entry})
            with LOCK:
                lst = docs_load()
                for x in lst:
                    if x["id"] == entry["id"]:
                        x["mail"] = {"to": to, "time": time.strftime("%Y-%m-%dT%H:%M:%S")}
                        entry = x
                write_atomic(docs_file(), json.dumps(lst, ensure_ascii=False, indent=1).encode("utf-8"))
            return self.send_json(200, {"ok": True, "doc": entry, "from": sender, "rcpt": rcpt})
        self.send_error(404)

    def do_PUT(self):
        if self.p() != "/api/data":
            return self.send_error(404)
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0 or n > MAXB:
            return self.send_json(413, {"error": "zu groß oder leer"})
        try:
            data = json.loads(self.rfile.read(n).decode("utf-8"))
            if not isinstance(data, dict) or "s" not in data or "people" not in data:
                raise ValueError
        except Exception:
            return self.send_json(400, {"error": "keine gültigen Garagenstrom-Daten"})
        with LOCK:
            raw, rev = current()
            if self.headers.get("X-Rev", "") != rev:
                return self.send_json(409, {"rev": rev, "data": json.loads(raw) if raw else None})
            if raw:
                daily_backup(raw)
            out = json.dumps(data, ensure_ascii=False, indent=1).encode("utf-8")
            write_atomic(FILE, out)
            new_rev = hashlib.sha1(out).hexdigest()[:16]
        self.send_json(200, {"rev": new_rev})


if __name__ == "__main__":
    os.makedirs(DATA, exist_ok=True)
    print("Garagenstrom läuft auf Port %d. Daten: %s, Ablage: %s, Mail: %s" % (
        PORT, FILE, ablage_dir(), "eingerichtet" if mail_config()[3] else "nicht eingerichtet"), flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
