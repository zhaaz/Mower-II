# Mower II

Steuerungssoftware für den mobilen Absteckwagen Mower II. Die Anwendung
verarbeitet Absteckpunkte, erfasst die Wagenlage mit Lasertracker und Murata,
richtet den Reflektor über den GYEMS-Motor aus und steuert den XYZ-Roboter zur
Bodenmarkierung.

Die zentrale und fortlaufend gepflegte Projektdokumentation befindet sich in
[`docs/PROJEKTBESCHREIBUNG.md`](docs/PROJEKTBESCHREIBUNG.md). Dort stehen auch
Hinweise zu Architektur, Konfiguration, Tests, Betrieb und EXE-Erstellung.
Die aktuelle operative Aufgabenliste steht in [`docs/TODO.md`](docs/TODO.md).
Praktische Prüfabläufe und Ergebnisprotokolle stehen in
[`docs/UEBERPRUEFUNGEN.md`](docs/UEBERPRUEFUNGEN.md).

Start im Entwicklungsbetrieb:

```powershell
.\.venv\Scripts\python.exe -m App.mower_operator_app
```

Tests ausführen:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -v
```

Windows-EXE erzeugen:

```powershell
.\scripts\build_windows_exe.ps1
```

Die portable Einzeldatei wird als `dist\MowerOperator.exe` erstellt. Beim
ersten Start entsteht die beschreibbare Laufzeitstruktur `data\` neben der
EXE. Beim Aktualisieren auf einem Bedienrechner wird deshalb nur die EXE
ersetzt; die vorhandene `data\config\mower_config.json` bleibt erhalten.
