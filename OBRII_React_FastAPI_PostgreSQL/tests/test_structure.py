from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def test_layout():
    for f in ["frontend/package.json","frontend/src/main.jsx","frontend/legacy/assets/expanded.js","backend/app/main.py","docs/architecture.md"]:
        assert (ROOT/f).is_file(), f
