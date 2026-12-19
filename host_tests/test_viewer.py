import importlib
import pathlib
import sys
import types

FIRMWARE = pathlib.Path(__file__).parents[1] / "firmware"
sys.path.insert(0, str(FIRMWARE))


def _load_viewer_with_mocks(monkeypatch, open_size=(640, 480)):
    calls = {"open": [], "decode": [], "filled": [], "blitted": [], "events": []}

    class FakeBitmap:
        def __init__(self, width, height, value_count):
            self.width = width
            self.height = height
            self.value_count = value_count
            calls["events"].append(("bitmap", value_count))

        def fill(self, color):
            calls["filled"].append(color)

    class FakeJpegDecoder:
        def open(self, path):
            calls["open"].append(path)
            return open_size

        def decode(self, bitmap, **kwargs):
            calls["decode"].append((bitmap.width, bitmap.height, kwargs))

    fake_displayio = types.ModuleType("displayio")
    fake_displayio.Bitmap = FakeBitmap
    fake_jpegio = types.ModuleType("jpegio")
    fake_jpegio.JpegDecoder = FakeJpegDecoder

    monkeypatch.setitem(sys.modules, "displayio", fake_displayio)
    monkeypatch.setitem(sys.modules, "jpegio", fake_jpegio)
    sys.modules.pop("remem.viewer", None)

    viewer = importlib.import_module("remem.viewer")

    return viewer, calls


def test_fit_scales_and_centers_landscape_640x480_onto_240x240(monkeypatch):
    viewer, _ = _load_viewer_with_mocks(monkeypatch)
    bitmap = types.SimpleNamespace(width=240, height=240)

    scale, x_val, y_val, src_x, src_y = viewer._fit(bitmap, 640, 480)

    # 640 >> 2 == 160, 480 >> 2 == 120 -> fits centered in 240x240
    assert scale == 2
    assert (x_val, y_val) == (40, 60)
    assert (src_x, src_y) == (0, 0)


def test_fit_caps_scale_at_3_and_crops_large_image(monkeypatch):
    viewer, _ = _load_viewer_with_mocks(monkeypatch)
    bitmap = types.SimpleNamespace(width=240, height=240)

    # 2560 >> 3 == 320 (> 240), 1920 >> 3 == 240
    scale, x_val, y_val, src_x, src_y = viewer._fit(bitmap, 2560, 1920)

    assert scale == 3
    assert (x_val, y_val) == (0, 0)
    assert (src_x, src_y) == (40, 0)


def test_show_photo_unpacks_width_height_from_jpeg_decoder(monkeypatch):
    viewer, calls = _load_viewer_with_mocks(monkeypatch, open_size=(640, 480))

    class FakePycam:
        display = types.SimpleNamespace(width=240, height=240)
        shutter = types.SimpleNamespace(fell=True)
        select = types.SimpleNamespace(fell=False)

        def blit(self, bitmap, y_offset=0):
            calls["blitted"].append((bitmap.width, bitmap.height, y_offset))

        def keys_debounce(self):
            pass

    viewer.show_photo(FakePycam(), "/sd/remem0000.jpg", seconds=1)

    assert calls["open"] == ["/sd/remem0000.jpg"]
    assert calls["filled"] == [0]
    assert calls["blitted"] == [(240, 240, 0)]
    assert calls["decode"] == [
        (240, 240, {"x": 40, "y": 60, "x1": 0, "y1": 0, "scale": 2})
    ]


def test_show_photo_uses_65536_colors_and_collects_gc_before_bitmap(monkeypatch):
    viewer, calls = _load_viewer_with_mocks(monkeypatch)
    monkeypatch.setattr(viewer.gc, "collect", lambda: calls["events"].append(("gc",)))

    class FakePycam:
        display = types.SimpleNamespace(width=240, height=240)
        shutter = types.SimpleNamespace(fell=True)
        select = types.SimpleNamespace(fell=False)

        def blit(self, bitmap, y_offset=0):
            pass

        def keys_debounce(self):
            pass

    result = viewer.show_photo(FakePycam(), "/sd/remem0000.jpg", seconds=1)

    assert result is None
    assert calls["events"][0] == ("gc",)
    assert calls["events"][1] == ("bitmap", 65536)
    assert calls["events"][-1] == ("gc",)


def test_show_photo_surfaces_card_detect_edges(monkeypatch):
    viewer, _ = _load_viewer_with_mocks(monkeypatch)

    for fell, rose, expected in [(True, False, "removed"), (False, True, "inserted")]:
        class FakePycam:
            display = types.SimpleNamespace(width=240, height=240)
            shutter = types.SimpleNamespace(fell=False)
            select = types.SimpleNamespace(fell=False)
            card_detect = types.SimpleNamespace(fell=fell, rose=rose)

            def blit(self, bitmap, y_offset=0):
                pass

            def keys_debounce(self):
                pass

        assert viewer.show_photo(FakePycam(), "/sd/remem0000.jpg", seconds=1) == expected
