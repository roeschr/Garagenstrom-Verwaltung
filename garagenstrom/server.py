"""Garagenstrom – Server der Home-Assistant-App.

- liefert die Web-App aus und speichert alle Daten als JSON in /data (in HA-Backups enthalten)
- legt PDFs im Freigabeordner /share/<ablage>/<Jahr>/ ab und führt eine Liste dazu
- verschickt E-Mails mit PDF-Anhang über den eingestellten Postausgangsserver (SMTP)
"""
import urllib.request, urllib.error
import base64, email, glob, hashlib, imaplib, json, os, re, smtplib, socket, ssl, threading, time, unicodedata, uuid
from email.header import decode_header, make_header
from email.utils import parseaddr, parsedate_to_datetime
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

DATA = os.environ.get("GS_DATA", "/data")
WEB = os.environ.get("GS_WEB", "/app/www")
CHANGELOG = os.environ.get("GS_CHANGELOG") or next((p for p in ("/app/CHANGELOG.md", os.path.join(os.path.dirname(os.path.abspath(__file__)), "CHANGELOG.md")) if os.path.isfile(p)), "")


def changelog():
    try:
        with open(CHANGELOG, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def app_version():
    v = (os.environ.get("GS_VERSION") or "").strip()
    if v and v not in ("null", "latest", "dev"):
        return v
    m = re.search(r"^##\s+(\d+\.\d+\.\d+)", changelog(), re.M)
    return m.group(1) if m else ""
SHARE = os.environ.get("GS_SHARE", "/share")
OPTS = os.environ.get("GS_OPTIONS", os.path.join(DATA, "options.json"))
PORT = int(os.environ.get("GS_PORT", "8099"))
FILE = os.path.join(DATA, "garagenstrom.json")
OLD_DOCS = os.path.join(DATA, "dokumente.json")
BAK = os.path.join(DATA, "sicherungen")
KEEP = 60
MAXB = 25 * 1024 * 1024
LOCK = threading.Lock()
INBOX = os.path.join(DATA, "posteingang.json")
DONE_FOLDER = "Garagenstrom-Zaehlerstaende"
IMAP_LOCK = threading.Lock()
IMAP_STATE = {"last": "", "error": "", "running": False, "err_since": ""}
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


def delete_docs(ids):
    """Entfernt Einträge aus dem Dokumentindex und löscht die Dateien, sofern kein anderer Eintrag sie noch nutzt."""
    ids = {str(i) for i in ids if re.fullmatch(r"[0-9a-f]{12}", str(i))}
    root = os.path.normpath(SHARE) + os.sep
    with LOCK:
        lst = docs_load()
        gone = [x for x in lst if x.get("id") in ids]
        keep = [x for x in lst if x.get("id") not in ids]
        used = {x.get("path") for x in keep}
        for x in gone:
            path = os.path.normpath(os.path.join(SHARE, x.get("path", "")))
            if x.get("path") not in used and path.startswith(root) and os.path.isfile(path):
                try:
                    os.remove(path)
                except OSError:
                    pass
        write_atomic(docs_file(), json.dumps(keep, ensure_ascii=False, indent=1).encode("utf-8"))
    return gone


def docs_check():
    """Abgleich Dokumentenliste und Ablageordner: Einträge ohne Datei und PDFs ohne Eintrag."""
    lst = docs_load()
    missing = [{"id": x.get("id"), "fn": x.get("fn", ""), "path": x.get("path", ""), "kind": x.get("kind", ""), "name": x.get("name", "")}
               for x in lst if not os.path.isfile(os.path.join(SHARE, x.get("path", "")))]
    used = {os.path.normpath(x.get("path", "")) for x in lst}
    orphan, root = [], ablage_dir()
    for d, _, fs in os.walk(root):
        for f in fs:
            if f.lower().endswith(".pdf"):
                rel = os.path.normpath(os.path.relpath(os.path.join(d, f), SHARE))
                if rel not in used:
                    orphan.append(rel)
    return {"missing": missing, "orphan": sorted(orphan)[:200]}


def adopt_docs(paths):
    """Nimmt PDFs aus dem Ablageordner, die in der Liste fehlen, als „Sonstiges“ in die Liste auf."""
    root = os.path.normpath(ablage_dir()) + os.sep
    added = []
    with LOCK:
        lst = docs_load()
        used = {os.path.normpath(x.get("path", "")) for x in lst}
        for rel in paths or []:
            rel = os.path.normpath(str(rel))
            full = os.path.normpath(os.path.join(SHARE, rel))
            if rel in used or not full.startswith(root) or not full.lower().endswith(".pdf") or not os.path.isfile(full):
                continue
            t = time.localtime(os.path.getmtime(full))
            e = {"id": uuid.uuid4().hex[:12], "path": rel, "fn": os.path.basename(full), "time": time.strftime("%Y-%m-%dT%H:%M:%S", t),
                 "kind": "scan", "sub": "sonst", "title": os.path.splitext(os.path.basename(full))[0][:120], "date": time.strftime("%Y-%m-%d", t),
                 "note": "Beim Abgleich im Ablageordner gefunden"}
            lst.append(e)
            used.add(rel)
            added.append(e)
        write_atomic(docs_file(), json.dumps(lst, ensure_ascii=False, indent=1).encode("utf-8"))
    return added


DOC_META = ("kind", "key", "pid", "name", "gar", "amt", "period", "title", "sub", "note", "date", "rid")
EDITABLE = ("pid", "name", "gar", "title", "sub", "note", "date", "rid")


def update_doc(did, changes):
    """Ändert Zuordnung und Beschreibung eines eingescannten oder hochgeladenen Dokuments."""
    with LOCK:
        lst = docs_load()
        e = next((x for x in lst if x.get("id") == did), None)
        if not e:
            return None
        for k in EDITABLE:
            if k in changes:
                v = str(changes.get(k) or "").strip()[:2000]
                if v:
                    e[k] = v
                else:
                    e.pop(k, None)
        write_atomic(docs_file(), json.dumps(lst, ensure_ascii=False, indent=1).encode("utf-8"))
    return e


def store_doc(doc):
    """Legt ein PDF ab. doc = {fn, year, pdf (base64), meta{...}}. Gibt den Listeneintrag zurück."""
    pdf = base64.b64decode(doc.get("pdf") or "", validate=False)
    if not pdf.startswith(b"%PDF"):
        raise ValueError("kein PDF")
    year = re.sub(r"[^0-9]", "", str(doc.get("year") or time.strftime("%Y")))[:4] or time.strftime("%Y")
    folder = os.path.join(ablage_dir(), year)
    os.makedirs(folder, exist_ok=True)
    base = safe_name(str(doc.get("fn") or "Dokument"))
    meta = {k: v for k, v in (doc.get("meta") or {}).items() if k in DOC_META}
    today = time.strftime("%Y-%m-%d")
    with LOCK:
        lst = docs_load()
        # Dasselbe Dokument heute schon abgelegt und noch nicht versendet: Datei ersetzen statt Kopie anlegen
        same = next((x for x in reversed(lst) if meta.get("kind") != "scan" and not x.get("mail") and x.get("time", "").startswith(today)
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


def send_mail(to_list, subject, body, pdf, fn, reply_to=""):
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
    if reply_to and MAIL_RE.match(reply_to):
        msg["Reply-To"] = reply_to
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
    sent_error = ""
    if o.get("in_gesendet_ablegen", True):
        try:
            save_sent(o, user, msg)
        except Exception as e:
            sent_error = "Die Mail wurde gesendet, aber nicht im Ordner „Gesendet“ abgelegt (%s)." % (str(e) or e.__class__.__name__)
    return sender, rcpt, sent_error


SENT_NAMES = ("Sent Messages", "Sent", "Gesendet", "Gesendete Objekte", "Gesendete Elemente", "INBOX.Sent", "INBOX/Sent")


def sent_folder(im):
    """Sucht den Gesendet-Ordner: zuerst per Kennzeichen \\Sent (RFC 6154), sonst über übliche Namen (iCloud: Sent Messages)."""
    typ, data = im.list()
    names = []
    for line in (data or []) if typ == "OK" else []:
        if isinstance(line, tuple):
            line = line[0]
        if not isinstance(line, bytes):
            continue
        m = re.match(rb'\((?P<flags>[^)]*)\) (?:"[^"]*"|NIL) (?P<name>.+)$', line.strip())
        if not m:
            continue
        name = m.group("name").decode("utf-8", "replace").strip()
        if name.startswith('"') and name.endswith('"'):
            name = name[1:-1].replace('\\"', '"').replace("\\\\", "\\")
        if b"\\sent" in m.group("flags").lower():
            return name
        names.append(name)
    low = {n.lower(): n for n in names}
    for n in SENT_NAMES:
        if n.lower() in low:
            return low[n.lower()]
    return "Sent Messages"


def save_sent(o, user, msg):
    """Legt die gesendete Mail per IMAP APPEND im Gesendet-Ordner ab. Testbetrieb: GS_SENT_DIR bekommt eine .eml-Datei."""
    raw = msg.as_bytes()
    test_dir = os.environ.get("GS_SENT_DIR")
    if test_dir:
        with open(os.path.join(test_dir, "%d-%s.eml" % (time.time() * 1000, uuid.uuid4().hex[:6])), "wb") as fh:
            fh.write(raw)
        return "test"
    host = str(o.get("imap_server") or "imap.mail.me.com").strip()
    port = int(o.get("imap_port") or 993)
    im = imaplib.IMAP4_SSL(host, port, ssl_context=ssl.create_default_context(), timeout=30)
    try:
        im.login(user, str(o.get("smtp_passwort")))
        folder = sent_folder(im)
        q = '"%s"' % folder.replace("\\", "\\\\").replace('"', '\\"')
        typ, data = im.append(q, r"(\Seen)", imaplib.Time2Internaldate(time.time()), raw)
        if typ != "OK":
            raise RuntimeError("Server meldet: %s" % (data[0].decode("utf-8", "replace") if data and isinstance(data[0], bytes) else typ))
        return folder
    finally:
        try:
            im.logout()
        except Exception:
            pass


# ---------- Zählerstand-Postfach (IMAP) ----------
def zaddr():
    return str(options().get("zaehlerstand_adresse") or "").strip().lower()


def inbox_load():
    try:
        with open(INBOX, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"items": [], "seen": []}


def inbox_save(box):
    write_atomic(INBOX, json.dumps(box, ensure_ascii=False, indent=1).encode("utf-8"))


def photo_dir():
    return os.path.join(ablage_dir(), "Zaehlerstand-Fotos")


def dh(v):
    try:
        return str(make_header(decode_header(v or "")))
    except Exception:
        return v or ""


def parse_message(raw, uid):
    """Zerlegt eine Mail in Absender, Betreff, Text und Fotos."""
    msg = email.message_from_bytes(raw)
    name, addr = parseaddr(dh(msg.get("From")))
    try:
        date = parsedate_to_datetime(msg.get("Date")).astimezone().strftime("%Y-%m-%d")
    except Exception:
        date = time.strftime("%Y-%m-%d")
    text, html, photos = "", "", []
    for part in msg.walk():
        if part.is_multipart():
            continue
        ct = part.get_content_type()
        fn = part.get_filename()
        payload = part.get_payload(decode=True) or b""
        if ct.startswith("image/") and payload and len(photos) < 4:
            ext = {"image/jpeg": ".jpg", "image/png": ".png", "image/heic": ".heic", "image/heif": ".heic", "image/webp": ".webp"}.get(ct, ".jpg")
            d = os.path.join(photo_dir(), date[:4])
            os.makedirs(d, exist_ok=True)
            p = os.path.join(d, "%s-%d%s" % (uid, len(photos) + 1, ext))
            write_atomic(p, payload)
            photos.append({"path": os.path.relpath(p, SHARE), "type": ct})
        elif ct == "text/plain" and not fn and not text:
            text = payload.decode(part.get_content_charset() or "utf-8", "replace")
        elif ct == "text/html" and not fn and not html:
            html = payload.decode(part.get_content_charset() or "utf-8", "replace")
    if not text and html:
        text = re.sub(r"<br\s*/?>|</p>|</div>", "\n", html, flags=re.I)
        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"&nbsp;", " ", text)
    # zitierte Antwort und Signaturen abschneiden
    lines = []
    for l in text.replace("\r", "").split("\n"):
        if l.startswith(">") or re.match(r"^\s*(Am .+ schrieb|On .+ wrote|-----\s*Original|Von:\s)", l):
            break
        lines.append(l)
    return {"id": str(uid), "from": addr.lower(), "name": name, "subject": dh(msg.get("Subject")), "date": date,
            "text": "\n".join(lines).strip()[:4000], "full": text.replace("\r", "").strip()[:12000], "photos": photos, "status": "neu", "got": time.strftime("%Y-%m-%dT%H:%M:%S")}


def fetch_inbox():
    """Holt neue Mails an die Zählerstand-Adresse. Testbetrieb: GS_IMAP_DIR mit .eml-Dateien."""
    target = zaddr()
    if not target:
        IMAP_STATE.update(error="Keine Adresse für Zählerstände eingestellt.", last=time.strftime("%Y-%m-%dT%H:%M:%S"))
        return 0
    if not IMAP_LOCK.acquire(blocking=False):
        return 0
    new = 0
    try:
        IMAP_STATE["running"] = True
        box = inbox_load()
        seen = set(box.get("seen", []))
        test_dir = os.environ.get("GS_IMAP_DIR")
        if test_dir:
            for f in sorted(glob.glob(os.path.join(test_dir, "*.eml"))):
                uid = "t" + os.path.splitext(os.path.basename(f))[0]
                if uid in seen:
                    continue
                with open(f, "rb") as fh:
                    raw = fh.read()
                m = email.message_from_bytes(raw)
                rc = " ".join([m.get("To", ""), m.get("Cc", ""), m.get("Delivered-To", "")]).lower()
                seen.add(uid)
                if target not in rc:
                    continue
                box["items"].append(parse_message(raw, uid))
                new += 1
        else:
            o, user, sender, ok = mail_config()
            if not ok:
                raise RuntimeError("Mail-Zugangsdaten fehlen (Konfiguration).")
            host = str(o.get("imap_server") or "imap.mail.me.com").strip()
            port = int(o.get("imap_port") or 993)
            im = imaplib.IMAP4_SSL(host, port, ssl_context=ssl.create_default_context(), timeout=30)
            try:
                im.login(user, str(o.get("smtp_passwort")))
                im.select("INBOX")
                g = time.gmtime(time.time() - 120 * 86400)
                since = "%02d-%s-%d" % (g.tm_mday, ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][g.tm_mon - 1], g.tm_year)
                typ, data = im.uid("SEARCH", None, "SINCE", since, "OR", "TO", '"%s"' % target, "CC", '"%s"' % target)
                uids = (data[0] or b"").decode().split() if typ == "OK" else []
                for u in uids:
                    if u in seen:
                        continue
                    typ, msgdata = im.uid("FETCH", u, "(BODY.PEEK[])")
                    raw = next((x[1] for x in msgdata if isinstance(x, tuple)), None)
                    seen.add(u)
                    if raw:
                        box["items"].append(parse_message(raw, u))
                        new += 1
            finally:
                try:
                    im.logout()
                except Exception:
                    pass
        box["seen"] = sorted(seen)[-5000:]
        box["items"] = box["items"][-500:]
        inbox_save(box)
        IMAP_STATE.update(error="", last=time.strftime("%Y-%m-%dT%H:%M:%S"))
    except imaplib.IMAP4.error as e:
        IMAP_STATE.update(error="Anmeldung oder Abruf beim Postfach fehlgeschlagen (%s)." % e, last=time.strftime("%Y-%m-%dT%H:%M:%S"))
    except Exception as e:
        IMAP_STATE.update(error="Postfach nicht erreichbar (%s: %s)." % (e.__class__.__name__, e), last=time.strftime("%Y-%m-%dT%H:%M:%S"))
    finally:
        IMAP_STATE["running"] = False
        if IMAP_STATE["error"]:
            IMAP_STATE["err_since"] = IMAP_STATE.get("err_since") or time.strftime("%Y-%m-%dT%H:%M:%S")
        else:
            IMAP_STATE["err_since"] = ""
        IMAP_LOCK.release()
    return new


def file_away(uid):
    """Verschiebt eine erledigte Mail im Postfach in den Ordner Garagenstrom-Zaehlerstaende."""
    if os.environ.get("GS_IMAP_DIR") or uid.startswith("t"):
        return
    o, user, sender, ok = mail_config()
    if not ok:
        return
    try:
        im = imaplib.IMAP4_SSL(str(o.get("imap_server") or "imap.mail.me.com"), int(o.get("imap_port") or 993), ssl_context=ssl.create_default_context(), timeout=30)
        try:
            im.login(user, str(o.get("smtp_passwort")))
            im.create(DONE_FOLDER)
            im.select("INBOX")
            try:
                typ, _ = im.uid("MOVE", uid, DONE_FOLDER)
            except imaplib.IMAP4.error:
                typ = "NO"
            if typ != "OK":
                if im.uid("COPY", uid, DONE_FOLDER)[0] == "OK":
                    im.uid("STORE", uid, "+FLAGS", r"(\Deleted)")
                    im.expunge()
        finally:
            im.logout()
    except Exception as e:
        print("Verschieben im Postfach fehlgeschlagen: %s" % e, flush=True)


def inbox_loop():
    while True:
        try:
            mins = int(options().get("abruf_minuten", 10) or 0)
        except Exception:
            mins = 10
        if mins > 0 and zaddr():
            n = fetch_inbox()
            if n:
                print("%d neue Zählerstand-Mail(s)" % n, flush=True)
        time.sleep(max(mins, 1) * 60)


class Handler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript", ".mjs": "text/javascript"}

    def __init__(self, *a, **k):
        super().__init__(*a, directory=WEB, **k)

    def foreign(self):
        """Schreibende Anfragen nur von der eigenen Seite: echtes JSON und nicht von einer fremden Webseite.

        Ein JSON-Content-Type zwingt den Browser bei fremden Seiten zu einer Vorabanfrage, die hier nie
        beantwortet wird. Sec-Fetch-Site meldet moderne Browser zusätzlich direkt."""
        ct = (self.headers.get("Content-Type") or "").split(";", 1)[0].strip().lower()
        return ct != "application/json" or (self.headers.get("Sec-Fetch-Site") or "").lower() == "cross-site"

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
            return self.send_json(200, {"mail": ok, "from": sender, "bcc": bool(o.get("kopie_an_mich", True)), "zaddr": zaddr(),
                                        "ablage": os.path.relpath(ablage_dir(), SHARE), "share": os.path.isdir(SHARE),
                                        "version": app_version()})
        if p == "/api/changelog":
            data = changelog().encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/markdown; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        if p == "/api/docs":
            return self.send_json(200, docs_load())
        if p == "/api/docs/check":
            return self.send_json(200, docs_check())
        if p == "/api/push":
            svc, hour = push_cfg()
            st = push_load()
            return self.send_json(200, {"dienst": svc, "uhrzeit": hour, "token": bool(sup_token()),
                                        "findings": push_findings(), "sent": st.get("sent", ""), "last": st.get("last", []),
                                        "error": PUSH_STATE.get("error", "")})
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
        if p == "/api/inbox":
            box = inbox_load()
            return self.send_json(200, {"items": box.get("items", []), "state": IMAP_STATE, "addr": zaddr()})
        m = re.fullmatch(r"/api/inbox/photo/([A-Za-z0-9]+)/(\d)", p)
        if m:
            it = next((x for x in inbox_load().get("items", []) if x["id"] == m.group(1)), None)
            ph = it and it["photos"][int(m.group(2))] if it and int(m.group(2)) < len(it["photos"]) else None
            path = ph and os.path.normpath(os.path.join(SHARE, ph["path"]))
            if not ph or not path.startswith(os.path.normpath(SHARE) + os.sep) or not os.path.isfile(path):
                return self.send_error(404)
            with open(path, "rb") as f:
                data = f.read()
            self.send_response(200)
            self.send_header("Content-Type", ph.get("type") or "image/jpeg")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        if p in ("/", "/index.html", "/qrcode.js", "/abrechnung.js", "/abgleich.js") or re.fullmatch(r"/lib/[A-Za-z0-9._-]+\.m?js", p):
            self.path = "/index.html" if p == "/" else p
            return super().do_GET()
        self.send_error(404)

    def do_HEAD(self):
        self.send_error(405)

    def do_POST(self):
        p = self.p()
        if self.foreign():
            return self.send_json(403, {"error": "Anfrage abgelehnt"})
        try:
            req = self.body_json()
        except Exception:
            return self.send_json(400, {"error": "Ungültige Anfrage"})
        if p == "/api/inbox/fetch":
            n = fetch_inbox()
            return self.send_json(200, {"new": n, "state": IMAP_STATE})
        m = re.fullmatch(r"/api/inbox/([A-Za-z0-9]+)", p)
        if m:
            st = str(req.get("status") or "")
            if st not in ("übernommen", "verworfen", "gelesen", "neu"):
                return self.send_json(400, {"error": "Status unbekannt"})
            with LOCK:
                box = inbox_load()
                it = next((x for x in box["items"] if x["id"] == m.group(1)), None)
                if not it:
                    return self.send_json(404, {"error": "nicht gefunden"})
                it["status"] = st
                it["done"] = time.strftime("%Y-%m-%dT%H:%M:%S")
                inbox_save(box)
            if st != "neu":
                threading.Thread(target=file_away, args=(it["id"],), daemon=True).start()
            return self.send_json(200, it)
        if p == "/api/push/test":
            f = push_findings()
            try:
                push_send("Garagenstrom: Test", "Die Mitteilungen funktionieren." + ("\nGerade offen: " + "; ".join(f) if f else " Gerade ist nichts offen."))
            except RuntimeError as e:
                PUSH_STATE["error"] = str(e)
                return self.send_json(400, {"error": str(e)})
            PUSH_STATE["error"] = ""
            return self.send_json(200, {"ok": True})
        m = re.fullmatch(r"/api/docs/([0-9a-f]{12})/meta", p)
        if m:
            e = update_doc(m.group(1), req)
            return self.send_json(200, e) if e else self.send_json(404, {"error": "Dokument nicht gefunden"})
        if p == "/api/docs/adopt":
            return self.send_json(200, {"added": adopt_docs(req.get("paths") or [])})
        if p == "/api/docs/delete":
            gone = delete_docs(req.get("ids") or [])
            return self.send_json(200, {"deleted": gone})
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
                sender, rcpt, sent_error = send_mail(to, subj, body, pdf, att, str(req.get("reply_to") or ""))
            except RuntimeError as e:
                return self.send_json(502, {"error": str(e), "doc": entry})
            with LOCK:
                lst = docs_load()
                for x in lst:
                    if x["id"] == entry["id"]:
                        x["mail"] = {"to": to, "time": time.strftime("%Y-%m-%dT%H:%M:%S")}
                        entry = x
                write_atomic(docs_file(), json.dumps(lst, ensure_ascii=False, indent=1).encode("utf-8"))
            return self.send_json(200, {"ok": True, "doc": entry, "from": sender, "rcpt": rcpt, "sent_error": sent_error})
        self.send_error(404)

    def do_PUT(self):
        if self.p() != "/api/data":
            return self.send_error(404)
        if self.foreign():
            return self.send_json(403, {"error": "Anfrage abgelehnt"})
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


# ---------- Push-Mitteilungen über Home Assistant ----------
PUSH_FILE = os.path.join(DATA, "push.json")
PUSH_STATE = {"error": ""}
SUP = os.environ.get("GS_SUPERVISOR_URL", "http://supervisor")


def sup_token():
    """Zugangsschlüssel für Home Assistant. s6-overlay gibt der App die Umgebung nicht immer weiter; dann liegt er als Datei vor."""
    tok = os.environ.get("SUPERVISOR_TOKEN") or os.environ.get("HASSIO_TOKEN") or ""
    if tok:
        return tok.strip()
    for path in ("/run/s6/container_environment/SUPERVISOR_TOKEN", "/var/run/s6/container_environment/SUPERVISOR_TOKEN"):
        try:
            with open(path, encoding="utf-8") as f:
                tok = f.read().strip()
            if tok:
                return tok
        except OSError:
            pass
    return ""


def push_cfg():
    o = options()
    svc = re.sub(r"^notify\.", "", str(o.get("push_dienst") or "").strip())
    try:
        hour = int(o.get("push_uhrzeit", 18))
    except (TypeError, ValueError):
        hour = 18
    return svc, max(0, min(23, hour))


def push_load():
    try:
        with open(PUSH_FILE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def push_save(st):
    write_atomic(PUSH_FILE, json.dumps(st, ensure_ascii=False, indent=1).encode("utf-8"))


def _shift(iso, days):
    return time.strftime("%Y-%m-%d", time.localtime(time.mktime(time.strptime(iso, "%Y-%m-%d")) + days * 86400 + 7200))


def push_findings(today=None):
    """Was gerade gemeldet werden sollte: Liste kurzer Sätze."""
    today = today or time.strftime("%Y-%m-%d")
    raw, _ = current()
    try:
        d = json.loads(raw) if raw else {}
    except Exception:
        d = {}
    out = []
    people = {p.get("id"): p for p in d.get("people", [])}
    gar = {g.get("id"): g for g in d.get("garages", [])}

    def who(key):
        if key.startswith("p:"):
            p = people.get(key[2:], {})
            gs = [g.get("no", "") for g in gar.values() if g.get("pid") == key[2:]]
            return ("%s %s" % (", ".join(gs), p.get("ln", ""))).strip()
        g = gar.get(key, {})
        p = people.get(g.get("pid"), {})
        return ("%s %s" % (g.get("no", "?"), p.get("ln", ""))).strip()

    late = []
    for k, p in (d.get("pay") or {}).items():
        if not isinstance(p, dict) or p.get("st") == "bezahlt" or not p.get("due") or p["due"] >= today:
            continue
        parts = k.split("|")
        if len(parts) >= 3:
            late.append(who("|".join(parts[2:])))
    if late:
        out.append("%d %s überfällig: %s" % (len(late), "Zahlung" if len(late) == 1 else "Zahlungen", ", ".join(sorted(late)[:6]) + (" …" if len(late) > 6 else "")))

    # Verjährung (§§ 195, 199 BGB): 3 Jahre ab Ende des Jahres der Fälligkeit. Ab Oktober des letzten Jahres melden.
    ty, aut, soon, gone = int(today[:4]), today[5:7] >= "10", [], []
    for k, p in (d.get("pay") or {}).items():
        if not isinstance(p, dict) or p.get("st") == "bezahlt" or not p.get("due"):
            continue
        parts = k.split("|")
        try:
            y = int(p["due"][:4]) + 3
        except ValueError:
            continue
        if len(parts) >= 3 and (y < ty or (y == ty and aut)):
            (gone if y < ty else soon).append(who("|".join(parts[2:])))
    if soon:
        out.append("Verjährt am 31.12.%d, falls nichts unternommen wird: %s" % (ty, ", ".join(sorted(soon)[:6]) + (" …" if len(soon) > 6 else "")))
    if gone:
        out.append("Bereits verjährt und noch offen: %s" % (", ".join(sorted(gone)[:6]) + (" …" if len(gone) > 6 else "")))

    a = d.get("abl") or {}
    if a.get("due") and a["due"] < today:
        try:
            y = int(a.get("year"))
        except (TypeError, ValueError):
            y = int(a["due"][:4])
        w0, w1 = "%d-11-01" % y, "%d-02-15" % (y + 1)
        rd = d.get("readings", [])
        miss = []
        for g in sorted(gar.values(), key=lambda x: x.get("no", "")):
            ms = [m for m in d.get("meters", []) if m.get("g") == g.get("id") and not m.get("out")]
            if not ms or not any(r.get("m") == m.get("id") and w0 <= r.get("d", "") <= w1 for m in ms for r in rd):
                miss.append(g.get("no", "?"))
        if miss:
            out.append("Ablesefrist %s.%s.%s vorbei, es fehlen noch Stände: %s" % (a["due"][8:10], a["due"][5:7], a["due"][:4], ", ".join(miss[:10]) + (" …" if len(miss) > 10 else "")))

    # Ablesetag des Versorgers: eine Woche vorher, am Tag, und danach, solange der Hauptzählerstand fehlt
    vd = a.get("vdate") or ""
    if re.match(r"^\d{4}-\d{2}-\d{2}$", vd):
        n = round((time.mktime(time.strptime(vd, "%Y-%m-%d")) - time.mktime(time.strptime(today, "%Y-%m-%d"))) / 86400)
        mains = {m.get("id") for m in d.get("meters", []) if m.get("g") == "main"}
        done = False
        for r in d.get("readings", []):
            try:
                if r.get("m") in mains and abs(round((time.mktime(time.strptime(r.get("d", ""), "%Y-%m-%d")) - time.mktime(time.strptime(vd, "%Y-%m-%d"))) / 86400)) <= 3:
                    done = True
            except ValueError:
                pass
        vt = "%s.%s.%s" % (vd[8:10], vd[5:7], vd[:4])
        if not done and 1 <= n <= 7:
            out.append("Ablesung des Versorgers am %s: Hauptzähler an dem Tag ablesen, melden und in der App eintragen" % vt)
        elif not done and n == 0:
            out.append("Heute Ablesung des Versorgers: Hauptzähler ablesen, melden und in der App eintragen")
        elif not done and -14 <= n < 0:
            out.append("Hauptzählerstand zur Ablesung des Versorgers am %s fehlt noch in der App" % vt)

    es = IMAP_STATE.get("err_since") or ""
    if zaddr() and es and time.time() - time.mktime(time.strptime(es, "%Y-%m-%dT%H:%M:%S")) > 86400:
        out.append("Der Abruf des Zählerstand-Postfachs schlägt seit %s.%s. fehl: %s" % (es[8:10], es[5:7], IMAP_STATE.get("error", "")))
    return out


_SELF = {}


def self_slug():
    if "slug" in _SELF:
        return _SELF["slug"]
    slug = ""
    tok = sup_token()
    if tok:
        try:
            req = urllib.request.Request(SUP + "/addons/self/info", headers={"Authorization": "Bearer " + tok})
            with urllib.request.urlopen(req, timeout=10) as r:
                slug = (json.loads(r.read().decode("utf-8")).get("data") or {}).get("slug", "")
        except Exception:
            slug = ""
    _SELF["slug"] = slug
    return slug


def push_send(title, message):
    svc, _ = push_cfg()
    if not svc:
        raise RuntimeError("Kein Benachrichtigungsdienst eingetragen (Home Assistant → Apps → Garagenstrom → Konfiguration → Push-Dienst).")
    tok = sup_token()
    if not tok:
        raise RuntimeError("Kein Zugang zu Home Assistant (SUPERVISOR_TOKEN fehlt). Läuft die App als Home-Assistant-App?")
    if not re.fullmatch(r"[a-z0-9_]+", svc):
        raise RuntimeError("Der Dienstname „%s“ ist ungültig. Er sieht aus wie mobile_app_ronnys_iphone." % svc)
    body = {"title": title, "message": message}
    slug = self_slug()
    if slug:
        body["data"] = {"url": "/hassio/ingress/" + slug, "clickAction": "/hassio/ingress/" + slug}
    req = urllib.request.Request(SUP + "/core/api/services/notify/" + svc, data=json.dumps(body).encode("utf-8"),
                                 headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            r.read()
    except urllib.error.HTTPError as e:
        if e.code in (400, 404):
            raise RuntimeError("Home Assistant kennt den Dienst notify.%s nicht (Fehler %d). Bitte den Namen prüfen." % (svc, e.code))
        raise RuntimeError("Home Assistant hat die Mitteilung abgelehnt (Fehler %d)." % e.code)
    except Exception as e:
        raise RuntimeError("Home Assistant nicht erreichbar (%s)." % e)


def push_tick(now=None):
    """Einmal am Tag ab der eingestellten Uhrzeit prüfen; senden nur bei Neuem oder nach 7 Tagen."""
    svc, hour = push_cfg()
    if not svc:
        return None
    now = now or time.localtime()
    today = time.strftime("%Y-%m-%d", now)
    st = push_load()
    if now.tm_hour < hour or st.get("checked") == today:
        return None
    st["checked"] = today
    f = push_findings(today)
    sent = None
    if f:
        h = hashlib.sha1("\n".join(f).encode("utf-8")).hexdigest()[:12]
        if h != st.get("hash") or not st.get("sent") or _shift(st["sent"], 7) <= today:
            try:
                push_send("Garagenstrom", "\n".join(f))
                st.update(hash=h, sent=today, last=f)
                PUSH_STATE["error"] = ""
                sent = f
            except RuntimeError as e:
                PUSH_STATE["error"] = str(e)
                st["checked"] = ""
    else:
        st["hash"] = ""
    push_save(st)
    return sent


def push_loop():
    while True:
        try:
            push_tick()
        except Exception as e:
            PUSH_STATE["error"] = "Prüfung fehlgeschlagen: %s" % e
        time.sleep(300)


if __name__ == "__main__":
    os.makedirs(DATA, exist_ok=True)
    print("Garagenstrom läuft auf Port %d. Daten: %s, Ablage: %s, Mail: %s" % (
        PORT, FILE, ablage_dir(), "eingerichtet" if mail_config()[3] else "nicht eingerichtet"), flush=True)
    threading.Thread(target=inbox_loop, daemon=True).start()
    threading.Thread(target=push_loop, daemon=True).start()
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
