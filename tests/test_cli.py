import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_cli_writes_results_and_manifest(tmp_path):
    notes = tmp_path / "notes"
    notes.mkdir()
    for path in sorted((ROOT / "notes").glob("*.txt"))[:2]:
        shutil.copy(path, notes / path.name)
    out = tmp_path / "results"
    proc = subprocess.run(
        [sys.executable, "-m", "extractor", "run", str(notes), "--out", str(out)],
        cwd=ROOT, capture_output=True, text=True,
    )
    assert proc.returncode == 0, proc.stderr
    manifest = json.loads((out / "manifest.json").read_text())
    assert len(manifest) == 2
    for entry in manifest:
        assert set(entry) == {"note_id", "date_of_service", "n_conditions"}
        results = json.loads((out / f"{entry['note_id']}.json").read_text())
        assert isinstance(results, list)
        assert len(results) == entry["n_conditions"]
