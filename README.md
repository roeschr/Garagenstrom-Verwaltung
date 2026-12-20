# ⚡ Garagenstrom

![Version](https://img.shields.io/badge/Version-1.26.0-f0b400) ![Home Assistant](https://img.shields.io/badge/Home%20Assistant-App-18bcf2)

Home-Assistant-App für die Stromabrechnung einer Garagengemeinschaft: Nutzer, Garagen und Zähler verwalten, Zählerstände erfassen (auch per Mail und QR-Code), Abrechnungen nach DIN 5008 als PDF erstellen, per Mail verschicken, Zahlungen verfolgen und mahnen.

**Aktuelle Version: 1.26.0**

## Neu in Version 1.26.0

- Mails, die die App verschickt, liegen jetzt mit Anhang im Ordner „Gesendet“ deines Postfachs (bei iCloud „Gesendete Objekte“), wie beim Versand aus dem Mailprogramm. Die App legt sie über den Posteingangsserver (IMAP) mit denselben Zugangsdaten ab
- Klappt das Ablegen nicht, wird die Mail trotzdem verschickt und die App zeigt einen Hinweis mit dem Grund
- Neue Einstellung „In „Gesendet“ ablegen“ (an). Die Blindkopie an dich („Kopie an mich“) kannst du jetzt ausschalten, sonst liegt jede Mail doppelt im Postfach

## Neu in Version 1.25.0

- Erfasste Zählerstände lassen sich jetzt bearbeiten (Stand, Datum, optional Grund) statt löschen und neu anlegen. Vor dem Speichern steht eine deutliche Warnung; gehört der Stand zu einer bereits verschickten Abrechnung, wird sie genannt (sie bleibt gültig, danach wird eine Korrekturabrechnung angeboten)
- Unplausible Änderungen (kleiner als der vorherige oder größer als der nächste Stand) müssen ausdrücklich bestätigt werden
- Verlauf: Der alte Wert bleibt beim Stand sichtbar („korrigiert am …, vorher …“), auch wenn ein Stand über „Erfassen“ oder bei Ein-/Ausbau überschrieben wird
- Das Belegfoto wandert mit, wenn Datum oder Zähler eines Stands geändert werden

## Neu in Version 1.24.1

- Fehlender Ein- oder Ausbaustand: Die Abrechnung nennt jetzt Zähler-ID, Datum und Stände derselben Garage in der Nähe (z. B. wenn der Stand beim neuen Zähler oder einen Tag daneben gelandet ist) und bietet „Jetzt eintragen“, das direkt das Feld beim richtigen Zähler öffnet
- Stammdaten → Zähler: Ist ein Ein- oder Ausbaudatum eingetragen, aber kein Stand dazu, steht „Stand fehlt“ direkt in der Liste; solche ausgebauten Zähler bleiben auch in der Ansicht „Eingebaut“ sichtbar, bis der Stand nachgetragen ist
- Erfasste Stände: Ein- und Ausbaustände sind als solche gekennzeichnet, damit beim Korrigieren nicht der falsche gelöscht wird
- Abstand zwischen Tabellen und Knöpfen wie „Zähler hinzufügen“ auf allen Seiten; Felder beim Bearbeiten eines Zählers sauber ausgerichtet

## Neu in Version 1.24.0

- Stammdaten → Nutzer und Zähler: übersichtliche Liste zum Lesen, Eingabefelder erst nach „Bearbeiten“ in der jeweiligen Zeile
- Ausgeschiedene Nutzer und ausgebaute Zähler sind standardmäßig ausgeblendet; oben umschaltbar (Aktiv/Ausgeschieden/Alle bzw. Eingebaut/Ausgebaut/Alle)
- Suchfeld: Nutzer nach Name, ID, Garage, E-Mail oder Telefon; Zähler nach Zählernummer, ID, Garage oder Nutzername, dazu Filter nach Art
- Zähler sind nach Garage sortiert (Hauptzähler zuerst, ausgebaute Zähler unter dem aktuellen)

## Neu in Version 1.23.0

- Neuer Reiter „Statistik“: Verbrauch je Garage und Hauptzähler über die Jahre, Verluste in kWh und Prozent, Kosten (abgerechnet, Durchschnitt je kWh, Preise, Kosten je kWh pro Garage), Umlage gegen Versorgerrechnung und Zahlungen (Tage bis zur Zahlung, Erinnerungen, Mahnungen, offen). Oben Kennzahlen des letzten abgeschlossenen Jahres im Vergleich zum Vorjahr
- Jeder Bereich mit Diagramm und Tabelle, Jahre über „Von Jahr“ und „Bis Jahr“ wählbar
- Das laufende Jahr wird gestrichelt als Hochrechnung gezeigt, sobald für den Hauptzähler mindestens 3 Monate Daten vorliegen
- „Statistik (PDF)“ erstellt die Statistik als PDF ohne Namen (nur Garagennummern) und legt sie unter „Dokumente“ ab

## Neu in Version 1.22.0

- Zählerstände: Die Liste „Erfasste Stände“ lässt sich jetzt auch nach Zeitraum filtern, wahlweise nach Jahr oder mit einem eigenen Bereich (Von/Bis)
- Abrechnung: Die Zeile „Summe aller Abrechnungen“ zeigt jetzt auch die Summen für Verbrauch, Strom und Differenz (Strom und Differenz bei eingeschaltetem „Kosten einzeln anzeigen“)

## Neu in Version 1.21.1

- Push-Mitteilungen: Die App findet den Zugang zu Home Assistant jetzt zuverlässig. Vorher konnte unter Einstellungen → Benachrichtigungen „Kein Zugang zu Home Assistant (SUPERVISOR_TOKEN fehlt)“ stehen, obwohl die App in Home Assistant läuft
- „Endstand schätzen“ erscheint nur noch, wenn der Zeitraum vorbei ist, die Abrechnung noch nicht verschickt wurde und eine Schätzung überhaupt möglich ist. Für das laufende Jahr steht statt der Warnung über fehlende Stände ein Hinweis, dass die Endstände mit der Ablesung kommen

## Neu in Version 1.21.0

- Jahresabschluss als PDF: Im Reiter „Abrechnung“ erstellt der Knopf „Jahresabschluss (PDF)“ für den gewählten Zeitraum eine Übersicht mit allen Abrechnungen (Nummer, Betrag, gezahlt, offen, Status), allen Zahlungseingängen und dem Abgleich von Verbrauch und Versorgerrechnung. Das PDF wird heruntergeladen und unter „Dokumente“ abgelegt

## Neu in Version 1.20.0

- Zahlungen mit Betrag und Datum: In der Abrechnungsliste trägst du jede Zahlung einzeln ein (Betrag vorbelegt mit dem offenen Rest). Bei einer Teilzahlung zeigt die Liste den Rest; Erinnerung, Mahnung, „Offene Beträge“ und die Übersicht nennen nur noch diesen. Ist alles bezahlt, springt der Status auf „bezahlt“; eine Überzahlung wird angezeigt. Eine Korrekturabrechnung rechnet genau das Gezahlte an. Bisher nur als „bezahlt“ markierte Abrechnungen bleiben wie sie sind
- Abgleich mit der Versorgerrechnung: Im Reiter „Abrechnung“ Verbrauch und Betrag aus der Jahresrechnung des Versorgers eintragen. Die App zeigt, ob die Abrechnungen sie decken (Über- oder Unterdeckung, ohne eigene Pauschalen) und ob der Hauptzähler zur Rechnung passt. Umgelegt wird eine Differenz nicht

## Neu in Version 1.19.0

- Abgleich der Ablage beim Start: Die App prüft, ob jede PDF der Dokumentenliste noch im Ablageordner liegt, ob dort PDFs ohne Eintrag liegen und ob ein Zählerstand-Beleg zu einem gelöschten Stand gehört. Unterschiede stehen in der Übersicht und oben im Reiter „Dokumente“, mit Knöpfen zum Bereinigen (Einträge ohne Datei entfernen, fremde PDFs als „Sonstiges“ aufnehmen)
- Speicherkonflikt zwischen zwei Geräten: Wurde auf einem anderen Gerät gespeichert, geht die eigene letzte Änderung nicht mehr einfach verloren. Oben erscheint „Meine Änderung erneut anwenden“; die App führt dann beide Stände zusammen (z. B. ein neuer Zählerstand hier und eine Zahlung dort)

## Neu in Version 1.18.0

- Ablesetag des Versorgers: Unter „Zählerstände → Ablesung ankündigen“ lässt sich der Tag aus der Ablese-Erinnerung von Versorger oder Netzbetreiber eintragen. Eine Woche vorher und am Tag selbst erinnern die Übersicht und eine Push-Mitteilung daran, den Hauptzähler abzulesen, zu melden und einzutragen. Fehlt der Stand danach noch, kommt eine weitere Erinnerung. Weicht der Tag vom Garagen-Ablesetermin ab, gibt es einen Hinweis
- Fotos aus Zählerstand-Mails werden beim „Übernehmen“ jetzt automatisch als PDF-Beleg an den Zählerstand gehängt, genau wie beim Erfassen mit Foto

## Neu in Version 1.17.0

- Verjährung: Offene Forderungen verjähren 3 Jahre nach Ende des Jahres, in dem sie fällig wurden. Ab Oktober des letzten Jahres warnt die Übersicht unter „Als Nächstes“ und schickt eine Push-Mitteilung, ebenso bei schon verjährten offenen Beträgen
- Nutzerwechsel: Ordnest du eine Garage einem anderen Nutzer zu, fragt die App erst nach, ob die Zwischenabrechnung für den bisherigen Nutzer erstellt ist. Erst mit „Wechsel übernehmen“ wird umgehängt
- Löscherinnerung: Wer keine Garage mehr hat, gilt ab dem Wechsel als ausgeschieden (sichtbar unter Stammdaten → Nutzer). Ist das dritte volle Jahr danach vorbei und nichts mehr offen, erinnert die Übersicht daran, Stammdaten, E-Mails, Fotos und Dokumente dieser Person zu löschen
- Hinweis in der Dokumentation: Für vollständige Backups muss in Home Assistant auch der Ordner „Share“ mitgesichert werden, dort liegen die PDFs

## Neu in Version 1.16.0

- Fehlt bei einer Garage ein Zählerstand, kann die Abrechnung ihn jetzt auf Knopfdruck schätzen („Garage …: Endstand schätzen“). Grundlage ist der Durchschnittsverbrauch der letzten Ablesungen; vor dem Speichern zeigt die App Wert und Rechenweg. Der Stand ist in Abrechnung und PDF als „geschätzt“ gekennzeichnet, und die Abweichung gleicht sich mit der nächsten echten Ablesung in der folgenden Abrechnung aus. Ohne Knopfdruck wird nie geschätzt
- Neues Feld „Geeicht bis“ je Zähler (Stammdaten → Zähler). Läuft eine Eichfrist ab, erinnert die Übersicht unter „Als Nächstes“ (ab Oktober schon für das Folgejahr) und die Seite „Ablesung ankündigen“ daran, den Zähler beim Ablesetermin zu tauschen
- Versionsschild und „Aktuelle Version“ in der Beschreibung zeigen wieder die richtige Version

## Neu in Version 1.15.0

- Preisänderung im Jahr: Gilt ab einem Tag mitten im Abrechnungszeitraum ein neuer Tarif, werden Arbeitspreis, Grundpreis und Messstellenbetrieb nach Tagen aufgeteilt (z. B. 181 Tage alter und 184 Tage neuer Preis). Die Abrechnung nennt beide Zeiträume
- Neue Wahl „Zählerstände zum Stichtag“ im Reiter „Abrechnung“: wie bisher „nächstgelegener Stand“ oder „auf den Stichtag umrechnen“. Bei der Umrechnung wird zwischen einem Stand vor und einem nach dem Stichtag linear umgerechnet, nie geschätzt; umgerechnete Stände sind in der Abrechnung gekennzeichnet
- Warnung, wenn die Ablesetage der Zähler mehr als 14 Tage auseinanderliegen
- Verlustwarnung mit einstellbarer Schwelle (Standard 5 %) und Vorjahresvergleich je Garage: Weicht der Verbrauch stark vom Vorjahr ab, wird er markiert
- Zählerüberlauf: Ist ein neuer Stand kleiner als der vorige, fragt die App nach, ob der Zähler übergelaufen ist (z. B. von 99999 auf 00012). Bestätigt, wird der Verbrauch richtig über den Überlauf gerechnet

## Neu in Version 1.14.0

- Abrechnungen werden festgeschrieben: Beim ersten Drucken, Ablegen oder Senden bekommt jede Abrechnung eine fortlaufende Nummer (z. B. 2026-001) und bleibt danach genau so, wie sie verschickt wurde. Erinnerung, Mahnung und „Offene Beträge“ nennen immer diesen Betrag
- Ändern sich danach Zählerstände oder Preise, zeigt die Abrechnungsliste den neuen Betrag und bietet eine Korrekturabrechnung an. Sie bekommt eine neue Nummer, ersetzt die alte ausdrücklich und rechnet eine schon bezahlte Summe an (Nachzahlung oder Erstattung)
- Fehlt der Stand des Hauptzählers, lässt sich eine Abrechnung erst nach ausdrücklicher Bestätigung verschicken; vermerkt wird, dass sie ohne Verlustanteil erstellt wurde
- Neuer Verzugshinweis in der Abrechnung (30 Tage nach Zugang, § 286 Abs. 3 BGB) und ein kurzer Datenschutzhinweis in Abrechnung und Ableseanschreiben, beide unter Einstellungen → Zahlung & Mahnwesen änderbar oder abschaltbar; neue Platzhalter {Rechnungsnummer} und {Datenschutz}
- Vor diesem Update verschickte Abrechnungen bleiben wie bisher (ohne Nummer, Betrag wird neu berechnet)

## Neu in Version 1.13.5

- Intern: Die Rechenlogik der Abrechnung liegt jetzt in einer eigenen Datei und wird bei jeder Änderung automatisch mit 17 Beispielfällen geprüft (Jahres- und Zwischenabrechnung, Zählerwechsel, Verluste und Gutschrift, fehlende Stände, MwSt, Pauschalen, Tarifwahl, Stichtagsvergleich). An den Beträgen ändert sich nichts

## Neu in Version 1.13.4

- Sicherheit: Die App nimmt Änderungen nur noch von ihrer eigenen Seite an. Eine fremde Webseite im selben Netz kann so keine Mails auslösen, Dokumente löschen oder Daten überschreiben (wichtig, falls der Direktzugang über Port 8099 eingeschaltet ist)
- PDF-Erzeugung, Tarif-Einlesen und Excel-Import nutzen aktuelle Versionen von jsPDF, pdf.js und SheetJS mit geschlossenen Sicherheitslücken. Die Bibliotheken sind jetzt in der App enthalten, PDFs entstehen also auch ohne Internet, und es wird nichts mehr von fremden Servern geladen
- Neue Installationen rechnen die MwSt standardmäßig „in den Preisen enthalten“ ab. Bestehende Einstellungen bleiben unverändert

## Neu in Version 1.13.3

- Bezeichnungen wie vor 1.13.1 („ID“ = feste ID der App, „Nr.“/„Zählernummer“ = Nummer auf dem Zähler). Wo bisher „Nr. fehlt“ bzw. „ohne Nr.“ stand, weil keine Zählernummer hinterlegt ist, steht jetzt die ID des Zählers, z. B. „Endstand … von Zähler Z007 fehlt“. Die Zählerauswahl zeigt dann nur „Z016 · Garage G005 …“ ohne „Nr. fehlt“

## Neu in Version 1.13.2

- Zählerauswahl (Erfassen, Eingang, Erfasste Stände): Statt „Nr. …“ steht jetzt „Zähler-ID …“ bzw. „Zähler-ID fehlt“

## Neu in Version 1.13.1

- Stammdaten → Zähler und Eingang: Die Nummer vom Zähler heißt in der App jetzt „Zähler-ID“, die laufende Nummer der App (Z001 …) steht in der Spalte „Nr.“. Im Ableseanschreiben, in der Mail und im Rückmeldeabschnitt bleibt alles wie bisher („Zählernummer“, „Zähler-Nr.“)

## Neu in Version 1.13.0

- Briefe und Belege scannen: Unter Dokumente → „Dokument scannen oder hochladen“ einen Brief mit dem iPhone abfotografieren (mehrere Seiten werden ein PDF) oder ein Foto bzw. PDF hochladen, Art, Nutzer, Betreff und Datum angeben und ablegen
- „Wie ein Scan aufbereiten“ macht aus dem Foto ein kontrastreiches Schwarzweiß-Bild, Seiten lassen sich drehen und entfernen
- Zählerstand erfassen: Optional ein Foto vom Zähler oder Ablesezettel anhängen, es wird beim Speichern als Beleg beim Nutzer abgelegt und unter „Erfasste Stände“ mit „📎 Beleg“ verlinkt
- Am Mac „Vom iPhone importieren“: Ins neue Einfügefeld rechts klicken → „Vom iPhone importieren“ → „Foto aufnehmen“ oder „Dokumente scannen“, das Bild landet direkt als Seite bzw. Beleg (in Safari); Bilder und PDFs lassen sich dort auch mit ⌘V einfügen oder hineinziehen
- Dokumente-Liste: Eingescannte Dokumente lassen sich nachträglich einem anderen Nutzer oder der Gemeinschaft zuordnen, Filter „Eingescannt / hochgeladen“

## Neu in Version 1.12.1

- Ableseanschreiben: Der Brief sagt jetzt ausdrücklich, dass Zählerstände per E-Mail nur an die Zählerstands-Adresse geschickt werden sollen und nicht an die allgemeine Absender-Adresse, damit sie automatisch im Eingang landen

## Neu in Version 1.12.0

- Neu unter Abrechnung: „Vergleich: Stände auf den Stichtag umgerechnet“ zeigt je Abrechnung, was herauskäme, wenn Zählerstände wie bei Versorgern linear auf den 01.01. umgerechnet würden, in kWh und Euro, mit Wirkung über zwei Zeiträume bei unterschiedlichen Preisen. Nur zum Vergleich, die Abrechnung selbst bleibt unverändert

## Funktionen

- **Übersicht** als Startseite: offene und überfällige Beträge, Ablesefortschritt und eine Liste „Als Nächstes“
- **Abrechnung** pro Garage oder pro Nutzer, mit Hauptzähler und Umlage der Verluste, Zwischenabrechnungen, Tarife mit MwSt, Zwischenstand „Verbrauch bisher“
- **Briefe nach DIN 5008**: Abrechnung, Zahlungserinnerung, Mahnung und Ableseanschreiben mit Rückmeldeabschnitt, alle Texte mit Platzhaltern anpassbar
- **Bezahlen per GiroCode**, optional PayPal und Wero
- **Zählerstände per QR-Code**: Nutzer scannen, schreiben die Zahl dazu und schicken sie per Mail oder WhatsApp; die App liest Mails aus dem Postfach und schlägt Zähler und Stand vor
- **Versand per E-Mail** (z. B. iCloud Mail) mit PDF im Anhang, **Drucken** einzeln oder gesammelt
- **Dokumentenablage** im Home-Assistant-Ordner „share“, mit Verlauf je Nutzer
- **Push-Mitteilungen** über die Home-Assistant-App bei überfälligen Zahlungen oder fehlenden Ständen
- Daten liegen auf deinem Home-Assistant-Server und sind in den Home-Assistant-Backups enthalten

## Installation

1. In Home Assistant: Einstellungen → Apps → App-Store → ⋮ (oben rechts) → Repositorys.
2. Die Adresse dieses GitHub-Repositorys eintragen und hinzufügen.
3. „Garagenstrom“ im App-Store auswählen, installieren, starten, „In Seitenleiste anzeigen“ einschalten.
4. Unter „Konfiguration“ Mailversand, Zählerstand-Postfach und Push-Dienst eintragen (alles optional). Die Anleitung dazu steht im Reiter „Dokumentation“ der App.

## Update

Neue Versionen erscheinen in Home Assistant unter Einstellungen → Apps → Garagenstrom als Update. Deine Daten bleiben dabei erhalten. Nach dem Update zeigt die App einmal, was neu ist.

## Versionsverlauf

### Version 1.11.0

- Zähler-IDs: Jeder Zähler hat eine feste ID (Z001 …), alter und neuer Zähler einer Garage sind so auch ohne Zählernummer eindeutig; die IDs werden beim Update automatisch vergeben
- Zählerart digital, analog oder unbekannt unter Stammdaten → Zähler, mit Zusammenfassung und Karte „Umstellung auf digital“ in der Übersicht
- Zählerstand erfassen: nur eingebaute Zähler zur Auswahl, ausgebaute per Häkchen zur Korrektur; ein Stand außerhalb der Einbauzeit wird abgelehnt und der passende Zähler vorgeschlagen
- Erfasste Stände: bei Garagen mit mehreren Zählern lässt sich jeder Stand per Auswahl dem richtigen Zähler zuordnen, falsch zugeordnete Stände sind markiert
- Eingang: Karten neu angeordnet und auf dem iPhone gut bedienbar, Übernehmen und Verwerfen unten, „Ganze Mail anzeigen“ mit zitiertem Text
- Eingang: Antworten ohne Zahl und ohne Foto (z. B. nur ein Gruß) landen in „Antworten ohne Zählerstand“ und zählen nicht als neue Mail
- Ablesung ankündigen: kürzere, gleich große Knöpfe, auf dem iPhone untereinander

### Version 1.10.1

- Behoben: Der Reiter „Abrechnung“ ging nicht mehr auf, wenn eine Garage nach einem Zählerwechsel mehrere Zähler hat
- Tritt beim Anzeigen einer Seite ein Fehler auf, erscheint jetzt eine Meldung statt einer leeren Seite

### Version 1.10.0

- Neue Startseite „Übersicht“: offene und überfällige Beträge, Ablesefortschritt, neue Mails, eine Liste „Als Nächstes“ mit Knöpfen direkt zur richtigen Stelle, Ablesestand und Verbrauch bisher im laufenden Jahr
- Push-Mitteilungen über die Home-Assistant-App (abschaltbar): einmal am Tag ab einer einstellbaren Uhrzeit, nur bei überfälligen Zahlungen, fehlenden Zählerständen nach der Ablesefrist oder anhaltenden Postfach-Problemen; dieselbe Meldung höchstens einmal pro Woche
- Neue Einstellungsseite „Benachrichtigungen“ mit Status, aktuellen Meldungen und Test-Mitteilung

<details>
<summary>Ältere Versionen</summary>

#### Version 1.9.0

- Reiter „Zählerstände“ mit Unterseiten: Eingang, Erfassen, Erfasste Stände und Ablesung ankündigen; bei neuen Mails öffnet sich der Eingang
- Eingegangene Zählerstände: Steht in der Mail eine Zählernummer und ist beim Zähler noch keine hinterlegt, wird sie beim Übernehmen mit eingetragen (abwählbar)
- Hat eine Garage noch gar keinen Zähler, legt „Übernehmen“ ihn mit Nummer und Stand an
- Nennt die Mail eine andere Zählernummer als hinterlegt, weist die App auf einen möglichen Zählerwechsel hin
- Erkennung mehrerer Garagen in einer Mail verbessert, Garagennummern werden nicht mehr als Stand gelesen

#### Version 1.8.6

- Neuer Abschnitt „Verbrauch bisher“ im Reiter Abrechnung: Zwischenstand je Nutzer im gewählten Zeitraum, nur aus den Garagenzählern (ohne Hauptzähler, Differenz, Grundpreis und Pauschalen), mit Stromkosten bisher und grober Hochrechnung auf den Zeitraum

#### Version 1.8.5

- {Zählerliste} untereinander: je Zähler „Garage“, „Zähler-Nr.“ und „Stand:“ in eigenen Zeilen, Leerzeile zwischen mehreren Zählern; in E-Mails mit Zeilenumbrüchen, die alle Mail-Apps verstehen
- Einstellungen → Briefe: Platzhalter zum Anklicken auch für die QR-Code-Texte, Vorschau von E-Mail und WhatsApp für einen wählbaren Nutzer und eine Übersicht, was in jedem Platzhalter steht
- Eingegangene Zählerstände: eine selbst eingetragene Zählernummer wird nicht mehr für den Stand gehalten

#### Version 1.8.4

- Dokumente löschen: im Reiter „Dokumente“ einzeln („Löschen“) oder mehrere auf einmal (ankreuzen, „Ausgewählte löschen“), jeweils mit Bestätigung; die PDF-Datei wird aus der Ablage entfernt
- Nach dem Löschen passt die App den Stand an: „Zuletzt erstellt“, Rechnungs- und Fälligkeitsdatum, Mahnstufe und „Angeschrieben“ richten sich nach den verbliebenen Dokumenten

#### Version 1.8.3

- Drucken: Knopf „Drucken“ im Fenster jeder Abrechnung, Zahlungserinnerung, Mahnung und jedes Ableseanschreibens; das Dokument wird dabei auch abgelegt
- Ableseanschreiben: „Alle drucken“ öffnet alle Anschreiben zusammen im Druckdialog, „Alle als ein PDF herunterladen“ bleibt
- In Safari und auf dem iPhone öffnet sich das PDF in einem neuen Fenster, gedruckt wird dort über Teilen bzw. Ablage → Drucken

#### Version 1.8.2

- Ableseanschreiben: Ist beim Nutzer keine E-Mail-Adresse hinterlegt, bietet der Brief die Post per E-Mail an (Platzhalter {E-Mail-Hinweis}), und der Abschnitt hat eine Zeile „Post künftig per E-Mail an“
- Der gekürzte Text im E-Mail-QR-Code wird jetzt auch bei bestehenden Daten übernommen (sofern nicht selbst geändert)

#### Version 1.8.1

- Eingegangene Zählerstände: Ist die Zahl kleiner als der letzte bekannte Stand, wird sie trotzdem vorgeschlagen und rot mit „bitte prüfen“ markiert statt „nicht erkannt“ anzuzeigen

#### Version 1.8.0

- Neuer Reiter „Stammdaten“ mit den Unterseiten Nutzer, Garagen und Zähler (ersetzt „Zähler“ und „Garagen & Nutzer“)
- Ableseanschreiben auf einer Seite: Rückmeldeabschnitt unten auf Seite 1, QR-Codes direkt im Abschnitt, letzter Stand je Zähler zur Kontrolle
- Fehlt bei einer Garage die Zählernummer, fragen Brief, Mail und Abschnitt danach (Platzhalter {Zählernummer-Hinweis})
- Zählerwechsel: Hinweis im Brief und in der Mail, eigene Zeile im Abschnitt für neue Zählernummer, Endstand alt und Anfangsstand neu
- Kürzerer Standardtext im E-Mail-QR-Code, damit er sich auch auf schlechten Ausdrucken sicher scannen lässt
- Neue Einstellungsseite „Über die App“ mit Version, Datenbestand und Versionshinweisen; nach einem Update zeigt die App einmal „Was ist neu“

#### Version 1.7.0

- Neue Einstellungsseite „Absender & Konto“: Absender, Telefon, E-Mail, WhatsApp, Konto mit Bankname, PayPal und Wero an einer Stelle für Briefe, E-Mails und QR-Codes
- Signatur unter E-Mails automatisch aus Absender oder als eigener Text
- Texte der Rückmelde-QR-Codes (E-Mail und WhatsApp) einstellbar, Platzhalter {Zählerliste}

#### Version 1.6.0

- GiroCode (QR-Code für Banking-Apps) auf Abrechnung, Zahlungserinnerung und Mahnung; Kontoinhaber/IBAN/BIC mit IBAN-Prüfung
- Optional PayPal.me (mit QR-Code und Betrag) und Wero (Hinweis mit Nummer oder E-Mail)
- Ableseanschreiben mit QR-Codes „Per E-Mail“ und „Per WhatsApp“; Ablese-Mails mit Antwortadresse für Zählerstände
- Zählerstand-Postfach: Die App liest Mails an die Zählerstand-Adresse per IMAP, erkennt Zähler und Stand, Übernahme nach Bestätigung, Fotos werden abgelegt
- Standardtexte für Briefe und Mails um die neuen Bezahl- und Rückmeldewege ergänzt (unveränderte alte Standardtexte werden automatisch ersetzt)

#### Version 1.5.0

- Alle Briefe nach DIN 5008 (Form A oder B): Briefkopf, Anschriftfeld mit Rücksendeangabe, Informationsblock, Falz- und Lochmarken, Fußzeile
- Abrechnung als Anschreiben mit Zahlungsaufforderung (Hochformat) und „Abrechnung im Einzelnen“ (Querformat)
- Briefvorlagen mit Platzhaltern unter Einstellungen → Briefe
- Ableseanschreiben mit Termin, Rückmeldeabschnitt, Sammel-PDF zum Drucken und Sammelversand per E-Mail
- PDF-Vorschau im Abrechnungsfenster

#### Version 1.4.0

- Einstellungen in Unterseiten: Preise & Tarife, Abrechnung, Zahlung & Mahnwesen, E-Mail, Daten
- E-Mail-Vorlagen im eigenen Fenster mit Live-Vorschau für einen wählbaren Nutzer
- Abrechnungsfenster zweispaltig: Abrechnung links, Aktionen und Verlauf rechts
- Neuer Reiter „Dokumente“ mit Filtern nach Jahr, Art, Nutzer und Versand
- Erklärtexte einklappbar (ⓘ)

#### Version 1.3.0

- Updates über ein GitHub-Repository: Home Assistant meldet neue Versionen selbst
- Die Dokumentenliste liegt jetzt neben den PDFs im Ablageordner und übersteht eine Neuinstallation

#### Version 1.2.0

- PDFs werden automatisch im Freigabeordner share abgelegt, Dokumentenliste pro Nutzer
- E-Mails mit PDF-Anhang direkt aus der App versenden (SMTP, z. B. iCloud Mail), Kopie an dich
- Teilen-Menü und .eml-Entwurf entfallen

#### Version 1.1.0

- E-Mail-Texte für Abrechnung, Erinnerung und Mahnung unter Einstellungen bearbeitbar
- Signatur und neue Platzhalter {Anrede}, {Signatur}, {Bankverbindung}

#### Version 1.0.0

- Erste Version als Home-Assistant-App

</details>

Der vollständige Verlauf steht auch in [garagenstrom/CHANGELOG.md](garagenstrom/CHANGELOG.md), die Bedienungsanleitung in [garagenstrom/DOCS.md](garagenstrom/DOCS.md).
