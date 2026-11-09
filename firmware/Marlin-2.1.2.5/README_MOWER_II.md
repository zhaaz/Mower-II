# Mower II – SKR-3-Firmware

Diese Marlin-Kopie ist die zum Mower-II-System gehörende Firmwarequelle. Die
beiden Dateien `Marlin/Configuration.h` und `Marlin/Configuration_adv.h` sind
die verbindliche Maschinenkonfiguration.

## Stand

| Eigenschaft | Wert |
| --- | --- |
| Marlin | 2.1.2.5 |
| Board | BigTreeTech SKR 3 (`BOARD_BTT_SKR_V3_0`) |
| MCU / PlatformIO-Environment | STM32H723VG / `STM32H723VG_btt` |
| PC-Schnittstelle | USB (`SERIAL_PORT -1`) |
| Baudrate | 115200 |
| Treiber X/Y/Z | TMC2209 |
| Arbeitsraum | X=500 mm, Y=500 mm, Z=200 mm |
| Schritte/mm | X=320, Y=320, Z=1600 |
| Motorstrom | X=800 mA, Y=800 mA, Z=500 mA |
| Homing | X/Y in Minus-Richtung, Z in Plus-Richtung |
| Endschalter | X_MIN, X_MAX und Z_MAX; Y sensorlos |
| Sensorless Homing | X/Y aktiv, Empfindlichkeit jeweils 140 |

## Sicherheitsrelevanter Stand

`NO_MOTION_BEFORE_HOMING` ist aktuell deaktiviert. Mower II sperrt
Fahrbefehle vor dem vollständigen Homing auf Anwendungsebene. Eine zusätzliche
Sperre in Marlin wäre sinnvoll, darf aber erst nach einem gezielten
Hardwaretest aktiviert werden, weil sie das Verhalten bei Diagnose,
Einzelachsen-Homing und Wiederanlauf verändert.

Die Software prüft die SKR-Verbindung mit `M114`. Nur wenn eine gültige
XYZ-Position zurückkommt, gilt XYZ in Mower II als verbunden.

## Bauen

Voraussetzung ist PlatformIO. Im Verzeichnis dieser Marlin-Kopie:

```text
pio run -e STM32H723VG_btt
```

Das Build-Ergebnis liegt anschließend unter:

```text
.pio/build/STM32H723VG_btt/firmware.bin
```

Der Ordner `.pio/` ist ein generierter Buildcache und gehört nicht in Git.

## Flashen

1. `firmware.bin` auf eine FAT32-formatierte SD-Karte kopieren.
2. SKR 3 ausschalten.
3. SD-Karte einsetzen und Board einschalten.
4. Nach dem Flashen prüfen, ob die Datei auf der Karte in `FIRMWARE.CUR`
   umbenannt wurde.
5. Verbindung mit 115200 Baud aufbauen, `M115`, `M119` und `M114` prüfen.
6. Vor jeder Bewegung Endschalterzustände und Achsrichtungen kontrollieren.

## Nicht versionieren

- `.pio/`
- lokale Editor- und PlatformIO-Caches
- temporäre Log- oder Builddateien

Eine separat abgelegte, bereits praktisch geprüfte Firmware darf als
Rollback-Artefakt aufbewahrt werden. Sie sollte mit Datum, zugehörigem
Git-Commit und SHA-256-Prüfsumme dokumentiert sein.
