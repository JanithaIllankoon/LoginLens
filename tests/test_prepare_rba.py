"""Preparing the RBA dataset (M1). Uses made-up rows, not the real 9 GB file."""

import csv
import hashlib
import io
import json
import zipfile
from datetime import date

import pytest

from monitor.events import validate_event
from scenarios import prepare_rba

HEADER = ["index", "Login Timestamp", "User ID", "Round-Trip Time [ms]", "IP Address",
          "Country", "Region", "City", "ASN", "User Agent String",
          "Browser Name and Version", "OS Name and Version", "Device Type",
          "Login Successful", "Is Attack IP", "Is Account Takeover"]


def rba_row(index, timestamp, success="False", attack="False", takeover="False",
            source="10.0.65.171"):
    return [str(index), timestamp, "-4324475583306591935", "", source, "NO", "-", "-",
            "29695", "Mozilla/5.0, like Gecko", "Firefox 20", "iOS 13.4", "mobile",
            success, attack, takeover]


def prepare(*rows):
    return list(prepare_rba.prepare_rows([HEADER, *rows]))


def test_row_becomes_a_loginlens_event():
    [row] = prepare(rba_row(7, "2020-02-03 12:43:30.772", attack="True"))

    event = dict(zip(prepare_rba.EVENT_COLUMNS, row.event, strict=True))
    event_id = event.pop("event_id")
    assert event == {
        "account_id": "-4324475583306591935",
        "account_known": "true",
        "timestamp": "2020-02-03T12:43:30Z",
        "result": "failure",
        "source": "10.0.65.171",
        "is_attack_ip": "true",
        "is_account_takeover": "false",
        "split": "history",
    }
    assert row.mapping == (event_id, "2020-02-03 12:43:30.772", "7")


def test_event_would_be_accepted_by_the_api():
    [row] = prepare(rba_row(0, "2020-02-03 12:43:30.772", success="True"))

    event = dict(zip(prepare_rba.EVENT_COLUMNS[:6], row.event))
    event["account_known"] = event["account_known"] == "true"
    assert validate_event(event) is None


@pytest.mark.parametrize("timestamp, split", [
    ("2020-02-02 23:59:59.999", None),
    ("2020-02-03 00:00:00.000", "history"),
    ("2020-02-16 23:59:59.999", "history"),
    ("2020-02-17 00:00:00.000", "train"),
    ("2020-03-29 23:59:59.999", "train"),
    ("2020-03-30 00:00:00.000", "validation"),
    ("2020-04-12 23:59:59.999", "validation"),
    ("2020-04-13 00:00:00.000", "test"),
    ("2020-04-26 23:59:59.999", "test"),
    ("2020-04-27 00:00:00.000", None),
])
def test_split_dates(timestamp, split):
    assert prepare_rba.split_for(timestamp) == split


def test_splits_cover_twelve_weeks_without_gaps_or_overlaps():
    parts = prepare_rba.SPLITS
    for (_, _, end), (_, next_start, _) in zip(parts, parts[1:]):
        assert end == next_start
    days = date.fromisoformat(parts[-1][2]) - date.fromisoformat(parts[0][1])
    assert days.days == 12 * 7


def test_event_ids_are_the_same_every_run():
    rows = [rba_row(n, f"2020-02-03 12:00:0{n}.000") for n in range(3)]

    first, second = prepare(*rows), prepare(*rows)

    assert first == second
    assert len({row.event[0] for row in first}) == 3


def test_stops_at_the_end_of_the_twelve_weeks():
    rows = prepare(rba_row(0, "2020-04-26 23:59:59.999"),
                   rba_row(1, "2020-04-27 00:00:00.000"),
                   rba_row(2, "2020-04-27 00:00:01.000"))
    assert [row.mapping[2] for row in rows] == ["0"]


def test_rows_out_of_order_stop_the_run():
    with pytest.raises(ValueError, match="row 1 is out of time order"):
        prepare(rba_row(0, "2020-02-03 12:00:01.000"),
                rba_row(1, "2020-02-03 12:00:00.999"))


@pytest.mark.parametrize("change", [{"source": "not-an-address"}, {"success": "maybe"}])
def test_unexpected_values_stop_the_run(change):
    with pytest.raises((ValueError, KeyError)):
        prepare(rba_row(0, "2020-02-03 12:00:00.000", **change))


@pytest.fixture
def dataset(tmp_path):
    """A tiny zip in the same shape as the real download."""
    rows = [
        rba_row(0, "2020-02-03 12:00:00.100", success="True"),
        rba_row(1, "2020-02-17 12:00:00.100"),
        rba_row(2, "2020-03-30 12:00:00.100"),
        rba_row(3, "2020-03-30 12:00:00.200", attack="True"),
        rba_row(4, "2020-04-13 12:00:00.100"),
        rba_row(5, "2020-04-13 12:00:00.200", attack="True", takeover="True"),
        rba_row(6, "2020-04-27 00:00:00.000"),
    ]
    text = io.StringIO()
    csv.writer(text).writerows([HEADER, *rows])
    path = tmp_path / "rba-dataset.zip"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(prepare_rba.RBA_CSV, text.getvalue())
    return path


def run(dataset, folder):
    md5 = hashlib.md5(dataset.read_bytes()).hexdigest()
    return prepare_rba.prepare(dataset, folder, folder / "manifest.json", md5)


def test_prepare_writes_events_mapping_and_manifest(dataset, tmp_path):
    out = tmp_path / "out"
    result = run(dataset, out)

    events = list(csv.DictReader((out / "rba-events.csv").open(encoding="utf-8")))
    mapping = list(csv.DictReader((out / "rba-mapping.csv").open(encoding="utf-8")))
    assert [e["split"] for e in events] == [
        "history", "train", "validation", "validation", "test", "test"]
    assert [e["event_id"] for e in events] == [m["event_id"] for m in mapping]
    assert result["total_rows"] == 6
    assert result["splits"]["test"] == {
        "start": "2020-04-13", "end_exclusive": "2020-04-27", "rows": 2, "failed": 2,
        "attack_ip": 1, "takeover": 1, "label_positive": 1}
    assert json.loads((out / "manifest.json").read_text(encoding="utf-8")) == result


def test_prepare_gives_identical_files_every_run(dataset, tmp_path):
    assert run(dataset, tmp_path / "a") == run(dataset, tmp_path / "b")


def test_wrong_checksum_stops_before_writing(dataset, tmp_path):
    with pytest.raises(ValueError, match="expected"):
        prepare_rba.prepare(dataset, tmp_path / "out", tmp_path / "manifest.json")
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("positive", [0, 5])
def test_scored_parts_need_both_labels(positive):
    part = {"rows": 5, "label_positive": 2}
    prepare_rba.check_both_labels({"validation": part, "test": part})
    with pytest.raises(ValueError, match="test part"):
        prepare_rba.check_both_labels(
            {"validation": part, "test": {"rows": 5, "label_positive": positive}})
