import pathlib
import sys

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
