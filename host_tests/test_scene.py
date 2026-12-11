import pathlib
import sys

FIRMWARE = pathlib.Path(__file__).parents[1] / "firmware"
sys.path.insert(0, str(FIRMWARE))

from remem import scene


class FakeBitmap:
    def __init__(self, width, height, pixel_at):
        self.width = width
        self.height = height
        self._pixel_at = pixel_at

    def __getitem__(self, position):
        return self._pixel_at(*position)


def rgb565(red, green, blue):
    return ((red & 0x1F) << 11) | ((green & 0x3F) << 5) | (blue & 0x1F)


def checker(brightness=0):
    def pixel_at(x_value, y_value):
        light = 25 if ((x_value // 8) + (y_value // 8)) % 2 else 5
        value = max(0, min(31, light + brightness))
        return rgb565(value, min(63, value * 2), 31 - value)

    return FakeBitmap(120, 90, pixel_at)


def vertical_bands():
    def pixel_at(x_value, _y_value):
        value = 28 if (x_value // 10) % 2 else 2
        return rgb565(value, min(63, value * 2), value)

    return FakeBitmap(120, 90, pixel_at)


def test_same_scene_scores_perfectly():
    reference = scene.fingerprint(checker())
    replay = scene.fingerprint(checker())

    assert scene.compare(reference, replay)["similarity"] == 100
    assert scene.matches(reference, replay)


def test_global_brightness_shift_remains_recognizable():
    reference = scene.fingerprint(checker())
    replay = scene.fingerprint(checker(brightness=4))

    assert scene.compare(reference, replay)["similarity"] >= scene.DEFAULT_MATCH_THRESHOLD


def test_different_scene_is_rejected():
    reference = scene.fingerprint(checker())
    different = scene.fingerprint(vertical_bands())

    assert scene.compare(reference, different)["similarity"] < scene.DEFAULT_MATCH_THRESHOLD


def test_scene_validation_and_mismatch_shapes():
    try:
        scene.fingerprint(checker(), columns=1, rows=2)
    except ValueError as err:
        assert "2x2" in str(err)
    else:
        raise AssertionError("Expected ValueError for grid smaller than 2x2")

    fp_a = scene.fingerprint(checker(), columns=4, rows=4)
    fp_b = scene.fingerprint(checker(), columns=6, rows=4)
    assert scene.compare(fp_a, fp_b)["similarity"] == 0
    assert scene.compare({}, fp_a)["similarity"] == 0
