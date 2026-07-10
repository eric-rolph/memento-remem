import pathlib
import sys

FIRMWARE = pathlib.Path(__file__).parents[1] / "firmware"
sys.path.insert(0, str(FIRMWARE))

from remem import motion


def gesture(offset=0.0, direction=1.0):
    return [
        (offset + direction * 0.0, 9.8, 0.0),
        (offset + direction * 0.4, 9.8, 0.2),
        (offset + direction * 1.1, 9.6, 0.6),
        (offset + direction * 2.0, 9.2, 1.1),
        (offset + direction * 1.0, 9.5, 0.4),
        (offset + direction * 0.2, 9.8, 0.1),
    ]


def test_same_gesture_with_resting_offset_matches():
    reference = motion.make_signature(gesture())
    replay = motion.make_signature(gesture(offset=3.5))

    result = motion.compare(reference, replay)

    assert result["similarity"] == 100
    assert motion.matches(reference, replay)


def test_opposite_gesture_does_not_match():
    reference = motion.make_signature(gesture())
    opposite = motion.make_signature(gesture(direction=-1.0))

    result = motion.compare(reference, opposite)

    assert result["similarity"] < motion.DEFAULT_MATCH_THRESHOLD
    assert not motion.matches(reference, opposite)


def test_empty_gesture_is_rejected():
    try:
        motion.make_signature([])
    except ValueError as error:
        assert "at least one" in str(error)
    else:
        raise AssertionError("Expected a ValueError for an empty gesture")
