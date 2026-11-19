# Mower II – Modulübersicht

**Stand:** 18.11.2026

Diese Datei ist die Navigationskarte des Projekts. Sie beschreibt
Zuständigkeiten und wichtige Datenflüsse, nicht die vollständige Implementierung.

## Zentraler Datenfluss

```text
Lasertracker ─┐
Murata ───────┼─> Live-Pose / Transformation ─> Erreichbarkeitsprüfung
XYZ-Zustand ──┘                                      │
                                                    v
Punktdatei ─> StakeoutPoint ─> Absteckdialog ─> XYZ-Worker ─> SKR/Marlin
                                      │
                                      └─> Stable Point ─> Kontrollmessung
```

## `App/` – Anwendung und Bedienoberfläche

| Modul | Verantwortung |
| --- | --- |
| `mower_operator_app.py` | Hauptanwendung, Menüs, Komponentenkoordination, Live-Karte und Systemstatus |
| `stakeout_point.py` | Datenmodell und Standardimport der Absteckpunkte |
| `map_view.py` | Zeichnen von Punkten, Wagen, Arbeitsraum und Zoomzustand |
| `dialogs/point_marking_dialog.py` | Auswahl, Vorschau, Ausführung und Ergebnis der Absteckung |
| `dialogs/trafo_dialog.py` | Bedienoberfläche des Transformationsworkflows |
| `dialogs/marker_offset_calibration_dialog.py` | Marker-/Reflektoroffset-Kalibrierung und Historie |
| `dialogs/marker_height_calibration_dialog.py` | Einstellen von `Z_MARK`, `Z_CLEAR` und `Z_TRAVEL` |
| `dialogs/test_marking_dialog.py` | Testmarkierung und Speichern der Markierungsdefaults |
| `dialogs/investigation_marking_dialog.py` | Temporäre zufällige Serienmarkierungen ohne Beschriftung und Messung |
| `dialogs/system_initialization_dialog.py` | Geführte Initialisierung aller Komponenten |
| `dialogs/xyz_manual_move_dialog.py` | Verbindung, Homing und manuelle XYZ-Bewegung |
| `dialogs/*_test_dialog.py`, `gyems_diagnostic_dialog.py` | Komponentenbezogene Diagnosefenster |
| `dialogs/dialog_keyboard.py` | Einheitliche sichere Enter-Standardbuttons |
| `services/point_reachability.py` | Genaue transformationsbasierte Prüfung von Punkt und Markierungsform |
| `services/marking_geometry.py` | Bewegungsfreie Symbol-, Kreis- und Textgeometrieprüfung |
| `services/map_visualization.py` | Wagen- und Arbeitsraumgeometrie im Trackerkoordinatensystem |
| `services/project_file.py` | Projektdatei, Standardexport und Full Export |
| `services/session_autosave.py` | Fortlaufende, absturzrobuste Projektsicherung |
| `services/flexible_point_import.py` | Konfigurierbarer Import fremder Tabellenformate |
| `services/reflector_aiming.py` | Berechnung der GYEMS-Reflektornachführung |
| `widgets/`, `ui/` | Wiederverwendbare Oberfläche und einheitlicher Stil |

## `Transformation/` – Koordinaten und Kalibrierung

| Modul | Verantwortung |
| --- | --- |
| `trafo_workflow.py` | Anfahren und Messen der Transformationspunkte |
| `trafo_manager.py` | Aktive Transformation, Markierebene und Werkzeugoffset |
| `coordinate_mapper.py` | Umrechnung Trackerpunkt → Roboterziel |
| `helmert_3d.py` | Berechnung der räumlichen Helmert-Transformation |
| `geometry.py` | Geometrische Grundtypen, insbesondere Ebenen |
| `marker_offset_calibration.py` | Auswertung der Marker-/Reflektorkalibrierung |

## `XYZ_Robot/` – Bewegung und Markierung

| Modul | Verantwortung |
| --- | --- |
| `xyz_robot.py` | Serielle G-Code-Kommunikation, Arbeitsraumgrenzen und Bewegungsprimitive |
| `xyz_robot_worker.py` | Asynchrone Befehlswarteschlange und sichere Ablaufsteuerung |
| `xyz_robot_state.py` | Thread-sicherer Verbindungs-, Positions- und Homingzustand |
| `marker_shapes.py` | Normierte Geometrie aller Markierungsformen |
| `stroke_font.py` | Vektorfont für Markierungstexte |
| `component_event.py` | Strukturierte XYZ-Komponentenmeldungen |

## Hardwaremodule

| Paket | Verantwortung |
| --- | --- |
| `Lasertracker/` | UDP-Empfang, Formatparser, Messhistorie und Stable-Point-Aufnahme |
| `Murata/` | SCH16T-Handshake, Messdaten, Drift und Workerzustand |
| `GYEMS/` | RS485-Protokoll, Motorzustand, Diagnose und Worker |
| `firmware/` | Zugehörige Murata- und SKR3/Marlin-Firmwarestände |

## Konfiguration, Daten und Tests

| Bereich | Verantwortung |
| --- | --- |
| `config/mower_config.py` | Typisierte Konfiguration, Migration, Validierung und gezielte Updates |
| `data/` | Lokale Laufzeitdaten; nicht als Quellcodebestand behandeln |
| `tests/` | Hardwarefreie Regressionstests für zentrale Abläufe und Formate |
| `docs/` | Projektbeschreibung, Prüfungen, TODOs, Modulkarte und Lexikon |
| `docs/PAPER_GRUNDLAGE.md` | Verdichtete technische Grundlage für wissenschaftliche Texte zum Mower II |
| `scripts/matlab/plot_marker_offset_history_xy.m` | Gemeinsamer XY-Vergleich beliebig vieler Marker-Offset-Historien |
| `scripts/build_windows_exe.ps1` | Reproduzierbarer PyInstaller-Build der portablen Windows-EXE |

## Änderungsregel

Bei einer Aufgabe zuerst das betroffene Modul aus dieser Karte bestimmen und
nur dessen direkte Schnittstellen lesen. Wird eine Modulverantwortung geändert,
muss diese Übersicht im selben Arbeitsschritt angepasst werden.
