import csv
from io import BytesIO
from urllib.error import URLError

import pytest

from examples import public_data_run
from monitor.cli import generate_report


def read_runs(directory):
    with (directory / "pipeline_runs.csv").open(newline="") as handle:
        return list(csv.DictReader(handle))


def test_repeated_successful_imports(tmp_path, monkeypatch):
    def download(url, timeout):
        return BytesIO(b"value\n" + b"100\n" * 144)

    monkeypatch.setattr(public_data_run, "urlopen", download)
    public_data_run.main(tmp_path)
    tickets = tmp_path / "tickets.csv"
    with tickets.open("a") as handle:
        handle.write("T1,2026-01-01,public-airpassengers,import,open\n")
    original = tickets.read_bytes()
    public_data_run.main(tmp_path)
    runs = read_runs(tmp_path)
    assert [(r["status"], r["records_processed"]) for r in runs] == [("success", "144")] * 2
    assert runs[0]["run_id"] != runs[1]["run_id"]
    assert tickets.read_bytes() == original


@pytest.mark.parametrize("error", [URLError, ValueError])
def test_failed_first_import_is_reportable(tmp_path, monkeypatch, error):
    def download(url, timeout):
        if error is URLError:
            raise URLError("offline")
        return BytesIO(b"value\n" + b"0\n" * 144)

    monkeypatch.setattr(public_data_run, "urlopen", download)
    with pytest.raises(error):
        public_data_run.main(tmp_path)
    run, = read_runs(tmp_path)
    assert (run["status"], run["records_processed"]) == ("failed", "0")
    metrics = generate_report(tmp_path, tmp_path / "report")
    assert metrics["valid_runs"] == metrics["failed_runs"] == 1
    assert metrics["quality_issues"] == 0
