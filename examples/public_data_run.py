"""Measure one import of the public AirPassengers series for the KPI monitor."""
import csv
import io
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen
from uuid import uuid4

SOURCE = "https://vincentarelbundock.github.io/Rdatasets/csv/datasets/AirPassengers.csv"


def main(directory):
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "pipeline_runs.csv"
    start = time.monotonic()
    now = datetime.now(timezone.utc)
    count = 0
    status = "failed"
    try:
        with urlopen(SOURCE, timeout=30) as response:
            rows = list(csv.DictReader(io.StringIO(response.read().decode())))
        if len(rows) != 144 or any(int(r["value"]) <= 0 for r in rows):
            raise ValueError("unexpected AirPassengers series")
        count = len(rows)
        status = "success"
    finally:
        with path.open("a", newline="") as handle:
            writer = csv.writer(handle)
            if handle.tell() == 0:
                writer.writerow(["run_id", "run_date", "pipeline", "status",
                                 "duration_seconds", "records_processed"])
            writer.writerow([uuid4().hex, now.date(), "public-airpassengers", status,
                             round(time.monotonic() - start, 3), count])
    for filename, fields in [
        ("tickets.csv", ["ticket_id", "opened_date", "pipeline", "category", "status"]),
        ("use_case_registry.csv", ["use_case_id", "name", "type", "status", "owner_team"]),
    ]:
        target = directory / filename
        if not target.exists():
            with target.open("x", newline="") as handle:
                csv.writer(handle).writerow(fields)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    main(parser.parse_args().directory)
