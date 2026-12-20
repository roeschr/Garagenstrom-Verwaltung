# Garagenstrom

Stromabrechnung für die Garagengemeinschaft: Nutzer, Garagen, Zähler, Zählerstände,
Abrechnungen als PDF, Zahlungserinnerungen und Mahnungen.

## Bedienen

- **In Home Assistant:** Eintrag „Garagenstrom“ in der Seitenleiste. Es gilt deine
  Home-Assistant-Anmeldung, auch unterwegs über die Home-Assistant-App oder Nabu Casa.
- **Im normalen Browserfenster:** In der App oben rechts auf „Eigenes Fenster“ klicken.
- **Direkt im Heimnetz (optional):** Unter „Konfiguration → Netzwerk“ bei Port 8099 eine
  Portnummer eintragen, z. B. `8099`, und die App neu starten. Danach erreichst du sie unter
  `http://homeassistant.local:8099`. Achtung: Über diesen Port gibt es **keine Anmeldung**.
  Den Port deshalb nie in der FRITZ!Box freigeben.

## Daten

Alle Daten liegen als `garagenstrom.json` im Datenordner der App und sind in den
Home-Assistant-Backups enthalten. Zusätzlich legt die App einmal pro Tag eine Kopie unter
`sicherungen/` ab und behält die letzten 60 Tage.

Jede Änderung wird nach einer halben Sekunde gespeichert. Ist der Server kurz nicht
erreichbar, hält der Browser die Änderungen fest und reicht sie nach. Wurde inzwischen auf
einem anderen Gerät gespeichert, lädt die App diesen Stand und meldet es oben rechts. Deine eigene letzte
Änderung ist dabei nicht verloren: Mit „Meine Änderung erneut anwenden“ führt die App sie mit dem Stand vom
anderen Gerät zusammen. Was nur auf einer Seite geändert wurde, bleibt erhalten (z. B. ein neuer Zählerstand hier und
eine als bezahlt markierte Abrechnung dort). Wurde dasselbe Feld auf beiden Geräten geändert, gilt deine Fassung.
„Verwerfen“ behält nur den Stand vom anderen Gerät.

**Wichtig für Backups:** Die Dokumente (PDFs der Abrechnungen, Briefe, Scans) liegen nicht im Datenordner, sondern
im Freigabeordner `share` unter `garagenstrom/`. Damit ein Backup vollständig ist, muss in Home Assistant unter
Einstellungen → System → Backups → Automatische Backups konfigurieren bei den Daten sowohl diese App als auch
der Ordner „Share“ ausgewählt sein. Fehlt der Ordner,
sind nach einer Wiederherstellung zwar alle Daten da, aber die abgelegten PDFs fehlen.

## Daten übernehmen

In der bisherigen Version „Alle Daten als JSON exportieren“, dann hier unter
„Einstellungen → Datensicherung“ die Datei bei „Sicherung wiederherstellen“ auswählen.

## Abrechnungszeitraum und Hochrechnung

**Welcher Zeitraum gilt?** Im Reiter „Abrechnung“ oben unter „Abrechnungszeitraum“. Standard ist ein ganzes
Kalenderjahr (01.01. bis 31.12.), beim ersten Start das Vorjahr. Mit „frei wählen (Zwischenabrechnung)“ gibst du
Von und Bis selbst an; Grundpreis und Messstellenbetrieb werden dann anteilig nach Tagen (Tage/365) berechnet.
Gilt ab einem Tag innerhalb des Zeitraums ein neuer Tarif, werden Arbeitspreis, Grundpreis und
Messstellenbetrieb nach Tagen aufgeteilt (Verbrauch gleichmäßig über die Tage verteilt); die Abrechnung nennt beide
Teilzeiträume.

**Welche Zählerstände zählen?** Das legt „Zählerstände zum Stichtag“ im Reiter „Abrechnung“ fest.

*Nächstgelegener Stand* (Standard): Je Zähler der Stand, der am nächsten am Beginn bzw. am Tag nach dem Ende des
Zeitraums liegt, höchstens 60 Tage entfernt (bei einem kürzeren freien Zeitraum höchstens die halbe Länge). Ein am
10.01. abgelesener Stand zählt also als Endstand des Vorjahres und als Anfangsstand des neuen Jahres. Ein- und
Ausbaustände bei einem Zählerwechsel gelten exakt. Fehlt ein Stand, wartet die Abrechnung darauf: Von
selbst geht nie eine Hochrechnung in die Abrechnung ein.

**Fehlenden Stand schätzen:** Kommt ein Stand nicht mehr, zeigt die Abrechnung bei der betroffenen Garage (sobald der
Zeitraum vorbei ist und die Abrechnung noch nicht verschickt wurde) den Knopf
„Garage …: Endstand schätzen“ (bzw. Anfangsstand). Geschätzt wird aus dem Durchschnittsverbrauch pro Tag zwischen
dem letzten echten Stand und dem frühesten echten Stand bis zu 2 Jahre davor (mindestens 14 Tage auseinander),
fortgeschrieben bis zum Stichtag. Beispiel: 0 kWh am 01.01.2024, 547 kWh am 01.07.2025 ergibt 1 kWh pro Tag, also
547 + 184 = 731 kWh zum 01.01.2026. Vor dem Speichern zeigt die App Wert und Grundlage und fragt nach. Der Stand
wird als „geschätzt“ gespeichert, in Abrechnung und PDF so gekennzeichnet, und die Abrechnung erklärt, dass die
Abweichung mit der nächsten Abrechnung ausgeglichen wird. Das geschieht von selbst: Der geschätzte Stand ist der
Anfangsstand des Folgezeitraums, die nächste echte Ablesung korrigiert den Verbrauch dort. Kommt der echte Stand
doch noch vor dem Versand, mit demselben Datum eintragen, dann ersetzt er die Schätzung.

*Auf den Stichtag umrechnen:* Liegt je ein Stand vor und nach dem Stichtag, wird linear auf den Stichtag
umgerechnet. Beispiel: 1000 kWh am 20.12., 1120 kWh am 09.01. ergibt für den 01.01. (12 von 20 Tagen)
1000 + 120 × 12 ÷ 20 = 1072 kWh.
Gibt es noch keinen Stand nach dem Stichtag, wartet die Abrechnung; fortgeschrieben wird nie. Umgerechnete Stände
sind in Abrechnung und PDF mit „(umgerechnet)“ gekennzeichnet.

**Warnungen:** Liegen die Ablesetage der Zähler mehr als 14 Tage auseinander, weist die Abrechnung darauf hin
(dann lohnt die Umrechnung). Die Verlustwarnung (Differenz Hauptzähler zu Summe der Garagenzähler) erscheint ab
der unter „Warnen ab Verlustanteil in %“ eingestellten Schwelle, Standard 5 %. Unter jedem Verbrauch steht der Vorjahreswert;
weicht er um mehr als die Hälfte (und mindestens 50 kWh) ab, ist er markiert.

**Zählerüberlauf:** Ist ein neu eingetragener Stand kleiner als der vorige, fragt die App, ob der Zähler
übergelaufen ist (z. B. von 99999 auf 00012). Mit „Ja“ wird der Verbrauch über den Überlauf gerechnet (bei 5
Stellen 100000 − 99999 + 12 = 13 kWh), mit „Tippfehler, korrigieren“ wird nichts gespeichert und die Eingabe steht zum Ändern bereit.

**Verbrauch bisher (Reiter „Abrechnung“):** Zwischenstand je Nutzer für den gewählten Zeitraum, vom Anfangsstand
bis zum Stand am Ende des Zeitraums oder, wenn es den noch nicht gibt, bis zum jüngsten eingetragenen Stand. Nur
Garagenzähler, ohne Hauptzähler, Verluste, Grundpreis und Pauschalen. Die Spalte „Hochrechnung Zeitraum“ zeigt:

- **„Zeitraum komplett“**, sobald der jüngste Stand höchstens 14 Tage vor dem Ende des Zeitraums liegt oder
  danach (bei einem Kalenderjahr also ab dem 17.12.). Dann wird nichts hochgerechnet.
- **„≈ … kWh“** (Hochrechnung), wenn der jüngste Stand älter ist: Verbrauch bisher ÷ Tage vom Anfangs- bis zum
  jüngsten Stand × Tage im Zeitraum. Beispiel: 300 kWh vom 05.01. bis 05.07. (181 Tage) ergeben
  300 ÷ 181 × 365 ≈ 605 kWh. Das ist nur ein grober Anhaltspunkt, im Winter wird oft mehr verbraucht.
- **„–“**, solange weniger als 14 Tage zwischen Anfangs- und jüngstem Stand liegen, ein Stand fehlt oder ein
  neuer Stand kleiner als der alte ist.

Wer das laufende Jahr sehen will, wählt oben das aktuelle Jahr als Abrechnungsjahr. Die Karte „Verbrauch bisher“
in der Übersicht zeigt immer das laufende Kalenderjahr, ohne Hochrechnung.

**Vergleich mit Stichtagsumrechnung (Reiter „Abrechnung“, ganz unten):** Versorger und Vermieter rechnen einen
Stand, der nicht genau am Stichtag abgelesen wurde, meist linear auf den Stichtag um. Diese Ansicht zeigt je
Abrechnung, was dabei herauskäme: Verbrauch und Betrag jetzt und mit Umrechnung, den Unterschied und die
„Wirkung über 2 Zeiträume“. Was dieses Jahr weniger berechnet wird, fällt nächstes Jahr zum dann gültigen Preis
an, übrig bleibt also etwa Unterschied in kWh × Preisunterschied. Liegt ein Stand vor und einer nach dem Stichtag,
wird dazwischen interpoliert; gibt es noch keinen danach, wird fortgeschrieben (dann nur eine Schätzung). Die
Abrechnung selbst ändert sich dadurch nicht.

## Zahlungen

In der Abrechnungsliste (Reiter „Abrechnung“) steht bei jeder Abrechnung die Spalte „Zahlungen“. Betrag und Datum
eintragen und auf „Zahlung“ tippen; leer gelassen gilt der offene Rest und das heutige Datum. Jede Zahlung steht
einzeln da und lässt sich mit × wieder löschen. Bei einer Teilzahlung steht darunter „noch offen …“; Erinnerung und
Mahnung nennen dann die bereits gezahlte Summe und nur den Rest, ebenso die Übersicht und die Summe „davon noch
offen“. Sobald alles bezahlt ist, springt der Status auf „bezahlt“ (Datum der letzten Zahlung). Wird mehr gezahlt,
zeigt die Liste die Überzahlung, die du erstatten oder mit der nächsten Abrechnung verrechnen kannst. Den Status
„bezahlt“ von Hand zu setzen geht weiterhin (dann mit einem Datum, ohne Beträge).

Unter der Abrechnungsliste steht die „Summe aller Abrechnungen“ mit dem gesamten Verbrauch, den Strom- und
Differenzkosten (wenn „Kosten einzeln anzeigen“ an ist) und dem Gesamtbetrag.

## Abgleich mit der Versorgerrechnung

Oben im Reiter „Abrechnung“ trägst du für den gewählten Zeitraum den Verbrauch und den Gesamtbetrag (brutto) aus
der Jahresrechnung des Versorgers ein. Die App stellt dem gegenüber, was die Abrechnungen umlegen: Arbeitspreis,
Grundpreis, Messstellenbetrieb und Verluste einschließlich MwSt, ohne deine eigenen Pauschalen. Ergebnis ist
„passt“ (unter 50 Cent), eine Überdeckung oder eine Unterdeckung. Daneben steht, ob der Hauptzähler dieselbe Menge
zeigt wie die Rechnung; ein Unterschied kommt meist von anderen Ablesetagen. Die Differenz wird nicht automatisch
umgelegt: Ob und wie du sie ausgleichst, entscheidest du selbst.

## Jahresabschluss

Im Reiter „Abrechnung“ neben der Überschrift „Abrechnungen“ erstellt **Jahresabschluss (PDF)** für den gewählten
Zeitraum eine Übersicht zum Aufbewahren: alle Abrechnungen mit Nummer, Betrag, gezahltem und offenem Betrag und
Status, alle Zahlungseingänge nach Datum (auch Zahlungen auf ersetzte Abrechnungen) und den Abgleich aus
Hauptzähler, Garagenzählern, Verlusten, Preisen und Versorgerrechnung. Das PDF wird heruntergeladen und unter
„Dokumente“ als „Sonstiges“ im Jahresordner abgelegt. Am besten erstellst du es, wenn alle Zahlungen eingegangen
sind; ein späterer Abschluss legt einfach eine neue Fassung daneben.

## Statistik

Der Reiter „Statistik“ vergleicht die Kalenderjahre. Oben stehen die Kennzahlen des letzten abgeschlossenen Jahres
(Verbrauch Hauptzähler, abgerechneter Betrag, Verluste) mit der Veränderung zum Vorjahr. Darunter je ein Bereich mit
Diagramm und Tabelle:
- Verbrauch: wahlweise Hauptzähler, Summe aller Garagen oder eine einzelne Garage. In der Tabelle ist rot markiert,
  wenn eine Garage um mehr als die Hälfte (mindestens 50 kWh) vom Vorjahr abweicht.
- Verluste: Hauptzähler minus Summe der Garagenzähler, in kWh und Prozent.
- Kosten: Summe der Abrechnungen (verschickte mit dem festgeschriebenen Betrag), Durchschnitt je kWh, Arbeits- und
  Grundpreis sowie Kosten je kWh pro Garage.
- Versorgerrechnung und Umlage: was umgelegt wurde gegen die eingetragene Versorgerrechnung.
- Zahlungen: verschickte und bezahlte Abrechnungen, durchschnittliche Tage vom Versand bis zur Zahlung,
  Erinnerungen, Mahnungen und offener Betrag.

Mit „Von Jahr“ und „Bis Jahr“ grenzt du die Jahre ein. Das laufende Jahr erscheint gestrichelt und mit „≈“ als
Hochrechnung: Tagesverbrauch vom Anfangsstand bis zum letzten Stand im Jahr, auf das ganze Jahr gerechnet. Es wird
erst gezeigt, wenn für den Hauptzähler mindestens 3 Monate Daten vorliegen. Weil meist nur einmal im Jahr abgelesen
wird und der Verbrauch übers Jahr schwankt, ist das nur ein grober Anhaltspunkt. Beträge gibt es für das laufende
Jahr erst nach der Abrechnung.

„Statistik (PDF)“ erstellt dieselben Inhalte als PDF, aber ohne Namen (nur Garagennummern), damit du es zeigen oder
weitergeben kannst. Es wird heruntergeladen und unter „Dokumente“ abgelegt.

## Festschreiben, Nummern und Korrekturen

Beim ersten Drucken, Ablegen oder Senden einer Abrechnung vergibt die App eine fortlaufende Nummer je Jahr (2026-001, 2026-002 …) und speichert die Abrechnung genau so, wie sie rausgeht. Jeder weitere Ausdruck, jede Erinnerung und Mahnung nutzt diese Fassung, auch wenn du später Stände oder Preise änderst. Weicht die aktuelle Berechnung davon ab, steht in der Abrechnungsliste der neue Betrag mit dem Knopf **Korrekturabrechnung**. Die Korrektur bekommt eine neue Nummer, nennt die ersetzte Nummer und rechnet eine schon bezahlte Summe an (bei Teilzahlungen genau das Gezahlte): Es bleibt die Nachzahlung oder eine Erstattung.

Fehlt der Stand des Hauptzählers, zeigt das Abrechnungsfenster einen Hinweis. Verschicken lässt sich die Abrechnung erst nach **Trotzdem ohne Verlustanteil abrechnen**; die Liste vermerkt das bei der Nummer.

Unter **Einstellungen → Zahlung & Mahnwesen** stehen der Verzugshinweis (erscheint in der Abrechnung) und der Datenschutzhinweis (klein gedruckt in der Abrechnung und im Ableseanschreiben). Leer lassen schaltet sie ab.

## Eichfrist der Zähler

Unter Stammdaten → Zähler gibt es die Spalte „Geeicht bis“ (Jahreszahl). Zähler, nach denen abgerechnet wird,
müssen geeicht sein; die Eichung gilt bis zum Ende des eingetragenen Jahres (elektronische Zähler meist 8 Jahre,
Drehscheibenzähler meist 16 Jahre nach der Eichung). Ist das Jahr eingetragen, erinnert die Übersicht unter
„Als Nächstes“ an Zähler, deren Frist abgelaufen ist oder dieses Jahr endet (ab Oktober auch an die im nächsten
Jahr endenden), und „Ablesung ankündigen“ zeigt die Zähler, die zum Ablesetermin getauscht werden sollten. Beim
Tausch Ausbau- und Einbaustand wie bei jedem Zählerwechsel eintragen. Leer lassen, wenn das Jahr unbekannt ist.

## Dokumentenablage

Jedes PDF, das du mit „PDF ablegen“ oder „Per E-Mail senden“ erzeugst, legt die App im
Freigabeordner `share` ab, standardmäßig unter `garagenstrom/Dokumente/<Jahr>/`.
Am Mac: Finder → ⌘K → `smb://homeassistant.local` → Freigabe `share`.
Am iPhone: Dateien-App → ⋯ → „Mit Server verbinden“ → `smb://homeassistant.local`.
Im Abrechnungsfenster siehst du außerdem alle Dokumente des Nutzers und kannst sie öffnen.

**Abgleich beim Start:** Bei jedem Start vergleicht die App die Dokumentenliste mit dem Ablageordner. Fehlt zu
einem Eintrag die PDF (z. B. von Hand gelöscht oder Backup ohne „Share“ zurückgespielt), liegt eine PDF ohne Eintrag
im Ordner (z. B. von Hand hineinkopiert) oder gehört ein Zählerstand-Beleg zu keinem Zählerstand mehr, steht das in
der Übersicht und oben im Reiter „Dokumente“. Dort lassen sich Einträge ohne Datei aus der Liste entfernen und
fremde PDFs als „Sonstiges“ aufnehmen; danach kannst du sie wie jedes Dokument einem Nutzer zuordnen.

## Briefe und Belege scannen

Unter **Dokumente → Dokument scannen oder hochladen** lassen sich Briefe, Rechnungen und andere Papiere digitalisieren. Am iPhone öffnet „Foto aufnehmen“ direkt die Kamera; jede Seite nacheinander aufnehmen, alle Seiten werden zu einem PDF. „Foto oder PDF wählen“ nimmt Bilder aus der Fotomediathek oder ein fertiges PDF aus der Dateien-App, etwa einen Scan aus „Dokumente scannen“ in der Notizen- oder Dateien-App. „Wie ein Scan aufbereiten“ macht das Foto schwarzweiß mit hellem Hintergrund. Dann Art, Nutzer (oder Gemeinschaft), Betreff und Datum angeben und **Ablegen**. Am Mac geht es auch ohne Umweg über das iPhone-Fotoalbum: in Safari ins Feld „hier rechts klicken“ klicken → **Vom iPhone importieren** → „Foto aufnehmen“ oder „Dokumente scannen“; das Bild erscheint direkt als Seite. In dieses Feld lassen sich außerdem Bilder und PDFs mit ⌘V einfügen oder hineinziehen. Das PDF liegt im Jahresordner der Dokumentenablage und erscheint beim Nutzer im Verlauf. Die Zuordnung zum Nutzer lässt sich in der Dokumentenliste später ändern.

Beim **Zählerstand erfassen** kann optional ein Foto vom Zähler oder Ablesezettel angehängt werden. Es wird beim Speichern als „Zählerstand-Beleg“ beim Nutzer der Garage abgelegt und unter „Erfasste Stände“ mit „📎 Beleg“ verlinkt.

## Mailversand mit iCloud Mail

1. Auf account.apple.com anmelden → „Anmelden und Sicherheit“ → „App-spezifische Passwörter“ →
   neues Passwort erzeugen, z. B. mit dem Namen „Garagenstrom“.
2. Hier unter „Konfiguration“ eintragen:
   - Postausgangsserver: `smtp.mail.me.com`, Port: `587`
   - Benutzername: deine iCloud-Adresse (z. B. `name@icloud.com`)
   - Passwort: das app-spezifische Passwort
   - Absendername: z. B. „Garagengemeinschaft Marienberg“
3. Speichern und die App neu starten.

Jede verschickte Mail wird mit Anhang in deinem Ordner „Gesendet“ abgelegt (bei iCloud „Gesendete Objekte“,
technisch „Sent Messages“), so wie beim Versand aus deinem Mailprogramm. Das läuft über den Posteingangsserver (IMAP)
mit denselben Zugangsdaten und ist abschaltbar mit „In „Gesendet“ ablegen“. Klappt das Ablegen nicht, wird die Mail
trotzdem verschickt und die App zeigt einen Hinweis.

Zusätzlich kann jede Mail als Blindkopie an dich gehen („Kopie an mich“). Wer die Mails schon in „Gesendet“ hat,
kann das ausschalten, sonst liegt jede Mail doppelt im Postfach.

## Briefe und Ablesung

Unter „Einstellungen → Briefe“ trägst du Absender, Grußformel und die Briefform nach DIN 5008 ein (Form B mit 45 mm Briefkopf ist üblich) und änderst die Texte der vier Briefe. Das Ableseanschreiben erstellst du im Reiter „Zählerstände“ unter „Ablesung ankündigen“: Termin, Uhrzeit, Ort und Rückmeldefrist eintragen, dann einzeln, alle zusammen drucken („Alle drucken“), als Sammel-PDF oder per E-Mail an alle. Jedes einzelne Anschreiben und jede Abrechnung lässt sich im zugehörigen Fenster mit „Drucken“ direkt ausdrucken. Der Brief passt auf eine Seite, der Rückmeldeabschnitt mit den QR-Codes steht unten. Fehlt bei einer Garage noch die Zählernummer, fragt der Brief danach, und für einen Zählerwechsel gibt es im Abschnitt eine eigene Zeile. Ist unter Einstellungen eine Adresse für Zählerstände eingerichtet, sagt der Brief ausdrücklich, dass Zählerstände per E-Mail nur an diese Adresse gehen sollen und nicht an die allgemeine Absender-Adresse, denn nur dort werden sie automatisch erfasst (Platzhalter {Rückmeldewege}).

**Ablesetag des Versorgers:** Ebenfalls unter „Ablesung ankündigen“ trägst du den Tag ein, den Versorger oder
Netzbetreiber in ihrer Ablese-Erinnerung nennen. Eine Woche vorher und am Tag selbst steht dann in der Übersicht
unter „Als Nächstes“ (und kommt per Push, falls eingerichtet) die Erinnerung, den Hauptzähler abzulesen, beim
Versorger zu melden und in der App einzutragen. Ist bis zu 14 Tage danach noch kein Hauptzählerstand eingetragen
(höchstens 3 Tage neben dem Ablesetag), kommt eine weitere Erinnerung. Weicht der Tag vom Termin der
Garagen-Ablesung ab, weist die App darauf hin: Am selben Tag abgelesen passen Hauptzähler und Garagenzähler genau
zusammen.

## Bezahlwege

Unter „Einstellungen → Absender & Konto“ Kontoinhaber, IBAN und Bank eintragen. Dann erscheint auf Abrechnung, Zahlungserinnerung und Mahnung ein GiroCode, den jede gängige Banking-App scannen kann. PayPal.me-Name und Wero sind freiwillig.

## Erfasste Zählerstände filtern

Unter „Zählerstände → Erfasste Stände“ lässt sich die Liste nach Garage, Nutzer und Zeitraum eingrenzen. Beim
Zeitraum stehen alle Jahre mit Zählerständen zur Wahl, oder „Eigener Bereich“ mit Von- und Bis-Datum (eines
davon darf leer bleiben).

## Zählerstände per E-Mail

Unter „Konfiguration“ die Adresse für Zählerstände eintragen (z. B. ein iCloud-Alias wie zaehlerstand.mab@icloud.com). Die App
- druckt dafür einen QR-Code ins Ableseanschreiben,
- setzt sie als Antwortadresse der Ablese-Mail,
- holt Mails an diese Adresse alle „abruf_minuten“ aus dem Postfach (Anmeldung wie beim Versand) und zeigt sie im Reiter „Zählerstände“ zum Übernehmen an.
Erledigte Mails werden im Postfach in den Ordner „Garagenstrom-Zaehlerstaende“ verschoben.

Hängt an der Mail ein Foto, wird es beim „Übernehmen“ als PDF-Beleg an jeden übernommenen Zählerstand gehängt
(unter „Erfasste Stände“ als „📎 Beleg“, in den Dokumenten als Zählerstand-Beleg beim Nutzer). Fotos im
HEIC-Format kann nicht jeder Browser lesen; dann bleibt das Foto nur im Ordner „Zaehlerstand-Fotos“ und die App
sagt es beim Übernehmen.

## Stammdaten

Nutzer, Garagen und Zähler pflegst du im Reiter „Stammdaten“, jeweils auf einer eigenen Unterseite. Einen Zählerwechsel trägst du unter „Stammdaten → Zähler“ ein: beim alten Zähler Ausbaudatum und Endstand, beim neuen Zähler Einbaudatum und Anfangsstand. Jeder Zähler hat eine feste ID (Z001 …) und eine Art (digital, analog oder unbekannt). Beim Erfassen stehen nur eingebaute Zähler zur Auswahl; ausgebaute lassen sich per Häkchen zur Korrektur anzeigen. Unter „Erfasste Stände“ kannst du einen Stand einem anderen Zähler der Garage zuordnen, falls er beim falschen gelandet ist.

**Zählerstand korrigieren:** Unter „Zählerstände → Erfasste Stände“ bei der Zeile auf „Bearbeiten“ tippen, Stand
und/oder Datum ändern, optional einen Grund angeben und „Änderung speichern“. Nicht löschen und neu anlegen: so bleiben
Belegfoto und Ein-/Ausbaubezug erhalten. Der alte Wert bleibt als „korrigiert am …, vorher …“ sichtbar (Maus über den
Hinweis zeigt alle Änderungen mit Grund). Ist der neue Stand kleiner als der vorherige oder größer als der nächste,
fragt die App nach. Gehört der Stand zu einer schon verschickten Abrechnung, bleibt diese gültig; die Abrechnung
zeigt danach die Abweichung und bietet eine Korrekturabrechnung an. Das Datum von Ein- und Ausbauständen änderst du
unter „Stammdaten → Zähler“.

**Nutzer und Zähler finden:** Beide Listen zeigen zuerst nur die wichtigsten Angaben. Zum Ändern tippst du in der
Zeile auf „Bearbeiten“, dann erscheinen alle Felder; „Schließen“ klappt sie wieder ein. Ausgeschiedene Nutzer und
ausgebaute Zähler sind ausgeblendet, über „Ausgeschieden“/„Ausgebaut“ oder „Alle“ siehst du sie wieder. Das Suchfeld
findet Nutzer nach Name, ID, Garage, E-Mail oder Telefon und Zähler nach Zählernummer, ID, Garage oder Nutzername
(z. B. „G002“ oder „Eva“). Mehrere Wörter grenzen weiter ein.

**Nutzerwechsel:** Wählst du unter „Stammdaten → Garagen“ für eine Garage einen anderen Nutzer, fragt die App
zuerst nach. Grund: Noch nicht verschickte Abrechnungen rechnet sie immer dem aktuell zugeordneten Nutzer zu, auch
für zurückliegende Zeiträume. Erstelle deshalb vorher die Zwischenabrechnung für den bisherigen Nutzer bis zum
Wechseltag (Abrechnung → Zeitraum „frei wählen“) und notiere den Zählerstand am Wechseltag. Dann „Wechsel
übernehmen“. Verschickte Abrechnungen sind festgeschrieben und ändern sich nicht.

**Ausgeschiedene Nutzer und Löschen:** Hat ein Nutzer nach einem Wechsel (oder dem Löschen einer Garage) keine
Garage mehr, merkt sich die App das Datum und zeigt es unter „Stammdaten → Nutzer“ als „ausgeschieden“. Seine
Daten werden noch für mögliche Rückfragen und Forderungen gebraucht, bis die Verjährung sicher abgelaufen ist: bis
zum Ende des dritten vollen Kalenderjahres nach dem Ausscheiden. Danach, und wenn nichts mehr offen ist, erinnert
die Übersicht daran, den Nutzer zu löschen, ebenso seine E-Mails im Zählerstand-Postfach, Fotos und Dokumente.
Gelöscht wird nie automatisch. Für Nutzer, die schon vor Version 1.17.0 ohne Garage waren, gibt es kein Datum und
damit keine Erinnerung.

## Version und Neuerungen

Die installierte Version steht oben neben dem Titel und unter „Einstellungen → Über die App“, dort auch alle Versionshinweise. Nach einem Update zeigt die App einmal ein Fenster „Was ist neu“.

## Dokumente löschen

Im Reiter „Dokumente“ lässt sich jedes Dokument mit „Löschen“ entfernen, mehrere über die Kästchen links und „Ausgewählte löschen“. Die Datei verschwindet aus der Ablage, und Verlauf, Mahnstufe und Versanddaten des Nutzers werden aus den verbliebenen Dokumenten neu bestimmt. Eine bereits verschickte E-Mail holt das Löschen natürlich nicht zurück.

## Übersicht

Die App startet mit der „Übersicht“: oben offene und überfällige Beträge, der Ablesefortschritt und neue Mails, darunter „Als Nächstes“ mit allem, was gerade zu tun ist. Jeder Eintrag hat einen Knopf, der direkt an die passende Stelle springt, zum Beispiel zur Mahnung oder zum Posteingang.

**Verjährung:** Forderungen aus einer Abrechnung verjähren nach drei Jahren, gerechnet ab dem Ende des Jahres, in
dem sie fällig wurden (§§ 195, 199 BGB). Eine Abrechnung mit Fälligkeit im Februar 2024 verjährt also am 31.12.2027.
Ab Oktober des letzten Jahres zeigt „Als Nächstes“ jeden noch offenen Betrag mit dem Verjährungstag. Erinnerungen
und Mahnungen halten die Verjährung nicht auf; das geht nur rechtzeitig mit einem gerichtlichen Mahnbescheid, einer
Klage oder einem schriftlichen Anerkenntnis des Nutzers (z. B. Ratenvereinbarung). Ist ein Betrag schon verjährt,
darf der Nutzer die Zahlung verweigern; zahlt er trotzdem, darfst du das Geld behalten.

## Push-Mitteilungen

Die App kann über die Home-Assistant-App auf dem Handy Bescheid geben, wenn Zahlungen überfällig sind, offene Beträge bald verjähren (ab Oktober) oder schon verjährt sind, nach der Ablesefrist noch Stände fehlen oder der Postfach-Abruf seit über einem Tag nicht klappt. So richtest du es ein:

1. Home-Assistant-App auf dem Handy installieren, anmelden und Mitteilungen erlauben.
2. In Home Assistant unter Entwicklerwerkzeuge → Aktionen nach „notify.mobile_app“ suchen. Dort steht dein Gerät, zum Beispiel notify.mobile_app_ronnys_iphone.
3. Unter Einstellungen → Apps → Garagenstrom → Konfiguration bei „Push-Dienst“ den Teil nach „notify.“ eintragen (mobile_app_ronnys_iphone), bei Bedarf die Uhrzeit ändern, speichern.
4. In der App unter Einstellungen → Benachrichtigungen „Test-Mitteilung senden“.

Die App prüft einmal am Tag ab der eingestellten Uhrzeit und meldet sich nur, wenn etwas anliegt. Dieselbe Meldung kommt höchstens einmal pro Woche wieder. Feld leer lassen schaltet die Mitteilungen ab.
