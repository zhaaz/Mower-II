# Mower II – TODO

**Stand:** 05.11.2026  
**Zweck:** Verbindliche operative Aufgabenliste für Entwicklung und Praxistests

Die technische Beschreibung des aktuellen Softwarestands befindet sich in
[`PROJEKTBESCHREIBUNG.md`](PROJEKTBESCHREIBUNG.md). Diese Datei enthält nur
offene Arbeiten. Erledigte Aufgaben werden durch Tests, Dokumentation und
Git-Commits nachvollziehbar abgeschlossen und anschließend aus dieser Liste
entfernt.

## Als Nächstes

- [ ] **Abschlussmeldungen der Absteckung überarbeiten**
  - je Punkt zwischen markiert und gemessen, markiert ohne Messung sowie Fehler
    unterscheiden,
  - übersichtliche Gesamtzusammenfassung nach mehreren Punkten anzeigen.
- [ ] **Fehler und Abbruch der Initialisierung klarer melden**
  - bei einem fehlgeschlagenen Schritt die konkrete Ursache verständlich
    anzeigen,
  - betroffene Komponente und fehlgeschlagenen Initialisierungsschritt nennen,
  - deutlich machen, welche Komponenten bereits bereit sind und was für die
    Fortsetzung noch fehlt,
  - Statusanzeige, Log und Fehlermeldung konsistent aktualisieren.
- [ ] **Default-Buttons und Tastaturbedienung vereinheitlichen**
  - sinnvolle, sichere Standardaktion für `Enter` festlegen,
  - neutrale Dialogaktion einheitlich **Schließen** nennen und – sofern keine
    ausdrücklich festgelegte fachliche Standardaktion gilt – als
    Enter-Standard verwenden; nicht zwischen **Abbrechen** und **Schließen**
    wechseln,
  - im Trafo-Fenster **Trafo übernehmen** als Enter-Standardaktion setzen,
    sobald eine gültige Transformation vorliegt und der Button freigegeben ist,
  - im Fenster **System initialisieren** nach beendetem Vorgang **Schließen**
    als Enter-Standardaktion setzen, sobald keine Initialisierung mehr läuft,
  - `Escape` einheitlich für Abbruch beziehungsweise Schließen verwenden,
  - destruktive oder bewegungsauslösende Aktionen nicht versehentlich als
    Standard vorbelegen.
- [ ] **Datei-Menü überarbeiten**
  - Projektverwaltung, Punktimport und Exporte logisch gruppieren,
  - Bezeichnungen und Reihenfolge vereinheitlichen,
  - selten verwendete Funktionen von den Hauptaktionen trennen.
- [ ] **Komponentenverbindungen zuverlässig validieren**
  - prüfen, warum ein geöffneter falscher COM-Port teilweise als erfolgreiche
    Verbindung angezeigt wird,
  - `verbunden` erst nach erkanntem Geräteprotokoll, plausibler Antwort oder
    gültigen erwarteten Daten melden,
  - Validierung und Timeout für XYZ, Murata und GYEMS getrennt festlegen,
  - Portname und Validierungsergebnis eindeutig im Status und Log anzeigen,
  - Fehlerfall „Port lässt sich öffnen, aber falsches Gerät antwortet“ testen.

## Praxistests

- [ ] Prüfung `KAL-ROB-01`: Kalibrierung vor und nach zehn vollständigen
  Stiftwechseln durchführen und auswerten.
- [ ] Prüfung `KAL-ROB-02`: Kalibrierung vor und nach 100 vollständigen
  Markierungen durchführen und auswerten.
- [ ] Neues XYZ-Bedienfenster im getrennten und verbundenen Zustand prüfen.
- [ ] Gesamt-Homing sowie X-, Y- und Z-Homing einzeln an der Hardware testen.
- [ ] Prüfen, dass Fahrbefehle erst nach vollständiger Referenzierung aktiv sind.
- [ ] Prüfen, dass ein fehlgeschlagenes Re-Homing die Fahrfreigabe entfernt.
- [ ] Tracker-Stabilitätsprüfung mehrfach mit beiden UDP-Formaten testen.
- [ ] Export und Full Export mit realen Projekt- und Messdaten kontrollieren.

## Später

- [ ] Dialogaufbau, Statusanzeigen und Buttonbezeichnungen projektweit
  vereinheitlichen.
- [ ] Reproduzierbaren Hardware-in-the-Loop-Gesamttest definieren.
- [ ] Release-, Update- und Rollbackprozess festlegen.
