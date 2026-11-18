# Mower II – Entwicklungsrichtlinien

## Dokumentation im Code

Jede Python-Datei beginnt mit einem kurzen Modul-Docstring. Er beantwortet in
ein bis drei Sätzen: Wofür ist das Modul verantwortlich und welche wesentliche
Nebenwirkung besitzt es?

Öffentliche, sicherheitsrelevante oder nicht offensichtliche Funktionen und
Klassen dokumentieren knapp:

- Zweck und fachliche Bedeutung,
- wichtige Parameter und Rückgabe,
- relevante Nebenwirkungen wie Hardwarebewegung oder Dateischreiben,
- erwartbare Fehlerfälle.

Triviale Getter und eindeutig benannte private Hilfsfunktionen benötigen keine
Wiederholung ihres Codes in Prosa.

## Kontextdisziplin

Änderungen sollen ausgehend von `MODULUEBERSICHT.md` mit dem kleinsten
ausreichenden Dateisatz bearbeitet werden. Eine neue Abstraktion ist nur
sinnvoll, wenn bereits mindestens zwei reale Varianten oder eine klare
Sicherheitsgrenze existieren.

## Abschluss einer Änderung

1. Betroffene Tests ergänzen und ausführen.
2. Projektbeschreibung bei verändertem Systemverhalten aktualisieren.
3. Modulübersicht und Lexikon bei Struktur- oder Begriffsänderungen pflegen.
4. Offene beziehungsweise abgeschlossene TODOs aktualisieren.
5. `git diff --check` ausführen und den Arbeitsstand nachvollziehbar übergeben.
