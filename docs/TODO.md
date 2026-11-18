# Mower II – TODO

**Stand:** 10.11.2026
**Zweck:** Verbindliche operative Aufgabenliste für Entwicklung und Praxistests

Die technische Beschreibung des aktuellen Softwarestands befindet sich in
[`PROJEKTBESCHREIBUNG.md`](PROJEKTBESCHREIBUNG.md). Diese Datei enthält nur
offene Arbeiten. Erledigte Aufgaben werden durch Tests, Dokumentation und
Git-Commits nachvollziehbar abgeschlossen und anschließend aus dieser Liste
entfernt. Eine Übersicht abgeschlossener Arbeiten steht in
[`ABGESCHLOSSENE_TODOS.md`](ABGESCHLOSSENE_TODOS.md).

## Praxistests

- [ ] Prüfung `KAL-ROB-01`: Ausgangskalibrierung durchführen, anschließend
  zehn vollständige Stiftwechsel jeweils direkt durch eine neue Kalibrierung
  prüfen und die Wiederholgenauigkeit der Stifthalterung auswerten.
- [ ] Prüfung `KAL-ROB-02`: Kalibrierung vor und nach 100 vollständigen
  Markierungen durchführen und auswerten.
- [ ] Grenzbereich des Arbeitsraums prüfen: Punkte direkt innerhalb, auf und
  außerhalb der Grenzwerte testen und kontrollieren, ob sie korrekt als für
  die Absteckung gültig beziehungsweise ungültig eingestuft werden.
- [ ] „Kalibrierung abbrechen“ soll den laufenden Kalibrierungsvorgang
  abbrechen und anschließend das Kalibrierungsfenster schließen.
- [ ] Export und Full Export mit realen Projekt- und Messdaten kontrollieren.

## Später

- [ ] Dialogaufbau, Statusanzeigen und Buttonbezeichnungen projektweit
  vereinheitlichen.
- [ ] Reproduzierbaren Hardware-in-the-Loop-Gesamttest definieren.
- [ ] Release-, Update- und Rollbackprozess festlegen.
