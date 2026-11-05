# Mower II – Überprüfungen und Prüfprotokolle

**Stand:** 05.11.2026  
**Zweck:** Reproduzierbare Funktions-, Wiederhol- und Belastungsprüfungen

Dieses Dokument beschreibt praktische Überprüfungen, die nicht durch reine
Softwaretests ersetzt werden können. Die technische Systembeschreibung steht
in [`PROJEKTBESCHREIBUNG.md`](PROJEKTBESCHREIBUNG.md), offene Arbeiten in
[`TODO.md`](TODO.md).

## Allgemeine Dokumentation einer Prüfung

Vor jeder Prüfung sind mindestens folgende Angaben festzuhalten:

| Angabe | Wert |
| --- | --- |
| Datum und Uhrzeit | |
| Prüfende Person | |
| Git-Commit/Softwarestand | |
| Verwendete Config-Datei | |
| Stift und Stifthalterung | |
| Markieruntergrund | |
| Lasertracker/Reflektor | |
| Auffälligkeiten vor Prüfungsbeginn | |

Als „Kalibrierung“ ist in den folgenden Prüfungen die
**Marker-/Reflektoroffset-Kalibrierung** gemeint. Zwischen Vorher- und
Nachher-Kalibrierung dürfen Config, Stifthalterung und mechanische Einstellung
nicht unbeabsichtigt verändert werden.

Für jede Kalibrierung werden mindestens diese Ergebnisse übernommen:

| Ergebnis | Vorher | Nachher | Differenz Nachher − Vorher |
| --- | ---: | ---: | ---: |
| Offset X [mm] | | | |
| Offset Y [mm] | | | |
| Offset Z [mm] | | | |
| Betrag der Offsetänderung [mm] | – | – | |
| Standardabweichung X [mm] | | | |
| Standardabweichung Y [mm] | | | |
| Standardabweichung Z [mm] | | | |
| Kalibrierstatus/Qualität | | | |

Der Betrag der Offsetänderung wird aus den drei Differenzkomponenten berechnet:

```text
ΔOffset = √(ΔX² + ΔY² + ΔZ²)
```

Verwendete Messdateien und Logs sind gemeinsam mit dem ausgefüllten Protokoll
abzulegen. Verbindliche Freigabegrenzen werden nach den ersten Messreihen
festgelegt; bis dahin ist das Ergebnis als Messwert und nicht nur als
„bestanden/nicht bestanden“ zu dokumentieren.

## KAL-ROB-01 – Wiederholbarkeit nach zehn Stiftwechseln

### Ziel

Prüfen, wie reproduzierbar die Kalibrierung nach wiederholtem Entnehmen und
Einsetzen des Markierstifts bleibt. Damit werden insbesondere Anschlag,
Klemmung und Bedienereinfluss der Stifthalterung bewertet.

### Ablauf

1. System vollständig initialisieren und betriebsbereit aufstellen.
2. Marker-/Reflektoroffset-Kalibrierung durchführen und Ergebnis als
   **Vorher-Kalibrierung** sichern.
3. Den Stift vollständig aus der vorgesehenen Halterung entnehmen.
4. Den Stift nach dem normalen betrieblichen Verfahren wieder bis zum
   vorgesehenen Anschlag einsetzen und befestigen.
5. Schritte 3 und 4 insgesamt **zehnmal** durchführen. Ein vollständiges
   Entnehmen und Wiedereinsetzen zählt als ein Zyklus.
6. Keine Zwischenkalibrierung und keine mechanische Nachjustierung durchführen.
7. Marker-/Reflektoroffset-Kalibrierung erneut durchführen und als
   **Nachher-Kalibrierung** sichern.
8. Offsetkomponenten, Änderungsbetrag, Standardabweichungen und Auffälligkeiten
   in der Ergebnistabelle dokumentieren.

### Zusätzliche Beobachtungen

| Beobachtung | Ergebnis |
| --- | --- |
| Alle 10 Zyklen vollständig durchgeführt | Ja / Nein |
| Unterschiedlicher Sitz oder Klemmkraft bemerkt | |
| Sichtbares Spiel oder Beschädigung | |
| Bedienfehler/Abweichung vom Standardablauf | |
| Gesamtbewertung | |

## KAL-ROB-02 – Kalibrierstabilität nach 100 Markierungen

### Ziel

Prüfen, ob wiederholte Markiervorgänge den Marker-/Reflektoroffset oder die
mechanische Lage des Stifts messbar verändern.

### Ablauf

1. System vollständig initialisieren und betriebsbereit aufstellen.
2. Marker-/Reflektoroffset-Kalibrierung durchführen und Ergebnis als
   **Vorher-Kalibrierung** sichern.
3. Eine repräsentative Markierungsart, Markierungsgröße, Textgröße und einen
   geeigneten Untergrund festlegen und unten dokumentieren.
4. **100 vollständige Markierungen** ausführen. Fehlgeschlagene oder
   abgebrochene Vorgänge zählen nicht als vollständige Markierung und werden
   separat protokolliert.
5. Während der 100 Markierungen keine Zwischenkalibrierung und keine
   mechanische Nachjustierung durchführen.
6. Marker-/Reflektoroffset-Kalibrierung erneut durchführen und als
   **Nachher-Kalibrierung** sichern.
7. Offsetkomponenten, Änderungsbetrag, Standardabweichungen und Auffälligkeiten
   in der Ergebnistabelle dokumentieren.

### Belastungsdaten und Beobachtungen

| Angabe | Ergebnis |
| --- | --- |
| Markierungsart | |
| Markierungsgröße [mm] | |
| Text/Textgröße [mm] | |
| Markieruntergrund | |
| Erfolgreiche Markierungen | / 100 |
| Fehlgeschlagene/abgebrochene Versuche | |
| Sichtbarer Verschleiß am Stift | |
| Lockerung oder Lageänderung der Halterung | |
| Auffälligkeiten während der Serie | |
| Gesamtbewertung | |

## Festlegung der Akzeptanzgrenzen

Die zulässige Änderung der einzelnen Offsetkomponenten und des Gesamtbetrags
ist noch festzulegen. Dafür sollten beide Prüfungen zunächst mehrfach
wiederholt werden. Zusätzlich sind mehrere unmittelbar aufeinanderfolgende
Kalibrierungen ohne mechanischen Eingriff sinnvoll, um die reine
Messwiederholbarkeit von einer tatsächlichen mechanischen Änderung zu trennen.

> **TODO:** Nach den ersten Messreihen Grenzwerte für ΔX, ΔY, ΔZ,
> `ΔOffset` und die zulässigen Standardabweichungen festlegen.
