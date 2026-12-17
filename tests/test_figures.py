import json

from study import figures
from study.config import RESULTS_JSON

NAMES = ["fig1_path.svg", "fig2_windows.svg", "fig3_pressure.svg"]


def _results() -> dict:
    return json.loads(RESULTS_JSON.read_text(encoding="utf-8"))


def test_draw_all_writes_three_svgs(tmp_path):
    files = figures.draw_all(_results(), tmp_path)
    assert [f.name for f in files] == NAMES
    assert all(f.read_bytes().startswith(b"<?xml") for f in files)


def test_figures_are_deterministic(tmp_path):
    a = [f.read_bytes() for f in figures.draw_all(_results(), tmp_path / "a")]
    b = [f.read_bytes() for f in figures.draw_all(_results(), tmp_path / "b")]
    assert a == b and all(b"\r\n" not in x for x in a)
