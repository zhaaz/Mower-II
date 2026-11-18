"""Sichert knappe Modulbeschreibungen für alle gepflegten Python-Dateien ab."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
EXCLUDED_PARTS = {".venv", "firmware", "__pycache__"}


class ModuleDocumentationTests(unittest.TestCase):
    def test_every_python_file_has_module_docstring(self) -> None:
        missing: list[str] = []
        for path in PROJECT_ROOT.rglob("*.py"):
            if any(part in EXCLUDED_PARTS for part in path.parts):
                continue
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            if not ast.get_docstring(tree, clean=False):
                missing.append(str(path.relative_to(PROJECT_ROOT)))
        self.assertEqual(missing, [], f"Fehlende Modul-Docstrings: {missing}")


if __name__ == "__main__":
    unittest.main()
