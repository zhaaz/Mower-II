# Mower II – Lexikon und Benennungsregeln

**Stand:** 17.11.2026

Dieses Lexikon vereinheitlicht Begriffe in Oberfläche, Dokumentation, Logs und
Code. Bestehende externe Protokollnamen dürfen davon abweichen.

## Fachbegriffe

| Begriff | Verbindliche Bedeutung | Bevorzugte Codebenennung |
| --- | --- | --- |
| Absteckpunkt | Zu markierender Projektpunkt im Trackerkoordinatensystem | `point`, `stakeout_point` |
| Absteckung | Gesamter Vorgang aus Positionieren, Markieren und optionalem Messen | `stakeout`, im Bestand häufig `marking` |
| Markierung | Physisch gezeichnete Form am Absteckpunkt | `marking`, `marker_shape` |
| Beschriftung | Optionaler Text neben der Markierungsform | `label`, `label_text` |
| Bemerkung | Aus der Punktdatei stammender optionaler Text | `remark` |
| Kontrollmessung | Trackeraufnahme nach einer ausgeführten Markierung | `measurement_after_marking` |
| Stable Point | Aus mehreren ausreichend nahen Trackerwerten gebildeter Mittelwert | `stable_point` |
| Transformation / Trafo | Abbildung zwischen Roboter- und Trackerkoordinatensystem | `transformation`, bestehend `trafo` |
| Trackerkoordinate | Koordinate im Lasertracker-/Projektkoordinatensystem | `tracker_*`, historisch auch `lt_*` |
| Roboterkoordinate | Lokale Koordinate des XYZ-Systems | `robot_*` |
| Arbeitsraum | Zulässiger lokaler XYZ-Verfahrbereich | `workspace` |
| Erreichbarkeit | Eignung eines Punkts für die konfigurierte Markierungsform | `reachability`, `reachable` |
| Voraussichtlich erreichbar | Grobe Live-Schätzung ohne gültige Transformation | `reachability_quality == "estimated"` |
| Erreichbar | Genaue Prüfung mit gültiger Transformation | `reachability_quality == "exact"` |
| Marker-/Reflektoroffset | Vektor von Markierung/Stiftspitze zum oberen Reflektor | `marker_to_reflector_robot` |
| Trackerstandpunkt | Fester Standort des Trackers im Projektbezug | `tracker_station` |
| ARN | Automatische Reflektornachführung des GYEMS-Motors | `reflector_aiming`, Bestand `arn` |
| `Z_MARK` | Z-Höhe mit Kontakt zum Markieren | `z_mark_mm` |
| `Z_CLEAR` | Kleine sichere Abhebehöhe innerhalb eines Markierablaufs | `z_clear_mm` |
| `Z_TRAVEL` | Sichere Höhe für XY-Fahrten und Kontrollmessungen | `z_travel_mm` |

## Verben für Funktionen

| Präfix | Verwendung |
| --- | --- |
| `create_*` | Neues Objekt oder neue Ressource erzeugen |
| `build_*` | Wert oder Struktur ohne dauerhafte Speicherung zusammensetzen |
| `load_*` | Daten aus Datei oder externer Quelle laden |
| `save_*` | Vollständigen Zustand dauerhaft speichern |
| `append_*` | Bestehende Historie oder Datei um einen Eintrag erweitern |
| `update_*` | Bestehenden Zustand gezielt verändern |
| `refresh_*` | Anzeige oder abgeleiteten Zustand neu berechnen |
| `validate_*` | Bei ungültigen Daten eine verständliche Exception auslösen |
| `check_*` | Prüfung mit Ergebniswert durchführen, normalerweise ohne Nebenwirkung |
| `is_*`, `has_*`, `can_*` | Boolesche Zustandsabfrage |
| `show_*` | Dialog oder Anzeige öffnen |
| `start_*`, `stop_*` | Länger laufenden Prozess starten oder beenden |
| `connect`, `disconnect` | Hardwareverbindung aufbauen oder sauber trennen |

## Benennungsregeln

- Einheiten stehen bei nicht offensichtlichen Zahlen im Namen, beispielsweise
  `_mm`, `_deg`, `_dps`, `_s` oder `_ms`.
- Koordinatensysteme werden ausdrücklich benannt: `tracker_x`, `robot_x`,
  `marker_lt` statt eines mehrdeutigen `x2` oder `position_new`.
- `status` bezeichnet einen fachlichen Zustand, `state` ein strukturiertes
  Zustandsobjekt und `result` das Ergebnis einer Berechnung.
- `config` ist die geladene Konfiguration; konkrete Werte tragen ihren
  fachlichen Namen und werden nicht als unklare „settings“ dupliziert.
- Neue Bezeichnungen verwenden englische Codebezeichner und deutsche
  Bedien-/Logtexte. Bestehende etablierte Namen wie `trafo` werden nicht ohne
  funktionalen Grund großflächig umbenannt.
