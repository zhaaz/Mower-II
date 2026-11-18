# Arbeitsregeln für Coding-Agenten

Diese Regeln gelten für das gesamte Repository.

## Pflichtkontext

Vor einer Änderung sind – passend zur Aufgabe – mindestens diese Dokumente zu
prüfen:

1. `docs/PROJEKTBESCHREIBUNG.md` für Systemverhalten und verbindliche Abläufe,
2. `docs/MODULUEBERSICHT.md` für Zuständigkeiten und Datenflüsse,
3. `docs/LEXIKON.md` für verbindliche Begriffe und Benennungen,
4. `docs/TODO.md` und `docs/ABGESCHLOSSENE_TODOS.md` für Arbeitsstand.

Es soll nur der kleinste für die Aufgabe ausreichende Kontext gelesen werden.
Die Modulübersicht dient dabei als Einstieg und nicht als zusätzliche
vollständige Projektdokumentation.

## Code und Dokumentation

- Jede Python-Datei besitzt einen knappen Modul-Docstring mit ihrer
  Hauptverantwortung.
- Öffentliche, sicherheitsrelevante oder nicht unmittelbar verständliche
  Funktionen und Klassen erhalten einen knappen Docstring zu Zweck,
  Nebenwirkungen und relevantem Fehlerverhalten.
- Triviale private Hilfsfunktionen werden nicht mit redundanten Kommentaren
  überladen.
- Für dasselbe fachliche Konzept wird projektweit derselbe Begriff aus dem
  Lexikon verwendet.
- Neue Varianten externer Komponenten werden hinter einer kleinen, bestehenden
  Schnittstelle ergänzt; unnötige Abstraktionen auf Vorrat sind zu vermeiden.

## Pflegepflicht

- Neue, verschobene oder in ihrer Verantwortung geänderte Module erfordern eine
  Aktualisierung von `docs/MODULUEBERSICHT.md`.
- Neue Fachbegriffe oder geänderte Codebenennungen erfordern eine Aktualisierung
  von `docs/LEXIKON.md`.
- Änderungen an Kalibrierung, Transformation, Stable Point, Arbeitsraum,
  Markierbarkeit oder Bewegungsabläufen müssen zusätzlich in
  `docs/PROJEKTBESCHREIBUNG.md` dokumentiert werden.
- Erledigte Aufgaben werden aus `docs/TODO.md` entfernt und nachvollziehbar in
  `docs/ABGESCHLOSSENE_TODOS.md` ergänzt.
- Relevante Tests sind nach Änderungen auszuführen; Hardwaretests bleiben bis
  zur praktischen Bestätigung offen.
