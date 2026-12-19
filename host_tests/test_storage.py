import json
import pathlib
import sys

import pytest

FIRMWARE = pathlib.Path(__file__).parents[1] / "firmware"
sys.path.insert(0, str(FIRMWARE))

from remem import storage


def test_sidecar_round_trip_and_listing(tmp_path):
    photo = tmp_path / "remem0000.jpg"
    scene = {"columns": 2, "rows": 2, "luma": [1, 2, 3, 4], "chroma": [8, 8, 8, 8]}
    motion = {"samples": [[0, 0, 0], [1, 2, 3]]}

    sidecar = storage.save(str(photo), scene, motion)

    assert pathlib.Path(sidecar).exists()
    assert storage.load(sidecar)["photo_path"] == str(photo)
    listed = storage.list_sidecars(str(tmp_path))
    assert len(listed) == 1
    assert pathlib.Path(listed[0]) == pathlib.Path(sidecar)


def test_sidecar_path_handles_case_and_non_jpg():
    assert storage.sidecar_path("/sd/REMEM0001.JPG") == "/sd/REMEM0001.remem"
    assert storage.sidecar_path("/sd/capture.png") == "/sd/capture.png.remem"


def test_list_sidecars_missing_dir_and_trailing_slash(tmp_path):
    assert storage.list_sidecars(str(tmp_path / "missing")) == []

    (tmp_path / "remem0002.remem").write_text("{}", encoding="utf-8")
    (tmp_path / "remem0001.remem").write_text("{}", encoding="utf-8")
    (tmp_path / "ignore.jpg").write_text("", encoding="utf-8")

    listed = storage.list_sidecars(str(tmp_path) + "/")
    assert len(listed) == 2
    assert not any("//" in p for p in listed)
    assert [pathlib.Path(p).name for p in listed] == ["remem0001.remem", "remem0002.remem"]


def test_load_rejects_bad_schema_or_missing_keys(tmp_path):
    bad_ver = tmp_path / "bad_ver.remem"
    bad_ver.write_text(
        json.dumps({"schema_version": 99, "photo_path": "a.jpg", "scene": {}, "motion": {}}),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="version"):
        storage.load(str(bad_ver))

    missing = tmp_path / "missing.remem"
    missing.write_text(
        json.dumps({"schema_version": storage.SCHEMA_VERSION, "photo_path": "a.jpg"}),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="Malformed"):
        storage.load(str(missing))


def test_save_writes_atomically_and_preserves_existing_on_failure(tmp_path, monkeypatch):
    photo = tmp_path / "remem0000.jpg"
    scene_v1 = {"columns": 2, "rows": 2, "luma": [1, 2, 3, 4], "chroma": [8, 8, 8, 8]}
    motion_v1 = {"samples": [[0, 0, 0], [1, 2, 3]]}
    sidecar = pathlib.Path(storage.save(str(photo), scene_v1, motion_v1))
    assert not (tmp_path / "remem0000.remem.tmp").exists()

    def fail_replace(src, dst):
        raise OSError("Simulated write error")

    monkeypatch.setattr(storage.os, "replace", fail_replace)
    with pytest.raises(OSError, match="Simulated"):
        storage.save(str(photo), {"columns": 2, "rows": 2, "luma": [9, 9, 9, 9], "chroma": [0, 0, 0, 0]}, motion_v1)

    assert not (tmp_path / "remem0000.remem.tmp").exists()
    assert storage.load(str(sidecar))["scene"] == scene_v1


def test_save_falls_back_when_os_replace_is_missing(tmp_path, monkeypatch):
    photo = tmp_path / "remem0001.jpg"
    scene_v1 = {"columns": 2, "rows": 2, "luma": [1, 2, 3, 4], "chroma": [8, 8, 8, 8]}
    scene_v2 = {"columns": 2, "rows": 2, "luma": [5, 6, 7, 8], "chroma": [1, 1, 1, 1]}
    motion = {"samples": [[0, 0, 0]]}

    sidecar = storage.save(str(photo), scene_v1, motion)
    monkeypatch.delattr(storage.os, "replace", raising=False)
    storage.save(str(photo), scene_v2, motion)

    assert not pathlib.Path(sidecar + ".tmp").exists()
    assert storage.load(sidecar)["scene"] == scene_v2


@pytest.mark.parametrize(
    "payload",
    [
        [],
        "corrupt",
        {"schema_version": True, "photo_path": "a.jpg", "scene": {"luma": [1], "chroma": [1]}, "motion": {"samples": [[0, 0, 0]]}},
        {"schema_version": 1, "photo_path": "", "scene": {"luma": [1], "chroma": [1]}, "motion": {"samples": [[0, 0, 0]]}},
        {"schema_version": 1, "photo_path": 123, "scene": {"luma": [1], "chroma": [1]}, "motion": {"samples": [[0, 0, 0]]}},
        {"schema_version": 1, "photo_path": "a.jpg", "scene": [], "motion": {"samples": [[0, 0, 0]]}},
        {"schema_version": 1, "photo_path": "a.jpg", "scene": {"luma": "bad", "chroma": [1]}, "motion": {"samples": [[0, 0, 0]]}},
        {"schema_version": 1, "photo_path": "a.jpg", "scene": {"luma": [1, 2], "chroma": [1]}, "motion": {"samples": [[0, 0, 0]]}},
        {"schema_version": 1, "photo_path": "a.jpg", "scene": {"luma": [True], "chroma": [1]}, "motion": {"samples": [[0, 0, 0]]}},
        {"schema_version": 1, "photo_path": "a.jpg", "scene": {"columns": 1, "rows": 2, "luma": [1], "chroma": [1]}, "motion": {"samples": [[0, 0, 0]]}},
        {"schema_version": 1, "photo_path": "a.jpg", "scene": {"luma": [1], "chroma": [1]}, "motion": []},
        {"schema_version": 1, "photo_path": "a.jpg", "scene": {"luma": [1], "chroma": [1]}, "motion": {"samples": []}},
        {"schema_version": 1, "photo_path": "a.jpg", "scene": {"luma": [1], "chroma": [1]}, "motion": {"samples": [[1, 2]]}},
        {"schema_version": 1, "photo_path": "a.jpg", "scene": {"luma": [1], "chroma": [1]}, "motion": {"samples": [[True, 0, 0]]}},
    ],
)
def test_load_rejects_corrupt_schema_types(tmp_path, payload):
    bad = tmp_path / "corrupt.remem"
    bad.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError):
        storage.load(str(bad))
