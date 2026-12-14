# ⚡ Garagenstrom

![Version](https://img.shields.io/badge/Version-1.11.0-f0b400) ![Home Assistant](https://img.shields.io/badge/Home%20Assistant-App-18bcf2)

Home-Assistant-App für die Stromabrechnung einer Garagengemeinschaft.

**Aktuelle Version: 1.11.0**

- [Bedienungsanleitung](DOCS.md)
- [Versionsverlauf](CHANGELOG.md)

## Neu in Version 1.11.0

- Zähler-IDs: Jeder Zähler hat eine feste ID (Z001 …), alter und neuer Zähler einer Garage sind so auch ohne Zählernummer eindeutig; die IDs werden beim Update automatisch vergeben
- Zählerart digital, analog oder unbekannt unter Stammdaten → Zähler, mit Zusammenfassung und Karte „Umstellung auf digital“ in der Übersicht
- Zählerstand erfassen: nur eingebaute Zähler zur Auswahl, ausgebaute per Häkchen zur Korrektur; ein Stand außerhalb der Einbauzeit wird abgelehnt und der passende Zähler vorgeschlagen
- Erfasste Stände: bei Garagen mit mehreren Zählern lässt sich jeder Stand per Auswahl dem richtigen Zähler zuordnen, falsch zugeordnete Stände sind markiert
- Eingang: Karten neu angeordnet und auf dem iPhone gut bedienbar, Übernehmen und Verwerfen unten, „Ganze Mail anzeigen“ mit zitiertem Text
- Eingang: Antworten ohne Zahl und ohne Foto (z. B. nur ein Gruß) landen in „Antworten ohne Zählerstand“ und zählen nicht als neue Mail
- Ablesung ankündigen: kürzere, gleich große Knöpfe, auf dem iPhone untereinander
