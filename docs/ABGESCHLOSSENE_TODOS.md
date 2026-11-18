# Mower II – Abgeschlossene TODOs

**Stand:** 18.11.2026

Diese Übersicht dokumentiert abgeschlossene Entwicklungspunkte. Details zum
aktuellen Verhalten stehen in [`PROJEKTBESCHREIBUNG.md`](PROJEKTBESCHREIBUNG.md),
noch offene Arbeiten in [`TODO.md`](TODO.md).

## Projektstruktur und Daten

- Projektweite Wissensstruktur mit Modulübersicht, Lexikon,
  Entwicklungsrichtlinien und verbindlichen Agentenregeln eingeführt.
- Alle gepflegten Python-Dateien mit einer knappen Modulbeschreibung versehen
  und durch einen Regressionstest gegen fehlende Beschreibungen abgesichert.
- Projektstruktur bereinigt und Altbestände entfernt (`383a2a6`).
- Zentrale Projektdokumentation und geordnete Laufzeit-Datenstruktur eingeführt.
- Datei-Menü und Projekt-Speichern mit `Ctrl+S` vereinheitlicht (`fee6fd9`).
- Kalibrierhistorie als fortlaufende CSV- und TXT-Datei ergänzt.
- Arduino-Murata- und Marlin-SKR3-Firmwarestände in das Projekt aufgenommen (`71746cf`).

## Hardware und Verbindungen

- Murata-Empfang und Testfenster repariert; bestehende Verbindung kann im
  Testfenster mitverwendet werden.
- Eindeutige Murata-Firmwarekennung und Datenstromprüfung ergänzt.
- Verbindungsprüfungen für Tracker, XYZ/SKR, Murata und GYEMS ergänzt.
- Einzelachsen-Homing und achsweise Fahrfreigabe für X, Y und Z umgesetzt und
  am Gerät getestet.
- Manuelle XYZ-Bedienung um Verbindung, Einzelachsen-Homing und **Auf Mitte**
  ergänzt; Y-Richtung und Y-Arbeitsraum korrigiert.

## Transformation, Tracker und Messung

- Beide bekannten Tracker-UDP-Formate unterstützt und praktisch getestet.
- UDP-Rohdatentest unter Tracker ergänzt.
- Stable-Point-Aufnahme zentralisiert: drei neue Werte, maximal 0,1 mm
  Streuung, Mittelwertbildung und konfigurierbarer Timeout.
- Transformation wartet an jedem Punkt auf die vollständige Stable-Point-
  Aufnahme; Kontrollmessungen verwenden dieselbe Routine.
- Kontrollmessung auf `Z_TRAVEL` vereinheitlicht und Ablauf dokumentiert.
- Marker-/Reflektorkalibrierung um eine Zwischenbewertung der
  Roboter-/Reflektor-Trafo mit Wiederholungsmöglichkeit ergänzt.
- Kalibrierhistorie um alle fünf Einzelmessungen, berechnete Offsetvektoren,
  Abweichungen und den verwendeten Mittelwert erweitert.
- MATLAB-Auswertung zum gemeinsamen XY-Vergleich beliebig vieler
  Marker-Offset-Historien ergänzt.

## Markierungen und Bedienung

- Markerformen erweitert und `circle_point` korrigiert.
- Testmarkierung um Form, Markierungsgröße, Textgröße und dauerhafte Defaults
  ergänzt; Abschlussfahrt auf `Z_TRAVEL` sichergestellt.
- Positionsvorschau mit den Optionen Abbrechen, geplante Markierung und nur
  Punkt markieren ergänzt.
- Absteckdialog um Messstatus, Fortschrittsanzeige und Abschlussmeldung ergänzt.
- Erneutes Markieren mit Warnung vor dem Überschreiben vorhandener Messdaten
  ermöglicht.
- Beschriftungsauswahl wird in der Config gespeichert und wiederverwendet.
- Dreistufige Markierbarkeitsprüfung aus Live-Schätzung, genauer Symbolprüfung
  nach der Transformation und letzter Symbol-/Textprüfung umgesetzt.
- Temporäre Untersuchungsfunktion für eine frei wählbare Anzahl zufälliger
  Markierungen ohne Beschriftung und Kontrollmessung ergänzt.
- Markierfahrt geglättet: direkte Fahrt auf `Z_TRAVEL` zum ersten Strich,
  anschließend `Z_CLEAR`/`Z_MARK` und erst zur Kontrollmessung zur Punktmitte.
- Sicherheitsabfrage vor dem Beenden des Programms ergänzt.

## Export und Dialoge

- Standardexport im Importformat und Full Export mit erweiterten Messdaten
  ergänzt (`467d102`).
- Sichere Enter-Standards für zentrale Ein-Button-Dialoge vereinheitlicht.
- Bestätigungen für das Laden von Trackerstationen ergänzt.
- Zoomzustand der Kartenansicht über Dialogabläufe hinweg erhalten.
