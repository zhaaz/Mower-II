# Mower II – Technische Grundlage für wissenschaftliche Texte

**Stand:** 19.11.2026  
**Softwarestand:** Commit `4f11cda`  
**Zweck:** Kompakte, fachlich strukturierte Grundlage zur Beschreibung von
Aufbau, Messprinzip und Funktionsweise des Mower II.

> Diese Datei beschreibt den implementierten und dokumentierten Projektstand.
> Sie ist keine fertige wissenschaftliche Veröffentlichung. Aussagen zu
> Genauigkeit, Robustheit und Einsatzgrenzen müssen durch Versuche belegt und
> durch geeignete Literaturquellen ergänzt werden.

## 1. Systemidee und Zielsetzung

Mower II ist ein mobiler, rechnergestützter Absteckwagen zur automatisierten
Übertragung digital vorliegender Sollkoordinaten auf eine reale Bodenfläche.
Die Sollpunkte liegen in einem übergeordneten Projekt- beziehungsweise
Lasertrackerkoordinatensystem vor. Ein Lasertracker misst die Position eines
auf dem Wagen montierten Reflektors. Ein lokaler XYZ-Roboter bewegt einen
Markierstift innerhalb seines Arbeitsraums zur berechneten Zielposition und
zeichnet dort eine definierte Markierungsform, optional einschließlich Text.

Das System verbindet damit eine großräumige externe Positionsmessung mit einer
kleinräumigen lokalen Positioniereinheit. Der Wagen muss nicht exakt über dem
Sollpunkt aufgestellt werden. Es genügt, dass der Sollpunkt nach Bestimmung der
aktuellen Wagenlage innerhalb des lokalen Arbeitsraums des XYZ-Roboters liegt.

## 2. Funktionale Systemarchitektur

```mermaid
flowchart LR
    P[Projekt- und Absteckpunkte] --> APP[Mower Operator]
    LT[Lasertracker / SpatialAnalyzer] -->|UDP: Reflektorposition| APP
    M[Murata SCH16T] -->|Gierwinkel / Drehrate| APP
    APP -->|G-Code über USB| XYZ[XYZ-Roboter und Markierstift]
    APP -->|RS485 über USB| GY[GYEMS-Reflektornachführung]
    APP --> D[Config, Projekte, Messungen, Historien und Logs]
```

Die Windows-Anwendung **Mower Operator** koordiniert die Komponenten. Sie
validiert Verbindungen, führt Homing, Transformation und Kalibrierungen aus,
berechnet erreichbare Punkte, steuert die Markierung und speichert Ergebnisse.
Zeitaufwendige Hardwarezugriffe laufen über Worker, Threads und Queues, damit
die Bedienoberfläche responsiv bleibt.

## 3. Wesentliche Komponenten

| Komponente | Funktion im System |
| --- | --- |
| Lasertracker mit SpatialAnalyzer | Externe dreidimensionale Messung des oberen Reflektors; Übertragung per UDP |
| Lokaler XYZ-Roboter | Relative Positionierung des Markierstifts im Arbeitsraum des Wagens |
| SKR 3 mit Marlin | Ausführung der G-Code-Bewegungsbefehle und Homing-Abläufe |
| Markierstift | Physische Übertragung von Symbol und optionaler Beschriftung auf den Untergrund |
| Oberer Reflektor | Vom Lasertracker beobachteter Referenzpunkt des beweglichen Systems |
| Murata SCH16T-K01 | Messung der relativen Gierwinkeländerung des Wagens |
| Arduino Nano ESP32 | Auslesen des Murata-Sensors und serielle Bereitstellung der Messwerte |
| GYEMS-Drehmotor | Ausrichtung des Reflektors zum Lasertracker |
| Bedienrechner | Ausführung von Mower Operator, Datenhaltung und Bedienung |

Der Lasertracker misst nicht unmittelbar die Stiftspitze, sondern den oberen
Reflektor. Dessen mechanischer Versatz zur Markierung wird als Vektor
`marker_to_reflector_robot` im lokalen Roboterkoordinatensystem beschrieben.

## 4. Koordinatensysteme und Messmodell

Das System verwendet zwei zentrale Koordinatensysteme:

1. Das **Tracker- beziehungsweise Projektkoordinatensystem** enthält die
   Sollpunkte und die vom Lasertracker gemessenen Reflektorpositionen.
2. Das **Roboterkoordinatensystem** beschreibt den lokalen Arbeitsraum und die
   Positionen des XYZ-Roboters.

Die Abbildung einer Roboterkoordinate \(\mathbf{x}_R\) in das Trackersystem
erfolgt durch eine räumliche Helmert-Transformation:

\[
\mathbf{x}_{LT} = \mathbf{t} + s\,\mathbf{R}\,\mathbf{x}_R
\]

Dabei sind \(\mathbf{t}\) die Translation, \(s\) der Maßstab und
\(\mathbf{R}\) die Rotationsmatrix. Der Maßstab kann festgehalten oder
mitgeschätzt werden; ein geschätzter Maßstab wird nur innerhalb einer
konfigurierten Abweichung von 1 akzeptiert.

Für die Zielpunktberechnung wird zusätzlich der kalibrierte
Marker-/Reflektoroffset berücksichtigt. Vereinfacht gilt:

1. Der Projektpunkt wird auf die bei der Transformation bestimmte
   Markierebene bezogen.
2. Der in das Trackersystem rotierte Marker-/Reflektoroffset wird addiert.
3. Der dadurch erforderliche Reflektor-Sollpunkt wird durch die inverse
   Helmert-Transformation in eine lokale Roboterposition überführt.
4. Nur Positionen, deren vollständige Markierungsgeometrie in den lokalen
   Arbeitsraum passt, werden freigegeben.

Längen werden in Millimetern, Winkel in Grad und Winkelgeschwindigkeiten in
Grad pro Sekunde verarbeitet.

## 5. Bestimmung der Wagenlage durch Transformation

Nach dem Aufstellen des Wagens wird die Beziehung zwischen Roboter- und
Trackersystem neu bestimmt:

1. XYZ ist verbunden und vollständig referenziert; der Tracker liefert
   aktuelle Messdaten.
2. Der Roboter fährt standardmäßig fünf räumlich verteilte lokale XY-Punkte
   auf sicherer Höhe an.
3. Nach Abschluss und Verifikation der Bewegung wird die Reflektorposition mit
   dem Lasertracker aufgenommen.
4. Aus den korrespondierenden Roboter- und Trackerpunkten wird die
   Helmert-Transformation berechnet.
5. RMS, maximale Restklaffung und gegebenenfalls Maßstab werden bewertet.
6. Erst die ausdrückliche Übernahme macht die Transformation für Absteckungen
   gültig.

Bei fünf Messpunkten kann der Transformationsworkflow mögliche Ausreißer durch
den Vergleich zulässiger Vierpunktkombinationen behandeln. Die beste gültige
Lösung wird vorgeschlagen. Diese Ausreißerbehandlung betrifft die
Wagentransformation und ist von der Marker-/Reflektoroffset-Kalibrierung zu
unterscheiden.

Eine nachträgliche Änderung der Wagenorientierung wird durch den Murata-Sensor
überwacht. Überschreitet die Winkeländerung den konfigurierten Grenzwert, wird
die Transformation ungültig und darf nicht weiter zur Absteckung verwendet
werden.

## 6. Definition einer stabilen Trackeraufnahme

Transformation, Kalibrierung und Kontrollmessung verwenden eine gemeinsame
Stable-Point-Routine. Eine Aufnahme gilt als stabil, wenn:

- mindestens die konfigurierte Anzahl neuer Messwerte vorliegt,
- ausschließlich Messwerte nach Beginn der Aufnahme verwendet werden,
- gegebenenfalls eine Mindestdauer des Messfensters erreicht wird und
- der größte paarweise räumliche 3D-Abstand innerhalb des Fensters die
  konfigurierte Schwelle nicht überschreitet.

Im derzeit verwendeten Versuchsstand werden drei neue Werte gefordert; deren
maximale gegenseitige 3D-Streuung darf höchstens `0,1 mm` betragen. Als
Messwert wird der arithmetische Mittelwert dieses stabilen Fensters verwendet.
Kann innerhalb des konfigurierten Timeouts kein stabiles Fenster gebildet
werden, schlägt die Messung mit einer diagnostischen Timeoutmeldung fehl.

## 7. Marker-/Reflektoroffset-Kalibrierung

Die Offsetkalibrierung bestimmt den mechanischen Vektor zwischen tatsächlich
gesetzter Markierung und oberem Reflektor:

1. Der Roboter zeichnet fünf feste Kalibrierpunkte mit den aktuell
   konfigurierten Markierparametern.
2. Nach jedem Punkt fährt er nochmals auf die definierte Roboterposition und
   der obere Reflektor wird per Stable Point gemessen.
3. Aus den fünf Paaren aus Roboterposition und oberem Reflektor wird zunächst
   eine Roboter-/Reflektor-Transformation berechnet und vor der manuellen
   Messung bewertet. Bei unplausiblen Kennwerten können die
   Reflektormessungen ohne erneutes Zeichnen wiederholt werden.
4. Danach werden die realen Bodenmarkierungen manuell mit CCR beziehungsweise
   Nest eingemessen. Vom gemessenen CCR-Zentrum wird der konfigurierte
   CCR-Radius in Tracker-Z abgezogen.
5. Für jeden Punkt wird im Trackersystem die Differenz
   \(\mathbf{x}_{Reflektor}-\mathbf{x}_{Marker}\) gebildet. Da es sich um
   einen Vektor handelt, wird er nur mit Rotation und Maßstab, nicht mit der
   Translation, in das Robotersystem zurückgeführt:

\[
\mathbf{v}_{R} = \frac{\mathbf{R}^{T}
\left(\mathbf{x}_{Reflektor,LT}-\mathbf{x}_{Marker,LT}\right)}{s}
\]

6. Der gespeicherte Marker-/Reflektoroffset ist derzeit der gleichgewichtete
   arithmetische Mittelwert aller fünf Einzelvektoren.

In dieser Offsetkalibrierung findet gegenwärtig **keine automatische
Ausreißeraussortierung** statt. Abweichungsvektoren, Abweichungsbeträge,
Standardabweichungen, RMS und Maximum werden ausgewiesen, alle fünf
Einzelvektoren gehen jedoch in den Mittelwert ein. JSON- und TXT-Historien
speichern Rohmessungen, Einzelvektoren, Abweichungen und Mittelwert für spätere
Robustheitsuntersuchungen.

## 8. Absteck- und Markierablauf

Voraussetzungen für eine reguläre Absteckung sind eine verbundene und
referenzierte XYZ-Einheit, aktuelle Trackerdaten, eine gültige Transformation
und mindestens ein erreichbarer Projektpunkt.

Für einen Punkt läuft der Vorgang in dieser Reihenfolge ab:

1. Projektkoordinate, Markierebene, Transformation und Offset ergeben die
   lokale Roboterposition.
2. Symbol und optionaler Text werden unmittelbar vor der Ausführung nochmals
   vollständig gegen den Arbeitsraum geprüft.
3. Optional wird die Z-Achse neu referenziert und anschließend `Z_TRAVEL`
   angefahren.
4. XY fährt auf `Z_TRAVEL` direkt zum Startpunkt des ersten Strichs; eine
   unnötige Zwischenfahrt zur Punktmitte entfällt.
5. Die Markierung wird auf `Z_MARK` gezeichnet. Zwischen getrennten
   Linienzügen hebt der Stift auf `Z_CLEAR` ab.
6. Nach Symbol und Beschriftung fährt der Stift auf `Z_TRAVEL`. Die
   Firmware-Barriere `M400` bestätigt den physischen Abschluss aller
   Bewegungen.
7. Für die optionale Kontrollmessung fährt XY auf `Z_TRAVEL` zur Punktmitte.
8. Der obere Reflektor wird per Stable Point gemessen. Nach Abzug des in das
   Trackersystem übertragenen Marker-/Reflektoroffsets entsteht die geschätzte
   reale Markierungsposition.
9. Abweichungen zum Sollpunkt werden als dX, dY, dZ, d2D und d3D gespeichert.

Ein Fehler der Kontrollmessung ändert nicht rückwirkend die Tatsache, dass der
Punkt physisch markiert wurde. Markierstatus und Messstatus werden deshalb
getrennt gespeichert und angezeigt.

## 9. Prüfung der Markierbarkeit

Die Markierbarkeit wird dreistufig bewertet:

1. **Grobe Live-Schätzung:** Während der Wagenbewegung wird aus
   Reflektorposition, Roboterposition und Orientierung ein geschätzter
   Arbeitsraum erzeugt. Punkte werden nur als „voraussichtlich erreichbar“
   bezeichnet.
2. **Genaue Prüfung nach der Transformation:** Projektpunkt und vollständiges
   Symbol werden in Roboterkoordinaten gegen den lokalen Arbeitsraum geprüft.
3. **Unmittelbare Ausführungsprüfung:** Direkt vor der Markierung werden Form,
   Größe, Winkel und tatsächliche Beschriftung erneut geprüft. Passt nur der
   Text nicht, kann ohne Text markiert oder der Punkt übersprungen werden. Passt
   bereits das Symbol nicht, wird keine Bewegung ausgeführt.

Diese Trennung verhindert, dass eine grobe Live-Anzeige als genaue
Markierfreigabe interpretiert wird.

## 10. Reflektornachführung und Orientierungsüberwachung

Der GYEMS-Drehmotor richtet den Reflektor zum bekannten Trackerstandpunkt aus.
Die automatische Reflektornachführung verwendet Trackerstandpunkt, aktuelle
Reflektorposition, Murata-Orientierung und mechanische Motorreferenz. Ein
proportionaler Regler erzeugt aus dem Winkelfehler eine begrenzte
Motorgeschwindigkeit. Totband, Maximalgeschwindigkeit, Befehlsintervall und
Vorzeichen sind konfigurierbar.

Fehlen Trackerstandpunkt, aktuelle Messung, Muratawert, GYEMS-Verbindung oder
mechanische Referenz, darf die Nachführung nicht aktiviert werden. Beim
Deaktivieren wird ein Geschwindigkeitskommando von null gesendet.

## 11. Daten, Nachvollziehbarkeit und Qualitätskennwerte

Das System speichert getrennt:

- Konfiguration und aktive Kalibrierwerte,
- Punkt- und Projektdateien,
- automatische Projektsicherungen,
- Standard- und Full-Exporte,
- Kalibrierhistorien,
- Mess- und Komponentenlogs.

Die Transformationsqualität wird über Punktanzahl, RMS, maximale
Restklaffung und Maßstab bewertet. Für Absteckpunkte werden Markierstatus,
Messstatus, Reflektormessung, geschätzte Markerposition und Soll-Ist-
Abweichungen gespeichert. Diese Trennung unterstützt sowohl die operative
Fehlerdiagnose als auch spätere statistische Auswertungen.

## 12. Implementierte Schutzmaßnahmen und Grenzen

Softwareseitig vorhanden sind unter anderem:

- protokollspezifische Verbindungsvalidierungen statt reiner Portprüfung,
- Homing- und achsweise Fahrfreigaben,
- Arbeitsraum- und Markiergeometrieprüfungen,
- sichere Z-Höhen für längere XY-Bewegungen,
- verifizierte Bewegungsabschlüsse und Timeouts,
- Invalidierung der Transformation bei zu großer Orientierungsänderung,
- nachvollziehbare Logs, Projekte und Kalibrierhistorien.

Mower Operator ist keine sicherheitsgerichtete Maschinensteuerung. Mechanische
Endschalter, Not-Halt, sichere Spannungsabschaltung, Kollisionsschutz und die
Aufsicht durch eine eingewiesene Person bleiben erforderlich.

## 13. Offene wissenschaftliche Untersuchungen

Für belastbare Aussagen in einem Paper sind insbesondere noch experimentell zu
untersuchen beziehungsweise vollständig auszuwerten:

- Wiederholgenauigkeit der Marker-/Reflektoroffset-Kalibrierung nach
  wiederholtem Stiftwechsel,
- Veränderung der Kalibrierung nach einer größeren Zahl von Markierungen,
- Verhalten direkt an den Grenzen des lokalen Arbeitsraums,
- Einfluss von Untergrund, Wagenneigung, mechanischem Spiel und
  Reflektorausrichtung,
- Wiederhol- und Langzeitgenauigkeit der Transformation,
- vollständiger Hardware-in-the-Loop-Gesamttest,
- Einsatzgrenzen bezüglich Untergrund, Neigung und Umgebungsbedingungen.

Offene Versuche stehen in [`TODO.md`](TODO.md); der aktuelle technische
Systemstand ist ausführlicher in
[`PROJEKTBESCHREIBUNG.md`](PROJEKTBESCHREIBUNG.md) dokumentiert.

## 14. Empfohlene Verwendung im Paper-Chat

Der Paper-Chat sollte diese Datei als technische Primärzusammenfassung nutzen
und für Details gezielt folgende Quellen hinzuziehen:

- [`PROJEKTBESCHREIBUNG.md`](PROJEKTBESCHREIBUNG.md) für den verbindlichen
  aktuellen Ablauf,
- [`MODULUEBERSICHT.md`](MODULUEBERSICHT.md) für Softwaremodule und
  Datenflüsse,
- [`LEXIKON.md`](LEXIKON.md) für konsistente Begriffe,
- [`UEBERPRUEFUNGEN.md`](UEBERPRUEFUNGEN.md) und Kalibrierhistorien für
  Versuchsdaten,
- Quellcode nur zur Klärung noch nicht dokumentierter Implementierungsdetails.

Mechanische Maße, Fotos, Literaturbelege und statistisch abgesicherte
Genauigkeitsaussagen dürfen nicht aus Platzhaltern oder einzelnen Testläufen
abgeleitet werden.
