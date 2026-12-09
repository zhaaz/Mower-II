












# Mower II – Projektdokumentation

Ergänzende Navigations- und Arbeitsdokumente:

- [`MODULUEBERSICHT.md`](MODULUEBERSICHT.md) – Zuständigkeiten und Datenflüsse,
- [`LEXIKON.md`](LEXIKON.md) – verbindliche Fachbegriffe und Codebenennungen,
- [`ENTWICKLUNGSRICHTLINIEN.md`](ENTWICKLUNGSRICHTLINIEN.md) – Regeln für Code und Dokumentation,
- [`PAPER_GRUNDLAGE.md`](PAPER_GRUNDLAGE.md) – verdichtete technische Grundlage für wissenschaftliche Texte,
- [`TODO.md`](TODO.md) und [`ABGESCHLOSSENE_TODOS.md`](ABGESCHLOSSENE_TODOS.md) – Arbeitsstand.

**Dokumenttyp:** Technische Projektbeschreibung und Betriebsübersicht  
**Stand:** 18.11.2026<br>
**Projektstatus:** Entwicklung und Erprobung  
**Projektverantwortlich:** Andreas Wehner  
**Organisation:** Institut für Geodäsie  
**E-Mail:** [andreas.wehner@unibw.de](mailto:andreas.wehner@unibw.de)  
**Repository:** `https://github.com/zhaaz/Mower-II`

> Diese Dokumentation beschreibt den gegenwärtigen Softwarestand. Stellen mit
> `[TODO]` sind bewusst als Platzhalter angelegt. Sie sollten vor einer formalen
> Übergabe, Abnahme oder dauerhaften Inbetriebnahme ergänzt werden.
>
> Die verbindliche operative Aufgabenliste für Entwicklung und Praxistests
> wird getrennt in [`TODO.md`](TODO.md) gepflegt.
> Reproduzierbare praktische Prüfabläufe und Ergebnisprotokolle werden in
> [`UEBERPRUEFUNGEN.md`](UEBERPRUEFUNGEN.md) geführt.

---

## 1. Kurzbeschreibung

Mower II ist ein mobiler, rechnergestützter Absteckwagen zur automatisierten
Übertragung von Sollkoordinaten auf eine reale Bodenfläche. Zu markierende
Punkte werden aus einer Punkt- oder Projektdatei eingelesen. Ein Lasertracker
bestimmt die Position des am Wagen montierten Reflektors. Ein lokaler
XYZ-Roboter fährt die daraus berechnete Position innerhalb seines Arbeitsraums
an und zeichnet die gewünschte Markierung mit einem Stift auf den Untergrund.

Die Orientierung des Wagens wird mit einem Murata SCH16T-K01 erfasst. Ein
GYEMS-Drehmotor richtet den Reflektor während des Betriebs automatisch zum
Lasertracker aus. Die zentrale Windows-Anwendung **Mower Operator** verbindet
die Komponenten, führt Kalibrierung und Transformation aus, prüft die
Systemzustände und steuert den Markierablauf.

Der früher verwendete KVH DSP-3100 wurde im aktiven System durch den Murata
SCH16T-K01 ersetzt. Der nicht mehr verwendete KVH-Altbestand wurde aus dem
Repository entfernt.

## 2. Projektziele

### 2.1 Hauptziele

- Einlesen von Absteckpunkten in einem übergeordneten Projekt- bzw.
  Lasertracker-Koordinatensystem.
- Bestimmung der aktuellen Wagenlage durch Messungen mit einem Lasertracker.
- Transformation der Sollpunkte in das lokale Koordinatensystem des
  XYZ-Roboters.
- Automatisches Anfahren und physisches Markieren erreichbarer Punkte.
- Überwachung der Wagenorientierung und Invalidierung einer nicht mehr
  gültigen Transformation.
- Automatische Nachführung des Reflektors zum Lasertracker.
- Nachvollziehbare Speicherung von Projekten, Messergebnissen, Einstellungen
  und Logs.

### 2.2 Abgrenzung

Das Programm ersetzt keine sicherheitsgerichtete Maschinensteuerung. Die
Software prüft Zustände und Arbeitsraumgrenzen, kann jedoch mechanische
Endschalter, Not-Halt, sichere Spannungsabschaltung und die Aufsicht durch eine
eingewiesene Person nicht ersetzen.

> **TODO – Einsatzgrenzen:** Zulässige Untergründe, Umgebungsbedingungen,
> maximale Neigung, Temperaturbereich und Einsatzgebiet dokumentieren.

## 3. Systemübersicht

```mermaid
flowchart TD
    SA["Lasertracker / SpatialAnalyzer"] -->|"UDP: Reflektorposition"| APP["Mower Operator"]
    MUR["Murata SCH16T + Arduino"] -->|"USB / seriell"| APP
    APP -->|"USB / seriell"| XYZ["XYZ-Roboter mit Markierstift"]
    APP -->|"USB / seriell"| GY["GYEMS-Reflektormotor"]
    APP --> DATA["Config, Projekte, Messungen und Logs"]
```

### 3.1 Hardwarekomponenten

| Komponente | Aufgabe | Schnittstelle | Aktuelle Softwareparameter |
| --- | --- | --- | --- |
| Bedienrechner | Ausführung von Mower Operator und Bedienung | Windows, USB, Netzwerk | `[TODO: freigegebene Windows-Version und Mindestauflösung]` |
| Lasertracker | Messung der Reflektorposition | UDP über LAN/WLAN | Port standardmäßig `10000` |
| SpatialAnalyzer | Bereitstellung der Trackermesswerte | UDP-Ausgabe | `[TODO: verwendeten Measurement Plan und SA-Version dokumentieren]` |
| XYZ-Roboter | Lokales Positionieren und Markieren | Seriell/USB | Standard `115200 Baud`, Port aus Config |
| Murata SCH16T-K01 | Drehrate und relativer Gierwinkel | Über Arduino Nano ESP32 und seriell/USB | `115200 Baud`, ca. `100 Hz` |
| Arduino Nano ESP32 | Auslesen und Vorverarbeiten des Murata-Sensors | USB-CDC | Passendes Arduino-Boardpaket und USB-Erkennung erforderlich; Ausgabeformat siehe Abschnitt 7.3 |
| GYEMS-Motor | Automatische Reflektornachführung (ARN) | Seriell/USB | Standard `115200 Baud`, Motor-ID aus Config |
| Reflektor | Ziel des Lasertrackers | Optisch | CCR-Radius standardmäßig `19,05 mm` |
| Markierstift | Physische Bodenmarkierung | Mechanisch am XYZ-Roboter | Form, Größe und Höhen aus Config |
| Energieversorgung | Versorgung von Rechner/Steuerungen/Motoren | `[TODO]` | `[TODO: Akkus, Spannungen, Sicherungen und Laufzeit]` |

### 3.2 Mechanischer Aufbau

Der Lasertracker misst den Reflektor, während die zu markierende Position durch
die Stiftspitze definiert wird. Beide Punkte sind mechanisch gegeneinander
versetzt. Dieser Offset wird im lokalen Roboterkoordinatensystem als
`marker_to_reflector_robot` gespeichert und bei Transformation und Markierung
berücksichtigt.

> **TODO – Mechanik:** Gesamtmaße, Gewicht, Radstand, Reflektorhöhe,
> Stifthalterung, XYZ-Verfahrwege und eine bemaßte Aufbauzeichnung ergänzen.

> **TODO – Fotos:** Gesamtansicht, Reflektor/GYEMS, XYZ-Roboter, Murata/Arduino
> und Bedienrechner einfügen.

## 4. Koordinatensysteme und Einheiten

### 4.1 Verwendete Koordinatensysteme

| Bezeichnung | Bedeutung |
| --- | --- |
| LT-/Projektkoordinatensystem | Übergeordnetes System des Lasertrackers bzw. der Absteckpunkte |
| Roboterkoordinatensystem | Lokales XYZ-System des Markierroboters |
| Reflektorposition | Vom Lasertracker gemessener Punkt am Wagen |
| Markerposition | Rechnerisch oder durch Kalibrierung bestimmte Position der Stiftspitze |
| Wagenorientierung | Mit dem Murata relativ zur Transformationslage erfasster Gierwinkel |

Die Software verwendet grundsätzlich:

- Längen in **Millimetern**,
- Winkel in **Grad**,
- Winkelgeschwindigkeiten in **Grad pro Sekunde**,
- Zeitangaben je nach Feld in **Sekunden**, **Millisekunden** oder beim
  Murata-Datenstrom in **Mikrosekunden**.

### 4.2 Transformation

Die Zuordnung zwischen Roboter- und LT-System erfolgt über eine räumliche
Helmert-Transformation. Abhängig von `allow_scale` wird der Maßstab entweder
fest auf 1 gesetzt oder mitgeschätzt. Der geschätzte Maßstab muss innerhalb der
konfigurierten Abweichung von 1 liegen.

Der mechanische Marker-/Reflektoroffset wird separat berücksichtigt. Dadurch
kann der Lasertracker den Reflektor beobachten, obwohl tatsächlich die
Stiftspitze den Sollpunkt markieren muss.

> **TODO – Achsdefinition:** Positive X-, Y- und Z-Richtung von Tracker,
> Roboter und Murata anhand einer Skizze eindeutig dokumentieren.

## 5. Softwarearchitektur

### 5.1 Grundprinzip

```text
Bedienoberfläche
    ↓
Dialoge, Workflows und Services
    ↓
Worker und Receiver
    ↓
Gerätetreiber und Hardware
```

Zeitaufwendige Hardwarezugriffe werden nicht direkt in der GUI ausgeführt.
Worker, Threads und Queues halten die Oberfläche bedienbar und übertragen
Zustände kontrolliert zwischen Hardware- und GUI-Ebene.

### 5.2 Wichtige Projektbereiche

| Bereich | Aufgabe |
| --- | --- |
| `App/` | Hauptfenster, Menüstruktur, Kartenanzeige, Dialoge und anwendungsnahe Services |
| `App/dialogs/` | Initialisierung, Transformation, Kalibrierungen, Punktimport, Testmarkierung und Diagnosen |
| `App/services/` | Projektdateien, flexibler Punktimport, Kartenvisualisierung und Reflektornachführung |
| `XYZ_Robot/` | Worker, Statusverwaltung und Befehle des XYZ-Roboters |
| `Lasertracker/` | UDP-Empfang, Datenzustand und Punktmessung |
| `Murata/` | Serieller Treiber, Worker, Status, Drift- und Winkelverarbeitung sowie Tests |
| `GYEMS/` | Kommunikation und Zustandsverwaltung des Reflektormotors |
| `Transformation/` | Helmert-Transformation, Geometrie, Koordinatenabbildung und Transformationsworkflow |
| `config/` | Python-Konfigurationsmodell, Standardwerte, Laden, Migration und Validierung |
| `data/` | Veränderliche Nutzdaten außerhalb des Programmcodes |
| `firmware/` | Versionierte Firmware für Murata-Arduino und künftig SKR/Marlin |
| `tests/` | Automatisierte, hardwarefreie Softwaretests |
| `docs/` | Zentrale Projektdokumentation |

### 5.3 Hauptanwendung

`App/mower_operator_app.py` ist der Einstiegspunkt des Hauptprogramms. Das
Fenster gliedert sich in:

- Punktliste und Details des ausgewählten Punkts,
- 2D-Karte mit Punkten, Tracker, Wagen, Arbeitsraum, Reflektor und Marker,
- Komponenten- und Systemstatus,
- scrollbar aufgebaute Live-Werte,
- Anzeige der aktuellen Aktion,
- Menüs für Dateien, Geräte, Systemfunktionen und Ansicht.

Die Kartenansicht unterstützt Verschieben, Mausrad-Zoom, Zoom hinein/hinaus,
`Zoom all` und einen Reflektorzoom. Der Reflektorzoom zentriert die Karte auf
die aktuelle Reflektorposition und zeigt mindestens etwa 1 × 1 m Umgebung.

## 6. Bedien- und Prozessabläufe

### 6.1 Empfohlener Gesamtprozess

1. Anlage mechanisch und elektrisch prüfen.
2. Lasertracker und SpatialAnalyzer vorbereiten.
3. Trackerstandpunkt und Absteckpunkte bereitstellen.
4. Mower Operator starten und aktive Config kontrollieren.
5. System über **System → Initialisieren** verbinden und referenzieren.
6. Transformation durchführen und Qualitätsbewertung prüfen.
7. Transformation übernehmen.
8. Erreichbarkeit und Markierparameter kontrollieren.
9. Punkte markieren.
10. Projekt und Messergebnisse speichern bzw. exportieren.
11. Nach dem Einsatz Logs sichern und Komponenten geordnet trennen.

### 6.2 Systeminitialisierung

Der Initialisierungsdialog führt im Wesentlichen folgende Schritte aus:

1. XYZ-Roboter über den Config-Port verbinden.
2. XYZ-Homing durchführen.
3. Lasertracker-UDP-Empfang starten und auf aktuelle Daten warten.
4. Trackerstandpunkt aus dem konfigurierten Pfad laden.
5. Murata verbinden.
6. Murata-Drift bei ruhendem Wagen bestimmen und übernehmen.
7. Murata-Winkel nullsetzen.
8. Transformation durchführen.
9. GYEMS verbinden.
10. ARN-Referenz setzen.
11. Reflektornachführung aktivieren.

Kann der Trackerstandpunkt nicht geladen werden, wird die Initialisierung mit
einer Warnung fortgesetzt. ARN-Referenz und ARN-Aktivierung werden in diesem
Fall übersprungen, weil keine sichere Sollrichtung zum Tracker berechnet werden
kann. Die Software verwendet dafür nicht ersatzweise den Ursprung `(0, 0, 0)`.

#### Verbindungsvalidierung

Ein erfolgreich geöffneter COM- oder UDP-Port gilt nicht automatisch als
gültige Komponentenverbindung. Mower II prüft jede Komponente anhand ihres
Protokolls:

| Komponente | Freigabekriterium | Fehlerverhalten |
| --- | --- | --- |
| Tracker | UDP-Empfänger startet und während der Initialisierung liegen aktuelle, parsebare Trackerkoordinaten vor | Initialisierung endet nach Timeout am Tracker-Schritt |
| XYZ / SKR 3 | Die Steuerung beantwortet `M114` mit einer parsebaren XYZ-Position | Port wird geschlossen; XYZ bleibt nicht verbunden |
| Murata SCH16T | Arduino beantwortet `ID?` mit `#DEVICE_ID=MOWER_MURATA_SCH16T_K01;PROTOCOL=1`; anschließend folgen mindestens drei zeitlich fortlaufende Messdatensätze | Port wird geschlossen; Murata bleibt nicht verbunden |
| GYEMS | Modell- und Statusabfrage liefern gültige RS485-Rahmen mit passendem Befehl, konfigurierter Motor-ID sowie korrekten Header- und Datenprüfsummen | Port wird geschlossen; GYEMS bleibt nicht verbunden |

Die Murata-Kennung wird nur auf Anfrage ausgegeben. Der bestehende Datenstrom
`time_us;gyro_z_dps;yaw_raw_deg` bleibt dadurch für andere Programme
unverändert. Fehler erscheinen im Log und Komponentenstatus sowie beim
manuellen Verbinden beziehungsweise im Initialisierungsdialog.

### 6.3 Transformationsworkflow

Vor der Transformation gelten mindestens folgende Voraussetzungen:

- XYZ verbunden und gehomt,
- Tracker-UDP aktiv,
- aktuelle Trackerdaten vorhanden,
- XYZ nicht durch einen anderen Auftrag belegt.

Ist `home_z_before_transformation` aktiv, wird die Z-Achse unmittelbar vor der
Transformation neu referenziert und anschließend auf `z_travel_mm` gefahren.
Schlägt dieses Homing fehl oder läuft es in einen Timeout, wird die
Transformation nicht gestartet.

Der Workflow erzeugt die Kalibrierpunkte aus den konfigurierten Basispunkten
und einem Zufallsradius. Jeder Punkt wird vor dem Anfahren gegen den zulässigen
XY-Arbeitsraum geprüft. Am angefahrenen Roboterpunkt wird eine stabile
Trackerposition aufgenommen.

Der vollständige Transformationsablauf ist:

1. Optional wird Z neu referenziert und anschließend `Z_TRAVEL` angefahren.
2. Aus jedem konfigurierten Basispunkt wird innerhalb des Zufallsradius eine
   erreichbare XY-Zielposition erzeugt.
3. Der XYZ-Roboter fährt die Zielposition an und verifiziert die tatsächliche
   X-/Y-Position innerhalb der konfigurierten Toleranz.
4. Nach der Beruhigungszeit wird mit der zentralen Stable-Point-Routine die
   Position des oberen Reflektors im LT-System aufgenommen. Verwendet wird der
   Mittelwert des stabilen Fensters.
5. Aus den zusammengehörigen Roboter- und Reflektorpositionen wird eine
   Helmert-3D-Transformation berechnet und anhand von RMS, maximaler
   Restklaffung und gegebenenfalls Maßstab bewertet.
6. Der kalibrierte Vektor `marker_to_reflector_robot` wird mit der Rotation der
   Trafo ins LT-System übertragen. Aus den Reflektorpunkten wird die
   Reflektorebene bestimmt; durch Verschiebung um den negativen Offset entsteht
   die Markierebene.
7. Das Ergebnis bleibt vorläufig, bis **Trafo übernehmen** gewählt wird. Erst
   dann darf es für Absteckungen verwendet werden.

Standardmäßig werden fünf Punkte verwendet. Sind einzelne Messungen nicht
verwendbar, kann mit mindestens vier Punkten gerechnet werden. Bei einem
möglichen Ausreißer werden zulässige Vierpunktkombinationen bewertet und die
beste gültige Lösung ausgewählt. Das Ergebnis wird zunächst nur vorläufig
angezeigt. Erst **Trafo übernehmen** macht es für Markieraufträge gültig.

### 6.4 Punktmarkierung

Eine reguläre Markierung ist nur möglich, wenn:

- XYZ verbunden und gehomt ist,
- eine gültige Transformation vorliegt,
- mindestens ein Punkt geladen ist.

Wird eine Absteckung ohne gültige Transformation gestartet, bietet der
Hinweisdialog direkt die Optionen **Transformation durchführen** und
**Abbrechen** an. Über die erste Option wird der Transformationsworkflow
geöffnet; die Markierung muss nach erfolgreicher Übernahme erneut gestartet
werden.

Der Sollpunkt wird aus dem LT-/Projektkoordinatensystem in das lokale
Roboterkoordinatensystem transformiert. Nur Punkte innerhalb des erreichbaren
Arbeitsraums werden freigegeben.

Die geometrische Umrechnung und der Absteckablauf erfolgen in diesen Schritten:

1. Für die X-/Y-Koordinate des Projektpunkts wird die zugehörige Z-Koordinate
   auf der während der Trafo bestimmten Markierebene berechnet.
2. Durch Addition von `marker_to_reflector_lt` entsteht der erforderliche
   Reflektor-Sollpunkt im LT-System.
3. Die inverse Transformation überführt diesen Reflektor-Sollpunkt in die
   lokale Roboterposition. Vor der Freigabe wird der XY-Arbeitsraum geprüft.
4. Optional wird Z vor dem Auftrag neu referenziert. Der Roboter fährt auf
   `Z_TRAVEL` zur Zielposition.
5. Die Markierungsform wird mit `Z_MARK` für den Kontakt und `Z_CLEAR` zwischen
   getrennten Linienzügen ausgeführt. Danach fährt der Stift auf `Z_TRAVEL`.
   Vor dem nächsten Schritt wartet die Software mit der Firmware-Barriere
   `M400`, bis diese gesamte Bewegungsfolge physisch beendet ist.
6. Bei aktiver Kontrollmessung wird `Z_TRAVEL` verifiziert und auf dieser Höhe
   ausschließlich in XY nochmals exakt die Punktmitte angefahren.
7. Auf `Z_TRAVEL` wird der obere Reflektor mit der zentralen
   Stable-Point-Routine gemessen. Vom gemessenen Reflektorpunkt wird
   `marker_to_reflector_lt` abgezogen; das Ergebnis ist die geschätzte reale
   Position der gesetzten Markierung.
8. Diese Position wird mit dem Projektpunkt verglichen und mit dX, dY, dZ,
   d2D und d3D gespeichert. Bei einem reinen Messfehler bleibt der Punkt als
   markiert erhalten und der Ablauf fährt mit dem nächsten Punkt fort.

Der Markierablauf verwendet drei Z-Höhen:

| Parameter | Bedeutung |
| --- | --- |
| `z_mark_mm` | Stift in Markierkontakt |
| `z_clear_mm` | Kurze Abhebehöhe zwischen Teilstrichen einer Markierung |
| `z_travel_mm` | Sichere Höhe für längere XY-Bewegungen |

Nach dem Übernehmen der aktuellen Z-Position als neue Markierhöhe fährt die
Z-Achse automatisch auf die im Dialog angezeigte Höhe `z_travel_mm`.

Ist `home_z_before_each_marking` aktiv, wird Z vor jedem einzelnen
Markierauftrag neu referenziert. So können sich mögliche Schrittverluste nicht
von einer Markierung auf die nächste übertragen.

Optional kann nach einer Markierung erneut der Reflektor gemessen werden. Die
Projektdatei kann dazu Messposition, Abweichungen, Gültigkeit, Warnungen und die
Anzahl der Messversuche speichern. Jeder automatische Messversuch wartet
höchstens `tracker.capture_timeout_s` auf einen stabilen Trackerwert;
standardmäßig sind dies 10 Sekunden.

Der Bewegungsablauf der Kontrollmessung ist fest vorgegeben: Die Markierung
endet auf `Z_TRAVEL`; diese Höhe wird nochmals verifiziert. Anschließend fährt
der Roboter ausschließlich in XY auf die Punktmitte. Die
Stable-Point-Aufnahme erfolgt dort direkt auf `Z_TRAVEL`; für die
Kontrollmessung wird nicht auf `Z_CLEAR` oder `Z_MARK` abgesenkt. Nach
erfolgreicher Messung oder Timeout bleibt beziehungsweise fährt Z auf
`Z_TRAVEL`.

Die Kontrollmessung verwendet dieselbe zentrale Stable-Point-Routine wie die
Transformationspunkte: Nach der konfigurierten Beruhigungszeit werden drei
neue Werte verlangt, deren größte gegenseitige 3D-Streuung höchstens 0,1 mm
beträgt. Gespeichert wird der arithmetische Mittelwert des stabilen Fensters.
Auch der Timeout stammt für beide Abläufe aus `tracker.capture_timeout_s`.

Die Tabelle **Markierbare Punkte** zeigt Markier- und Messstatus getrennt an.
Der Messstatus unterscheidet zwischen `gemessen`, `gemessen (prüfen)`,
`nicht gemessen` und `Messung fehlgeschlagen`. Dadurch sind bereits markierte,
aber noch nicht erfolgreich kontrollgemessene Punkte vor einem erneuten
Markierauftrag erkennbar.

Nach einem Absteckauftrag zeigt der Dialog für jeden bearbeiteten Punkt an, ob
er markiert und gemessen, nur markiert oder nicht bearbeitet werden konnte.
Schlägt ausschließlich die Kontrollmessung fehl, bleibt der Punkt als markiert
gespeichert und der Auftrag wird mit den weiteren Punkten fortgesetzt.

Bereits markierte Punkte können im Absteckdialog jederzeit erneut ausgewählt
werden. Vor dem erneuten Markieren muss bestätigt werden, dass vorhandene
automatische Kontrollmesswerte des Punkts ersetzt werden.

Mit **Absteckposition anzeigen** kann genau ein erreichbarer Punkt vorab
angefahren werden. Der Roboter fährt in sicherer Höhe zur XY-Position und senkt
den Stift dort ohne Markierungsform oder Beschriftung auf `Z_CLEAR`. Nach der
Sichtprüfung stehen **Abbrechen**, **Markierung durchführen** und **Nur Punkt
markieren** zur Verfügung. Abbrechen hebt den Stift ohne Markierung auf
`Z_TRAVEL`. Die geplante Markierung verwendet Form, Beschriftung und optionale
Kontrollmessung des Absteckdialogs. **Nur Punkt markieren** fährt einmal auf
`Z_MARK` und anschließend auf `Z_TRAVEL`, ohne eine Form oder Beschriftung zu
zeichnen.

Die zuletzt im Absteckdialog gewählte Beschriftungsart (`Keine`,
`Punktnummer` oder `Bemerkung`) wird in der Config gespeichert und beim
nächsten Öffnen des Dialogs wiederhergestellt.

Die Markierbarkeit wird dreistufig geprüft:

1. Während der Wagenbewegung wird aus aktueller Trackerposition,
   Roboterposition und Murata-Orientierung fortlaufend eine konservative
   Live-Schätzung berechnet. Dabei muss ein die vollständige Markierungsform
   umschließender Radius innerhalb des geschätzten Arbeitsraums liegen. Diese
   Punkte werden nur als **voraussichtlich erreichbar** geführt.
2. Nach einer gültigen Transformation werden Punkt und vollständige
   Markierungsform mit Form, Größe und Winkel in Roboterkoordinaten gegen den
   konfigurierten XY-Arbeitsraum geprüft. Nur solche Punkte erscheinen im
   Absteckdialog als markierbar.
3. Unmittelbar vor jedem einzelnen Markierbefehl wird die Geometrie erneut
   geprüft und zusätzlich die tatsächlich gewählte Beschriftung berücksichtigt.
   Passt nur der Text nicht, kann die Bedienperson **Ohne Text markieren** oder
   **Markierung überspringen** wählen. Ein nicht vollständig passendes Symbol
   wird ohne Bewegung übersprungen. Die Prüfung im Roboter-Treiber bleibt als
   letzte Sicherheitsebene erhalten.

### 6.5 Testmarkierung

Über **System → Testmarkierung** kann unabhängig von einer Punktliste eine
Markierung an der aktuell gelesenen XYZ-Position ausgeführt werden. Form sowie
optionaler Text und Textgröße sind im Dialog einstellbar. Die Funktion setzt
eine verbundene und gehomte XYZ-Achse voraus.

Die Markierungsgröße kann für jeden Test frei zwischen 1 und 200 mm eingestellt
werden. **Als Standard speichern** übernimmt die aktuell gewählte
Markierungsart, Markierungsgröße und Textgröße in die aktive
`mower_config.json` und aktualisiert die laufende Config. Der optionale Text
dient ausschließlich zur einmaligen Sichtprüfung und wird nicht gespeichert.
Nach jeder Testmarkierung fährt der Worker den Stift auf `Z_TRAVEL`; dies gilt
zentral für alle Markierungsarten und auch dann, wenn die eigentliche
Markiergeometrie mit einem Fehler abbricht.

Beim regulären Markieren wird keine unnötige Zwischenfahrt zur Punktmitte
ausgeführt. Von `Z_TRAVEL` fährt XY direkt zum Startpunkt des ersten Strichs;
die Form und eine optionale Beschriftung werden mit `Z_MARK` und `Z_CLEAR`
gezeichnet. Erst für die anschließende Kontrollmessung wird die Punktmitte auf
`Z_TRAVEL` angefahren.

Die bei der Absteckung ausgeführte Markierungsform entspricht dem aktuell in
der Config gespeicherten Standard aus der Testmarkierung. Eine ältere oder aus
einer Punktdatei geladene Markierungskennziffer überschreibt diesen aktuellen
Standard nicht.

### 6.5.1 Temporäre Untersuchungsmarkierungen

Der vorübergehende Menüpunkt **Untersuchungen → Punkte markieren...** erzeugt
eine eingegebene Anzahl zufälliger lokaler XY-Punkte. Jeder Punkt wird vorab so
gewählt und geometrisch geprüft, dass die aktuell konfigurierte Markierungsform
mit Größe und Winkel vollständig im XYZ-Arbeitsraum liegt. Die Ausführung nutzt
denselben `mark_point`-Workerbefehl wie die reguläre Absteckung und damit auch
die konfigurierten Höhen, das optionale Z-Homing sowie die Abschlussfahrt auf
`Z_TRAVEL`. Beschriftung, Projektpunkte, Transformation und Kontrollmessung
werden für diese Untersuchung bewusst nicht verwendet. Die Funktion ist als
temporäre Untersuchungsunterstützung vorgesehen und wird später wieder entfernt.

Nach einer Absteckung zeigt der Dialog eine kompakte Abschlussmeldung. Bei
vollständig erfolgreichen Kontrollmessungen werden die Punktnamen gemeinsam
als „abgesteckt und gemessen“ bestätigt. Gemischte Ergebnisse bleiben je Punkt
sichtbar, damit Messfehler oder übersprungene Punkte nicht als Erfolg gemeldet
werden. Der einzige Dialogbutton **OK** ist vorausgewählt und kann mit Enter
bestätigt werden.

### 6.6 Marker-/Reflektoroffset-Kalibrierung

Die Kalibrierung bestimmt den geometrischen Vektor zwischen Stiftspitze und
Reflektor. Der Roboter zeichnet feste Kalibrierpunkte und der Lasertracker
misst den oberen Reflektor. Danach werden die realen Markierungen manuell mit
dem Reflektor gemessen. Aus beiden Messreihen wird
`marker_to_reflector_robot` berechnet.

Der Kalibrierablauf ist:

1. XYZ muss verbunden und vollständig referenziert sein; der Trackerempfang
   muss laufen.
2. Der Roboter fährt fünf fest definierte Kalibrierpositionen im lokalen
   Koordinatensystem an.
3. An jeder Position zeichnet er eine beschriftete Markierung mit den in der
   Testmarkierung gespeicherten Standardparametern für Form, Markierungsgröße
   und Textgröße. Die Markierbewegung verwendet `Z_MARK`,
   `Z_CLEAR` und endet auf `Z_TRAVEL`.
4. Danach fährt der Roboter nochmals auf die definierte lokale
   Kalibrierposition und der obere Reflektor wird per Stable Point im LT-System
   gemessen. So entsteht je Punkt das Paar `robot_marker`/`reflector_lt`.
5. Nach allen fünf Punkten fährt der Roboter auf eine sichere Parkposition,
   damit der Wagen aus dem Messbereich bewegt werden kann.
6. Noch vor der manuellen Messung wird aus `robot_marker` und `reflector_lt`
   eine vorläufige Helmert-3D-Trafo berechnet. Der Vorbereitungsdialog zeigt
   RMS, maximale Restklaffung, Maßstab und die Restklaffung jedes Punkts.
   Der Bediener kann abbrechen, die fünf Reflektormessungen ohne erneutes
   Zeichnen der Markierungen wiederholen oder mit der manuellen Messung
   fortfahren. **Weiter** ist mit Enter erreichbar.
7. Die real gezeichneten Bodenmarkierungen werden nacheinander manuell mit
   CCR/Nest gemessen. Vom gemessenen CCR-Zentrum wird der konfigurierte
   CCR-Radius in LT-Z abgezogen; daraus entsteht `marker_lt`.
8. Aus `robot_marker` und `reflector_lt` wird die Helmert-3D-Trafo
   bestimmt. Für jeden Punkt wird anschließend
   `reflector_lt - marker_lt` nur mit Rotation und Maßstab zurück ins
   Robotersystem transformiert; eine Translation wird bei diesem Vektor nicht
   angewendet.
9. Mittelwert, Standardabweichungen, RMS und maximale Abweichung der
   Einzeloffsets ergeben den neuen `marker_to_reflector_robot`.
10. Erst **Kalibrierung übernehmen** speichert den neuen Vektor in der Config.

Eine übernommene Kalibrierung wird in der Config gespeichert; Ergebnisdateien
liegen unter `data/kalibrierung/marker_offset/`.

Die Detailhistorie unter `data/kalibrierung/historie/` enthält in JSON und TXT
für alle fünf Punkte die Roboterposition, die Messung des oberen Reflektors,
die manuelle Markierungsmessung, den daraus berechneten Einzelvektor sowie
dessen Abweichungsvektor und Abstand zum Mittelwert. Der übernommene
arithmetische Mittelwert wird zusätzlich ausdrücklich ausgewiesen. Derzeit
findet keine automatische Ausreißeraussortierung statt: Alle fünf Vektoren
werden gleichgewichtet verwendet; RMS, Maximum, Standardabweichungen und die
Punktabweichungen dienen zur Beurteilung durch den Bediener.

### 6.7 Markierhöhen-Kalibrierung

Die Markierhöhen-Kalibrierung unterstützt die Festlegung einer geeigneten
Kontakt- und Sicherheitshöhe der Z-Achse.

> **TODO – Verfahrensanweisung:** Verwendeten Stifttyp, Einstellfolge,
> Anpresskriterium, zulässige Höhentoleranz und Prüfmarkierung beschreiben.

### 6.8 Reflektornachführung (ARN)

Die ARN berechnet aus Trackerstandpunkt, aktueller Reflektorposition,
Wagenorientierung und mechanischer Referenz die erforderliche relative
Reflektordrehung. Der Winkelfehler wird proportional in eine
Motorgeschwindigkeit umgesetzt:

```text
speed_cmd_deg_s = kp × error_deg
```

Das Ergebnis wird durch Totband, Maximalgeschwindigkeit, Befehlsintervall und
Vorzeichen begrenzt. Fehlen Trackerstandpunkt, aktuelle Messung, Muratawert,
Referenz oder GYEMS-Verbindung, darf die ARN nicht aktiv regeln. Beim
Deaktivieren wird ein Geschwindigkeitskommando von 0 gesendet.

### 6.9 Manuelle XYZ- und Drehmotorbedienung

Über **XYZ → XYZ bedienen...** können Verbindung, Homing und manuelle Bewegung
gemeinsam bedient werden. Der Dialog darf auch im getrennten Zustand geöffnet
werden und bietet dann das Verbinden über die serielle Portauswahl an. Neben
dem vollständigen Homing können X, Y und Z einzeln referenziert werden. Der
Referenzstatus wird für jede Achse angezeigt. Nach einem Einzelachsen-Homing
wird nur die erfolgreich referenzierte Achse freigegeben: X-Homing aktiviert
X+/X-, Y-Homing aktiviert Y+/Y- und Z-Homing aktiviert Z+/Z-. Kombinierte
absolute XYZ-Fahrten sowie Markier- und Transformationsabläufe bleiben bis zum
vollständigen Homing aller drei Achsen gesperrt. Schlägt ein erneutes Homing
fehl, wird die Freigabe der betroffenen Achse wieder entzogen. Während ein
Auftrag läuft, sind konkurrierende Verbindungs-, Homing- und Fahrbefehle
gesperrt.

Relative X-, Y- und Z-Bewegungen sowie absolute Zielpositionen bleiben im
selben Dialog verfügbar. Das Richtungskreuz entspricht der Bedienansicht: X+
liegt oben, X− unten, Y+ links und Y− rechts. **Auf Mitte** fährt X und Y auf
die geometrische Mitte des in der Config definierten Arbeitsraums und ist nach
erfolgreichem X- und Y-Homing verfügbar; Z wird dabei nicht verändert. Die
aktuelle Position wird dort angezeigt und kann aktualisiert werden; ein
separater Menüpunkt zum Positionslesen ist nicht vorgesehen.

Das Menü **Drehmotor** enthält die regelmäßig benötigten Funktionen zum
Verbinden, Trennen, Anzeigen des Status und Öffnen der GYEMS-Diagnose. Die
Referenzierung erfolgt kontrolliert während der Systeminitialisierung.
Stoppbefehle bleiben Bestandteil der internen Sicherheits- und
Deaktivierungsabläufe, werden jedoch nicht als eigener Menüpunkt angeboten.

## 7. Schnittstellen und Datenformate

### 7.1 Lasertracker / SpatialAnalyzer

Die Trackerdaten werden per UDP empfangen. Der lokale Empfangsport steht in
`tracker.udp_port`. Für eine Punktaufnahme wird höchstens
`tracker.capture_timeout_s` auf geeignete Daten gewartet.

#### Definition eines stabilen Trackerpunkts

Eine Aufnahme gilt erst dann als stabil, wenn mindestens
`tracker.stable_required_count` neue Messwerte vorliegen, diese gemeinsam
gegebenenfalls mindestens `tracker.stable_min_duration_s` abdecken und der
größte räumliche Abstand zwischen zwei Werten höchstens
`tracker.stable_threshold_mm` beträgt. Für die Transformation werden nach dem
Erreichen der XYZ-Position zunächst `tracker.capture_settle_time_s` Sekunden
verworfen. Standardmäßig folgen danach drei neue Werte ohne zusätzliche
Mindestdauer bei maximal 0,1 mm gegenseitiger 3D-Streuung. Als Trafo-Punkt wird
der Mittelwert dieses Fensters übernommen. Anzahl, Zeitspanne und maximale
Streuung werden protokolliert. Erst danach beginnt die Fahrt zum nächsten
Punkt. Der Empfangs- und der Transformations-Thread greifen synchronisiert auf
die Messhistorie zu.

Der aktuelle Standard ist verbindlich wie folgt definiert:

| Schritt/Kriterium | Standard | Bedeutung |
| --- | ---: | --- |
| XYZ-Ziel erreicht | nicht beschäftigt und ±0,05 mm in X/Y | Vorher beginnt keine Trackeraufnahme |
| Beruhigungszeit | 0,5 s | Alle in dieser Zeit eintreffenden Werte werden verworfen |
| Neue Werte im Fenster | 3 | Nur nach Beginn der Aufnahme empfangene UDP-Werte zählen |
| Maximale Streuung | 0,1 mm | Größter 3D-Abstand zwischen zwei beliebigen Fensterwerten |
| Zusätzliche Mindestdauer | 0,0 s | Drei geeignete Werte genügen unabhängig von ihrer Zeitspanne |
| Übernommener Wert | arithmetischer Mittelwert | X, Y und Z werden aus allen Fensterwerten gemittelt |
| Aufnahme-Timeout | 10,0 s | Danach gilt die jeweilige Punktaufnahme als fehlgeschlagen |

Das Trafo-Log dokumentiert für jeden übernommenen Punkt die Anzahl der Werte,
die Zeitspanne des Fensters und dessen maximale 3D-Streuung. Wiederholt
gesendete UDP-Telegramme gelten technisch als neue Werte; die vorgeschaltete
Beruhigungszeit reduziert deshalb das Risiko, unmittelbar nach einer Fahrt
noch ein altes Fenster zu übernehmen. Sie kann wiederholt gesendete, inhaltlich
eingefrorene Koordinaten jedoch nicht sicher erkennen.

> **Pflegehinweis:** Änderungen an der Stable-Point-Definition müssen immer
> gemeinsam in `config/mower_config.py`, `config/mower_config.example.json`,
> den zugehörigen Tests und diesem Abschnitt dokumentiert werden. Die aktive
> Laufzeitkonfiguration kann abweichen und ist vor einer Messung zu prüfen.

#### UDP-Formate und Rohdatentest

Über **Tracker → UDP-Rohdatentest...** kann der unveränderte Inhalt jedes vom
Hauptempfänger gelesenen UDP-Datagramms angezeigt werden. Das Fenster hängt
sich passiv an den bestehenden Empfang an und öffnet deshalb keinen zweiten
Socket auf demselben Port. Angezeigt werden Empfangszeit, Sender-IP und
Senderport, Byteanzahl und der als UTF-8 beziehungsweise ersatzweise Latin-1
dekodierte Text. Die Anzeige kann pausiert und geleert werden. Wird das Fenster
vor dem UDP-Empfang geöffnet, verbindet es sich nach dessen Start automatisch.

Der Parser akzeptiert sowohl das ausführliche SpatialAnalyzer-Watchformat
mit getrennten Pipe-Abschnitten als auch die kompakte CSV-Ausgabe. Beispiele:

```text
...| X, 1851.92, | Y, -1287.62, | Z, -1004.62, | Units: (mm) |
X,1.851920e+003,Y,-1.287617e+003,Z,-1.004617e+003
```

Vorzeichen, Dezimalpunkt und wissenschaftliche Schreibweise werden für alle
drei Achsen unterstützt. Enthält das Telegramm eine `Units:`-Angabe, wird sie
übernommen; beim kompakten Format ohne Einheit wird intern `unknown` gesetzt.

> **TODO – UDP-Protokoll:** Verbindliche SpatialAnalyzer-Konfiguration,
> Sender-IP, Empfänger-IP und verwendeten Measurement Plan ergänzen.

> **TODO – Netzwerk:** Freigegebene Netzwerkkonfiguration einschließlich
> Subnetzmaske, LAN/WLAN-Regeln und Windows-Firewall dokumentieren.

### 7.2 Trackerstandpunkt

Der Trackerstandpunkt wird standardmäßig aus
`data/tracker/tracker_station.txt` geladen. Die Einleselogik akzeptiert drei
numerische Werte, die durch Leerzeichen, Komma, Semikolon oder Tabulator
getrennt sein können.

Beispiel:

```text
1234.567 2345.678 1567.890
```

### 7.3 Murata / Arduino

Der Arduino sendet bei standardmäßig `115200 Baud` eine Zeile je Messsatz:

```text
time_us;gyro_z_dps;yaw_raw_deg
```

| Feld | Bedeutung |
| --- | --- |
| `time_us` | Sensor-/Arduinozeit in Mikrosekunden |
| `gyro_z_dps` | Drehrate um Z in Grad pro Sekunde |
| `yaw_raw_deg` | Roh integrierter Gierwinkel in Grad |

Der Python-Treiber behandelt Zeitstempelüberläufe, Driftkorrektur und einen
Software-Nullpunkt. `direction_sign` erlaubt die Anpassung an die tatsächliche
Einbaurichtung.

> **TODO – Elektronik:** Pinbelegung Murata ↔ Arduino, Spannungsversorgung,
> Pegel, Arduino-Sketch und Firmwarestand dokumentieren bzw. verlinken.

#### Voraussetzungen für den Arduino Nano ESP32

Der aktuell verwendete Murata-Adapter basiert auf einem **Arduino Nano ESP32**.
Auf einem Entwicklungs- oder Service-Rechner müssen dafür installiert sein:

- eine aktuelle Arduino IDE, vorzugsweise Arduino IDE 2.x,
- das zum Arduino Nano ESP32 passende Boardpaket über die Boardverwaltung,
- die vom verwendeten Arduino-Sketch benötigten Bibliotheken,
- die erforderliche USB-/Seriell-Erkennung unter Windows,
- der zum Projekt gehörende und freigegebene Arduino-Sketch.

In der Arduino IDE muss anschließend das Board **Arduino Nano ESP32** ausgewählt
werden. Für Firmware-Upload, Wiederherstellung und Diagnose muss außerdem der
richtige COM-Port bzw. – im Bootloaderfall – das erkannte DFU-/Bootloader-Gerät
verwendet werden.

Für den normalen Betrieb von Mower Operator ist die Arduino IDE nicht
zwingend geöffnet oder aktiv. Entscheidend ist, dass der bereits programmierte
Nano ESP32 von Windows als serielles Gerät erkannt wird und kontinuierlich das
vereinbarte Murata-Datenformat sendet. Die Arduino IDE und das Boardpaket werden
jedoch für die erstmalige Einrichtung, Firmwareänderungen und die Behebung von
Bootloader-/DFU-Problemen benötigt.

> **TODO – Arduino-Abhängigkeiten:** Exakte Version der Arduino IDE, Name und
> Version des Boardpakets, verwendete Sketch-Bibliotheken sowie Speicherort und
> Versionsstand des freigegebenen Sketches ergänzen.

### 7.4 Punktdateien

Mower Operator bietet unter **Datei** zwei Importwege. Der Standardimport ist
für das festgelegte Mower-II-Punktformat vorgesehen. Der zusätzliche
**Freie Import** verarbeitet fremde tabellarische Textformate, ohne dass diese
vorher in das Standardformat umgewandelt werden müssen.

#### Standardimport

Über **Punktdatei importieren** können Text- und CSV-Dateien geladen werden.
Das verwendete Mower-II-Punktformat ist zeilenorientiert. Eine Punktzeile hat
folgenden Aufbau:

```text
Punkt-ID  X  Y  Z  Markierungsart  "optionaler Markierungstext"
```

| Position | Feld | Pflicht | Beschreibung |
| ---: | --- | :---: | --- |
| 1 | Punkt-ID | Ja | Eindeutige Bezeichnung des Punkts, beispielsweise `P_1` |
| 2 | X | Ja | X-Koordinate in Millimetern |
| 3 | Y | Ja | Y-Koordinate in Millimetern |
| 4 | Z | Ja | Z-Koordinate in Millimetern |
| 5 | Markierungsart | Nein* | Numerischer Markierungscode von `1` bis `8` |
| 6 | Markierungstext | Nein | Frei wählbarer Text in doppelten Anführungszeichen |

\* Im empfohlenen Standardformat wird die Markierungsart immer angegeben.
Fehlt sie in einer älteren oder vereinfachten Datei, verwendet das Programm
automatisch `1 = Plus`.

Die Felder werden durch ein oder mehrere Leerzeichen getrennt. Zusätzlich
werden Tabulatoren, Semikolon und alte komma-separierte Formate unterstützt.
Als Dezimaltrennzeichen sind Punkt und Dezimalkomma zulässig. Koordinaten
dürfen positiv oder negativ sein. Durch die Anführungszeichen kann der
optionale Markierungstext auch Leerzeichen enthalten. Ist kein Text gewünscht,
kann das Textfeld entfallen bzw. als leerer Text `""` angegeben werden.

Kommentar- und Headerzeilen können mit `//` oder `#` beginnen und enthalten
keine Punktdaten. Ein Inline-Kommentar nach `//` wird ebenfalls ignoriert,
solange er außerhalb des Textes in Anführungszeichen steht. Ein empfohlener
Dateikopf mit drei Beispielpunkten sieht so aus:

```text
// Mower II Punktimport
// Format: Punkt-ID X Y Z Markierungsart "optionaler Markierungstext"
// XYZ in mm
// Point  X  Y  Z  Markierungsart  Text

P_1  1974.158015  -1189.685819  -1300.659017  2  "123"
P_2  2008.582791  -1002.629107  -1300.664921  2  "123"
P_3  1562.204479   -516.751686  -1300.896005  2  "123"
```

Im Beispiel werden die drei Punkte mit der Markierungsart `2` und dem
zusätzlichen Text `123` importiert. Der Text gehört zur auszuführenden
Markierung und ist nicht mit einem allgemeinen Dateikommentar zu verwechseln.

#### Punkt- und Ergebnisexport

Unter **Datei → Export...** wird die vollständige Punktliste im gleichen,
wieder einlesbaren Standardformat ausgegeben. Jede Datenzeile enthält
Punkt-ID, Sollkoordinaten X/Y/Z, Markierungscode und den Markierungstext in
doppelten Anführungszeichen. Der vorangestellte Kommentarblock nennt
Exportzeitpunkt, Projektdatei, Koordinatensystem, Einheit und Spaltenaufbau.

**Datei → Full Export...** ergänzt diese Grunddaten um den Absteckstatus, den
Messzeitpunkt, die berechneten Istkoordinaten der gesetzten Markierung,
Abweichungen dX/dY/dZ sowie d2D/d3D, Gültigkeit und Anzahl der Messversuche und
einen möglichen Warnhinweis. Es werden stets alle Projektpunkte ausgegeben;
nicht durchgeführte oder fehlgeschlagene Arbeitsschritte sind am Status und an
leeren Messfeldern erkennbar. Koordinaten und Abweichungen werden in
Millimetern ausgegeben.

Die Kennziffer wird in `App/stakeout_point.py` auf die in
`XYZ_Robot/marker_shapes.py` definierten Markierungsformen abgebildet:

| Code | Interner Name | Markierungsform |
| ---: | --- | --- |
| `1` | `plus` | Pluszeichen aus einer horizontalen und einer vertikalen Linie |
| `2` | `cross` | Diagonales Kreuz bzw. X |
| `3` | `circle_point` | Kreis mit Mittelpunkt |
| `4` | `plus_circle` | Pluszeichen mit umschließendem Kreis |
| `5` | `plus_double_circle` | Pluszeichen mit zwei konzentrischen Kreisen |
| `6` | `plus_open_point` | Unterbrochenes Plus mit freier Mitte und Mittelpunkt |
| `7` | `cross_open_point` | Unterbrochenes X mit freier Mitte und Mittelpunkt |
| `8` | `square_point` | Quadrat mit Mittelpunkt |

Die Grundgeometrien und Kreisradien werden zentral in
`XYZ_Robot/marker_shapes.py` gepflegt. Ein einzelner Geometriepunkt wird als
echter Punkt ausgeführt: Der Stift wird an dieser Position abgesenkt und ohne
eine XY-Bewegung wieder angehoben. Bei `circle_point` ersetzt dieser Punkt den
früher verwendeten kurzen Mittelstrich. Der Doppelkreis verwendet Radien von
30 % und 40 % der konfigurierten Markergröße. Beim unterbrochenen Plus beginnt
jeder Arm 8 % der Markergröße vom Mittelpunkt entfernt.
Das unterbrochene X verwendet denselben Abstand entlang seiner Diagonalen.
Das Quadrat wird als geschlossener Linienzug mit einem einzelnen Mittelpunkt
ausgeführt.

#### Freier Import

Über **Datei → Freier Import...** wird zunächst eine beliebige tabellarische
Textdatei ausgewählt. Unterstützt werden insbesondere `*.txt`, `*.csv`,
`*.dat` und `*.xyz`; über **Alle Dateien** können auch andere Dateiendungen
geöffnet werden. Der Dialog führt keine Koordinatentransformation durch,
sondern übernimmt die eingelesenen X-, Y- und Z-Werte unverändert als
Projektkoordinaten.

Im Dialog können folgende Eigenschaften eingestellt werden:

- Trennzeichen: Leerraum, Semikolon, Komma, Tabulator oder ein frei gewähltes
  einzelnes Zeichen,
- Dezimalzeichen: Punkt oder Komma,
- Anzahl der am Dateianfang zu überspringenden Kopfzeilen,
- freie Zuordnung der Dateispalten zu X, Y und Z,
- Punkt-ID aus einer vorhandenen Spalte oder automatische Bildung aus Präfix,
  Startwert und laufender Nummer, beispielsweise `P1`, `P2`, `P3`,
- feste Markierungsart für alle Punkte oder Markierungscode aus einer Spalte,
- fester Kommentartext für alle Punkte oder Kommentar aus einer Spalte.

Mindestens X, Y und Z müssen unterschiedlichen Spalten zugeordnet sein. Eine
ID-Spalte ist nicht erforderlich. Wird keine ID-Spalte gewählt, erzeugt das
Programm eindeutige laufende IDs. Doppelte IDs, unzulässige Markierungscodes,
ungültige Zahlen, fehlende Spalten sowie die gleiche Zuordnung einer Spalte zu
mehreren Feldern werden vor dem Import gemeldet.

Der obere Vorschaubereich zeigt die geladene Quelldatei unverändert mit
Zeilennummern. Der untere Vorschaubereich zeigt live die daraus entstehenden
Mower-II-Punkte mit ID, X, Y, Z, Markierung und Kommentar. Erst mit
**Punkte importieren** wird die aktive Punktliste ersetzt. Wie beim
Standardimport bleibt eine bereits gültige Transformation unverändert, weil
nur die Punktliste und nicht die physische Wagengeometrie geändert wird.

Die Implementierung ist aufgeteilt in:

- `App/dialogs/free_point_import_dialog.py` für Bedienung und beide Vorschauen,
- `App/services/flexible_point_import.py` für Parsing, Validierung und Erzeugung
  der `StakeoutPoint`-Objekte.

### 7.5 Projektdateien

Mower-Projekte werden bevorzugt als `*.mower.json` gespeichert. Sie enthalten:

- Formatkennung und Versionsnummer,
- Speicherzeitpunkt,
- Absteckpunkte und Bearbeitungsstatus,
- gegebenenfalls Nachmessungen und Abweichungen,
- einen Snapshot relevanter Einstellungen,
- ausgewählte Systemstatusinformationen.

Eine beim Speichern vorhandene Transformation wird nach dem erneuten Laden
nicht automatisch als gültig übernommen. Die Transformation muss für die
aktuelle physische Wagenlage neu bestimmt werden.

### 7.6 Automatische Sitzungswiederherstellung

Zusätzlich zum manuellen Projektspeichern führt Mower Operator einen
fortlaufenden Autosave der aktiven Abstecksitzung. Gespeichert wird nach
relevanten Änderungen sowie unmittelbar vor und nach jeder Markierung. Die
Dateien liegen unter:

```text
data/projekte/autosave/
├── aktive_sitzung.mower.autosave.json
└── aktive_sitzung.mower.autosave.bak.json
```

Die Hauptdatei wird zunächst vollständig als temporäre Datei geschrieben und
anschließend atomar ersetzt. Die vorherige Version bleibt als Backup erhalten.
Vor einem Roboterauftrag erhält der betreffende Punkt den Zustand
`in_progress`. Nach der bestätigten Roboterbewegung werden physischer
Markierabschluss, optionale Kontrollmessung und vollständiger Abschluss
getrennt gespeichert.

Nach einem Programmabsturz bietet ein Startdialog das Wiederherstellen oder
Verwerfen der Sitzung an. Eine beim Absturz laufende Markierung wird als
**Status unklar** gekennzeichnet und muss vor einer Wiederholung vor Ort
kontrolliert werden. Hardwarezustände, Homing und Transformation werden nicht
als gültig wiederhergestellt; sie müssen erneut hergestellt bzw. durchgeführt
werden.

## 8. Konfiguration

### 8.1 Speicherort und Bearbeitung

Im Python-/PyCharm-Betrieb wird folgende Datei verwendet:

```text
data/config/mower_config.json
```

Dies ist die einzige vom laufenden Programm gelesene und geschriebene
Konfigurationsdatei. `config/mower_config.example.json` ist ausschließlich
eine versionierte Vorlage für den ersten Start, wenn noch keine Laufzeit-Config
existiert. Änderungen an der Vorlage beeinflussen eine bestehende
Laufzeit-Config nicht.

In einer gebauten Anwendung liegt die aktive Datei neben der EXE:

```text
MowerOperator/data/config/mower_config.json
```

`config/mower_config.py` definiert Datenmodell, Standardwerte, Migration und
Validierung. Für den normalen Betrieb wird ausschließlich die aktive Datei
unter `data/config/` bearbeitet.
Relative Pfade werden gegen den Projekt- bzw. EXE-Ordner aufgelöst.

Über **System → Config neu laden** kann die JSON-Datei während des Betriebs neu
eingelesen werden. Die Datei wird vollständig geladen und validiert, bevor die
aktive Konfiguration ersetzt wird. Bei einer ungültigen JSON-Datei bleibt die
bisherige Config unverändert aktiv.

Ein erfolgreicher Reload invalidiert aus Sicherheitsgründen eine bestehende
Transformation und deaktiviert eine aktive Reflektornachführung. Geänderte
COM-Port-, Baudraten- oder UDP-Einstellungen werden für bereits geöffnete
Verbindungen erst nach dem Trennen und erneuten Verbinden wirksam.

### 8.2 Konfigurationsbereiche

| Abschnitt | Wichtige Felder | Bedeutung |
| --- | --- | --- |
| `xyz` | `port`, `baudrate`, `feedrate_z` | Serielle Verbindung und separate Geschwindigkeit reiner Z-Fahrten |
|  | `x_min/max`, `y_min/max`, `z_min/max` | Zulässiger Arbeitsraum |
|  | `default_feedrate`, `fast_feedrate` | Fahrgeschwindigkeiten |
|  | `tolerance_mm` | Positionstoleranz |
|  | `home_z_before_transformation` | Z vor jeder Transformation homen |
|  | `home_z_before_each_marking` | Z vor jeder Markierung homen |
| `tracker` | `udp_port` | Lokaler UDP-Port |
|  | `capture_timeout_s` | Globaler Timeout jeder Stable-Point-Aufnahme; Standard 10 s |
|  | `capture_settle_time_s` | Verwerfungs-/Beruhigungszeit vor einer Stable-Point-Aufnahme |
|  | `stable_threshold_mm` | Maximale räumliche Streuung eines stabilen Fensters |
|  | `stable_required_count` | Mindestanzahl neuer Werte pro Aufnahme |
|  | `stable_min_duration_s` | Mindestdauer des stabilen Messfensters |
|  | `ccr_radius_mm` | Radius des verwendeten Reflektors |
| `murata` | `port`, `baudrate` | Serielle Verbindung |
|  | `default_drift_seconds` | Dauer der Driftbestimmung |
|  | `direction_sign` | Vorzeichenkorrektur der Einbaurichtung |
| `gyems` | `port`, `baudrate`, `motor_id` | Motorverbindung und Adressierung |
| `arn` | `kp` | Proportionalverstärkung |
|  | `max_speed_deg_s` | Begrenzung der Motorgeschwindigkeit |
|  | `deadband_deg` | Totband gegen Pendeln |
|  | `command_interval_ms` | Mindestabstand der Motorbefehle |
|  | `direction_sign` | Drehrichtung der Mechanik |
| `marker` | `shape`, `size_mm`, `text_height_mm`, `angle_deg`, `label_mode` | Form, Marker- und Textgröße, Geometrie und zuletzt verwendete Beschriftungsart |
|  | `align_to_tracker_axes` | Markierung am LT-System ausrichten |
|  | `measure_after_marking` | Automatische Nachmessung |
|  | `z_mark_mm`, `z_clear_mm`, `z_travel_mm` | Markier- und Sicherheitshöhen |
| `transformation` | `marker_to_reflector_robot` | Kalibrierter mechanischer Offset |
|  | `gyro_invalid_threshold_deg` | Maximal zulässige Winkeländerung |
|  | Qualitätsfelder | Grenzwerte für RMS und Maximalrestklaffung |
|  | `calibration_points` | Lokale Transformationspunkte |
|  | `calibration_random_radius_mm` | Zufällige Variation der Punkte |
|  | `minimum_required_measurements` | Mindestanzahl gültiger Messungen |
|  | `allow_scale`, `max_scale_deviation` | Maßstabsschätzung und Plausibilitätsgrenze |
| `paths` | Tracker-, Log-, Projekt- und Messpfade | Externe Datenablage |

Der standardmäßig freigegebene Software-Arbeitsraum beträgt X=0…500 mm,
Y=0…450 mm und Z=150…200 mm. Diese Config-Grenzen sind für
Erreichbarkeitsprüfung, Arbeitsraummitte und sämtliche Fahrfreigaben
maßgeblich. Die Marlin-Firmware besitzt mit Y=0…500 mm eine größere technische
Grenze; Mower II nutzt bewusst nur den freigegebenen Bereich bis Y=450 mm.

### 8.3 JSON-Hinweise

- Boolesche Werte werden als `true` und `false` geschrieben.
- Textwerte müssen in doppelten Anführungszeichen stehen.
- Zwischen Einträgen ist ein Komma erforderlich.
- Hinter dem letzten Eintrag eines Objekts steht kein Komma.
- COM-Ports und andere maschinenspezifische Werte können je Rechner abweichen.
- Vor größeren Änderungen sollte die Config gesichert werden.

## 9. Transformationsqualität und Freigabe

Die Qualität wird anhand der Restklaffungen der verwendeten Messpunkte
bewertet:

- **RMS:** mittlere Gesamtgröße der Restklaffungen,
- **Max:** größte Restklaffung eines einzelnen verwendeten Punktes.

Für jede Stufe müssen beide Grenzwerte eingehalten werden:

| Bewertung | RMS | Maximalrestklaffung | Technische Freigabe |
| --- | ---: | ---: | --- |
| **SEHR GUT** | ≤ 0,05 mm | ≤ 0,10 mm | Ja |
| **GUT** | ≤ 0,10 mm | ≤ 0,20 mm | Ja |
| **OK** | ≤ 0,25 mm | ≤ 0,50 mm | Ja |
| **PRÜFEN** | mindestens ein OK-Grenzwert überschritten | mindestens ein OK-Grenzwert überschritten | Nein |

Die Tabelle zeigt die gegenwärtigen Standardwerte. Maßgeblich ist immer die
aktive JSON-Config. Die Transformation wird nur freigegeben, wenn mindestens
die Stufe **OK** erreicht wird.

Bei aktivierter Maßstabsschätzung gilt zusätzlich:

```text
|Maßstab - 1,0| ≤ max_scale_deviation
```

Mit `max_scale_deviation = 0.0005` beträgt die maximal zulässige Abweichung
`0,05 %`. Eine Überschreitung ergibt **PRÜFEN (MASSSTAB)**.

Nach einer übernommenen Transformation überwacht der Murata die
Orientierungsänderung. Überschreitet der Betrag der Änderung
`gyro_invalid_threshold_deg` – standardmäßig `0,03°` –, wird die Transformation
ungültig. Vor weiteren Markierungen muss neu transformiert werden.

## 10. Sicherheits- und Fehlerverhalten

### 10.1 Softwareseitige Schutzmaßnahmen

- Markieren nur mit verbundener und gehomter XYZ-Achse.
- Reguläres Markieren nur mit gültiger Transformation.
- Arbeitsraumprüfung vor Transformations- und Markierfahrten.
- Abbruch der Transformation bei fehlenden Mindestmessungen.
- Maßstabs- und Qualitätsprüfung vor Freigabe.
- Invalidierung der Transformation bei zu großer Murata-Winkeländerung.
- Optionales Z-Homing vor Transformation und jeder Markierung.
- Keine ARN-Aktivierung ohne Trackerstandpunkt und mechanische Referenz.
- GYEMS-Stoppkommando beim Deaktivieren der ARN.
- Timeouts und verständliche Fehlermeldungen bei Hardwareabläufen.
- Protokollierung relevanter Zustände und Fehler.

### 10.2 Verantwortung der Bedienperson

- Bewegungsraum vor Homing und Fahrbewegungen freihalten.
- Sichere Stift-, Reflektor- und Kabelbefestigung prüfen.
- Mechanische Endschalter und Not-Halt vor dem Einsatz testen.
- Murata während der Driftbestimmung nicht bewegen.
- Tracker-Linie freihalten und Reflektorsicht kontrollieren.
- Markierhöhe nach Stiftwechsel oder mechanischen Änderungen neu prüfen.
- Bei ungewöhnlichen Geräuschen, Kollision, Datenverlust oder unplausiblen
  Werten den Betrieb sofort stoppen.

> **TODO – Sicherheitskonzept:** Gefährdungsbeurteilung, Not-Halt-Konzept,
> elektrische Absicherung, zulässige Bedienpersonen und Freigabeprozess
> dokumentieren.

## 11. Datenablage

Die Anwendung trennt technische Programmdateien von veränderlichen Nutzdaten:

```text
MowerOperator/
├── MowerOperator.exe
└── data/
    ├── config/
    │   └── mower_config.json
    ├── tracker/
    │   └── tracker_station.txt
    ├── punktdateien/       # importierte Absteckpunktdateien
    ├── export/             # Export und Full Export
    ├── kalibrierung/
    │   ├── kalibrierhistorie.csv  # zentrale, tabellarische Kalibrierhistorie
    │   ├── kalibrierhistorie.txt  # zentrale, menschenlesbare Kalibrierhistorie
    │   ├── marker_offset/  # detaillierte Arbeitsprotokolle (CSV/TXT)
    │   └── historie/       # übernommene Kalibrierungen (JSON/TXT)
    ├── projekte/
    │   └── autosave/
    └── logs/
```

Die Anwendung wird als portable Einzeldatei gebaut. Der Ordner `data` muss bei
Sicherung, Rechnerwechsel und Programmaktualisierung erhalten bleiben.

Jede übernommene Marker-/Reflektorkalibrierung wird als eine neue Zeile in
`data/kalibrierung/kalibrierhistorie.csv` und in die menschenlesbare
`data/kalibrierung/kalibrierhistorie.txt` ergänzt. Beide zentralen Dateien
enthalten Zeitpunkt, bisherigen und übernommenen Offset, Änderung sowie die
wesentlichen Qualitätskennzahlen und ermöglichen damit den direkten Vergleich
aller Kalibrierungen. Die derzeitigen Detailprotokolle werden zusätzlich unveränderlich
unter `data/kalibrierung/historie/` abgelegt: als JSON mit Messwerten und
Qualitätsdaten sowie als kompakte TXT-Zusammenfassung. Der aktive Vektor bleibt
weiterhin ausschließlich in der Konfiguration gespeichert.

> **TODO – Datensicherung:** Speicherort, Intervall, Aufbewahrungsdauer und
> verantwortliche Person festlegen.

## 12. Logging und Diagnose

Für jeden Programmstart wird im konfigurierten Logverzeichnis eine Logdatei
angelegt. Sie enthält unter anderem:

- Start- und Importfehler,
- Verbindungs- und Trennvorgänge,
- Statusänderungen,
- Transformations- und Kalibrierabläufe,
- Markieraufträge,
- Warnungen, Timeouts und Exceptions.

Diagnosemöglichkeiten im Programm:

- Komponenten- und Systemstatus im Hauptfenster,
- Live-Werte von XYZ, Tracker, Murata und ARN,
- Statusdialoge für Murata und GYEMS,
- Murata-Testfenster,
- aktive Config anzeigen,
- Logdatei öffnen.

## 13. Tests

### 13.1 Automatisierte Softwaretests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -v
```

Die Tests unter `tests/` prüfen ohne angeschlossene Hardware unter anderem
Murata-Logik, Konfigurations-Reload, Sitzungs-Autosave, freien Punktimport und
die Marker-Offset-Kalibrierung.

### 13.2 Murata-Hardwaretest

```powershell
.\.venv\Scripts\python.exe -m Murata.hardware_test --port COM9
```

Optional mit Driftmessung:

```powershell
.\.venv\Scripts\python.exe -m Murata.hardware_test --port COM9 --drift-seconds 10
```

Der Test kontrolliert Verbindung, gültige Datensätze, Datenrate, numerische
Werte und Software-Nullpunkt. Der verwendete COM-Port ist an den Rechner
anzupassen.

### 13.3 Empfohlene Systemtests

- Start mit vollständiger und mit fehlerhafter Config.
- Config-Reload mit gültiger und ungültiger JSON-Datei sowie anschließender
  Neuverbindung geänderter Schnittstellen.
- Verbindung und Trennung jeder Komponente.
- XYZ-Homing und Arbeitsraumgrenzen.
- Transformation mit fünf Punkten, einem fehlenden Punkt und einem Ausreißer.
- Ablehnung bei Qualitäts- und Maßstabsüberschreitung.
- Invalidierung bei Murata-Winkeländerung.
- Z-Homing vor aufeinanderfolgenden Markierungen.
- Test aller Markierungsformen und optionaler Texte.
- ARN-Regelrichtung, Totband, Begrenzung und Stoppverhalten.
- Projekt speichern, laden und exportieren.
- Standardimport und freien Import mit verschiedenen Spaltenreihenfolgen,
  Trenn- und Dezimalzeichen prüfen.
- Betrieb bei kurzzeitigem Tracker-Datenausfall.
- Darstellung bei kleiner Laptop-Auflösung.

> **TODO – Testprotokoll:** Prüfschritte, Sollwerte, Ergebnis, Datum,
> Softwareversion und prüfende Person als standardisierte Vorlage ergänzen.

## 14. Installation und EXE-Erstellung

### 14.1 Entwicklungsbetrieb

> **TODO – Entwicklungsumgebung:** Exakte Python-Version, Abhängigkeiten und
> Installation der virtuellen Umgebung in einer `requirements.txt` oder
> `pyproject.toml` dokumentieren.

Zusätzlich zur Python-Umgebung wird für Entwicklung und Wartung des
Murata-Adapters die in Abschnitt 7.3 beschriebene Arduino-Umgebung benötigt.
Vor der Inbetriebnahme auf einem neuen Rechner ist zu prüfen, ob der Arduino
Nano ESP32 im Windows-Geräte-Manager ohne Warnsymbol erscheint und ein stabiler
COM-Port zugewiesen wird. Der tatsächlich verwendete Port wird anschließend in
`data/config/mower_config.json` unter `murata.port` eingetragen.

Typischer Start aus dem Projektordner:

```powershell
python -m App.mower_operator_app
```

### 14.2 EXE erstellen

PyInstaller muss in der virtuellen Projektumgebung installiert sein. Der
reproduzierbare Build wird im Projektordner gestartet:

```powershell
.\scripts\build_windows_exe.ps1
```

Falls die lokale PowerShell-Ausführung blockiert ist:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\scripts\build_windows_exe.ps1
```

Das Ergebnis liegt unter:

```text
dist/MowerOperator.exe
```

Beim Build wird die aktuelle `data/config/mower_config.json` in die EXE
eingebettet und zusätzlich nach `dist/data/config/` kopiert. Beim ersten Start
ohne externe Config übernimmt die Anwendung diesen Release-Stand. Auf einen
anderen Rechner wird die EXE in einen eigenen Programmordner kopiert. Bei
einem Update hat ein bereits vorhandener `data`-Ordner weiterhin Vorrang und
bleibt mit maschinenspezifischer Config, Projekten, Messungen und Logs
unverändert erhalten.

## 15. Wartung und Versionsverwaltung

Vor einer Änderung:

```powershell
git status
git pull --rebase origin main
```

Nach getesteten Änderungen:

```powershell
git add -A
git status
git commit -m "Kurze Beschreibung der Änderung"
git push origin main
```

Nicht ins Repository gehören insbesondere:

- virtuelle Umgebung `.venv/`,
- `__pycache__/` und `*.pyc`,
- `build/` und `dist/`,
- temporäre Patch- und ZIP-Dateien,
- laufzeitspezifische Logs,
- maschinenspezifische oder sensible Nutzdaten.

> **TODO – Releaseprozess:** Versionsschema, Changelog, Freigabetest,
> Ablageort freigegebener EXE-Versionen und Rückfallstrategie festlegen.

## 16. Bekannte Einschränkungen

Operative Entwicklungsaufgaben und anstehende Praxistests werden ausschließlich
in [`TODO.md`](TODO.md) gepflegt. Die nachfolgenden Punkte beschreiben bekannte
Rahmenbedingungen des aktuellen Systems.

- **Hardwareabhängigkeit:** COM-Ports können sich zwischen Rechnern ändern.
- **Arduino DFU auf Laptops:** Die USB-Erkennung des Nano ESP32 war auf einzelnen
  Laptops auffällig. Stromversorgung, USB-Energiesparen, Treiber, Portmodus und
  Firmware müssen noch systematisch dokumentiert werden.
- **UDP über WLAN:** Netzwerksegmentierung, Access-Point-Isolation und
  WLAN-spezifische Broadcast-/Unicast-Regeln können den Empfang beeinflussen.
- **Vollständige automatisierte Tests:** Für GUI, Transformation, Markierablauf
  und Fehlerfälle fehlt noch eine umfassende Testsuite.
- **Hardware-in-the-Loop-Test:** Ein reproduzierbarer Gesamttest aller
  Komponenten ist noch als Prüfanweisung zu definieren.

## 17. Ergänzungscheckliste

Die folgenden Informationen sind für eine vollständige Übergabe besonders
wichtig:

- [x] Projektverantwortlicher und Kontaktadresse
- [ ] Freigegebene Hardware- und Softwareversionen
- [ ] Schaltplan, Sicherungen und Energieversorgung
- [ ] Pinbelegung Murata/Arduino und Arduino-Firmware
- [ ] Arduino-IDE-, Boardpaket- und Bibliotheksversionen
- [ ] Mechanische Zeichnungen und Achsdefinitionen
- [ ] SpatialAnalyzer Measurement Plan und UDP-Format
- [x] Verbindliches Punktdateiformat mit Beispielen
- [x] Markierungscode-Tabelle 1 bis 8
- [ ] Kalibrier- und Prüfanweisungen
- [ ] Gefährdungsbeurteilung und Not-Halt-Konzept
- [ ] Wartungsintervalle für Mechanik, Stift und Reflektor
- [ ] Abnahme- und Genauigkeitskriterien
- [ ] Datensicherungs- und Archivierungskonzept
- [ ] Python-Abhängigkeiten und reproduzierbare Entwicklungsumgebung
- [ ] Release-, Update- und Rollbackprozess
- [ ] Lizenz- und Nutzungsbedingungen

## 18. Änderungshistorie dieses Dokuments

| Datum | Version | Änderung | Bearbeiter |
| --- | --- | --- | --- |
| 26.10.2026 | 0.1 | Ausführliche Erstfassung auf Basis des aktuellen Projektstands | `[TODO]` |
| 27.10.2026 | 0.2 | Punktimportformat mit Feldern, Kommentaren und Beispieldaten ergänzt | `[TODO]` |
| 27.10.2026 | 0.3 | Markierungscodes und tatsächliches Parser-Verhalten dokumentiert | `[TODO]` |
| 27.10.2026 | 0.4 | Arduino-Nano-ESP32-Abhängigkeiten und Installationsvoraussetzungen ergänzt | `[TODO]` |
| 27.10.2026 | 0.5 | Projektverantwortlichen, Organisation und Kontaktadresse ergänzt | Andreas Wehner |
| 28.10.2026 | 0.6 | Config-Reload, Transformationshinweis und bereinigte Gerätebedienung dokumentiert | Andreas Wehner |
| 28.10.2026 | 0.7 | Absturzsicheren Sitzungs-Autosave und Wiederherstellungsablauf dokumentiert | Andreas Wehner |
| 29.10.2026 | 0.8 | Freien Punktimport, Vorschauen, automatische IDs sowie Markierungs- und Kommentarzuordnung dokumentiert | Andreas Wehner |
| 04.11.2026 | 0.9 | Projektstruktur bereinigt, KVH-Altbestand und Experimente entfernt sowie Dokumentation und Tests konsolidiert | Andreas Wehner |


