# Firmware

Dieser Ordner versioniert die zum Mower-II-System gehörende Gerätefirmware.

## Murata SCH16T

`murata_sch16t/Murata_SCH16T_Only_Yaw.ino` ist die verbindliche Arduino-
Firmware. Der Messdatenstrom bleibt unverändert:

```text
time_us;gyro_z_dps;yaw_raw_deg
```

Zusätzlich beantwortet die Firmware die Anfrage `ID?` mit:

```text
#DEVICE_ID=MOWER_MURATA_SCH16T_K01;PROTOCOL=1
```

Die Antwort wird nur auf Anfrage gesendet. Bestehende passive Messprogramme
arbeiten deshalb unverändert weiter. Mower II verlangt die Kennung beim
Verbindungsaufbau und lehnt andere Geräte eindeutig ab.

## SKR / Marlin

Die tatsächlich eingesetzte Marlin-Konfiguration soll ebenfalls hier
versioniert werden, sobald Boardtyp, Marlin-Version und aktuelle
Konfigurationsdateien verbindlich feststehen. Aufgenommen werden mindestens
`Configuration.h`, `Configuration_adv.h`, Board-/Environment-Angabe und eine
kurze Flash-Anleitung; Build-Ausgaben und Binärdateien gehören nicht in Git.
