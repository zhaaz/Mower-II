"""Definiert sämtliche normierten Markierungsformen und zugehörigen Kreisradien."""

# marker_shapes.py

MarkerStroke = list[tuple[float, float]]
MarkerShape = list[MarkerStroke]

# Alle Koordinaten sind auf die konfigurierte Markergröße normiert. Ein Stroke
# mit genau einem Punkt bedeutet: Stift an dieser Position nur absenken und
# wieder anheben, ohne eine XY-Linie zu fahren.
MARKER_SHAPES: dict[str, MarkerShape] = {
    "none": [],

    "plus": [
        [(-0.5, 0.0), (0.5, 0.0)],
        [(0.0, -0.5), (0.0, 0.5)],
    ],

    "cross": [
        [(-0.5, -0.5), (0.5, 0.5)],
        [(-0.5, 0.5), (0.5, -0.5)],
    ],

    "circle_point": [
        [(0.0, 0.0)],
    ],

    "plus_circle": [
        [(-0.5, 0.0), (0.5, 0.0)],
        [(0.0, -0.5), (0.0, 0.5)],
    ],

    "plus_double_circle": [
        [(-0.5, 0.0), (0.5, 0.0)],
        [(0.0, -0.5), (0.0, 0.5)],
    ],

    "plus_open_point": [
        [(-0.5, 0.0), (-0.08, 0.0)],
        [(0.08, 0.0), (0.5, 0.0)],
        [(0.0, -0.5), (0.0, -0.08)],
        [(0.0, 0.08), (0.0, 0.5)],
        [(0.0, 0.0)],
    ],

    "cross_open_point": [
        [(-0.5, -0.5), (-0.08, -0.08)],
        [(0.08, 0.08), (0.5, 0.5)],
        [(-0.5, 0.5), (-0.08, 0.08)],
        [(0.08, -0.08), (0.5, -0.5)],
        [(0.0, 0.0)],
    ],

    "square_point": [
        [(-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5), (-0.5, -0.5)],
        [(0.0, 0.0)],
    ],
}

# Kreisradien als Faktor der Markergröße. Die Kreisbahnen werden vom Roboter
# als echte G2/G3-Kreise gefahren und deshalb getrennt von den Polylinien
# definiert. Damit bleiben Geometrie, Ausführung und Vorschau zentral abgestimmt.
MARKER_CIRCLE_RADII: dict[str, tuple[float, ...]] = {
    "circle_point": (0.5,),
    "plus_circle": (0.35,),
    "plus_double_circle": (0.30, 0.40),
}
