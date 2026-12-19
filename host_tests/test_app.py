import importlib
import pathlib
import sys
import types

FIRMWARE = pathlib.Path(__file__).parents[1] / "firmware"
sys.path.insert(0, str(FIRMWARE))


def _rgb565(red, green, blue):
    return ((red & 0x1F) << 11) | ((green & 0x3F) << 5) | (blue & 0x1F)


class FakeFrame:
    width = 24
    height = 18

    def __getitem__(self, pos):
        x_val, y_val = pos
        return _rgb565((x_val * 3) % 31, (y_val * 3) % 63, 12)


class FakePyCamera:
    def __init__(self, tmp_path):
        self.tmp_path = tmp_path
        self.mode = 0
        self.resolution = 0
        self.led_level = 0
        self.led_color = 0
        self.effect = 0
        self.display = types.SimpleNamespace(width=240, height=240)
        self.accel = types.SimpleNamespace(acceleration=(0.0, 9.8, 0.0))
        self.shutter = types.SimpleNamespace(fell=False, short_count=0)
        self.select = types.SimpleNamespace(fell=False)
        self.up = types.SimpleNamespace(fell=False)
        self.down = types.SimpleNamespace(fell=False)
        self.card_detect = types.SimpleNamespace(fell=False, rose=False)
        self.last_saved_filename = None
        self.messages = []
        self.tones = []
        self.preview_calls = 0
        self.capture_calls = 0
        self.unmount_calls = 0
        self.mount_calls = 0
        self.preview_frame = FakeFrame()
        self.capture_error = None
        self.create_file_on_capture = True
        self.next_capture_name = "remem0000.jpg"

    def continuous_capture(self):
        self.preview_calls += 1
        return self.preview_frame

    def capture_jpeg(self, filename_prefix="remem"):
        self.capture_calls += 1
        if self.capture_error is not None:
            raise self.capture_error
        if not self.create_file_on_capture:
            self.last_saved_filename = None
            return
        target = self.tmp_path / self.next_capture_name
        target.write_bytes(b"FAKEJPEG")
        self.last_saved_filename = str(target)

    def display_message(self, text, color=0xFFFFFF):
        self.messages.append(text)

    def live_preview_mode(self):
        pass

    def tone(self, freq, duration):
        self.tones.append((freq, duration))

    def unmount_sd_card(self):
        self.unmount_calls += 1

    def mount_sd_card(self):
        self.mount_calls += 1


def _load_app(monkeypatch, tmp_path):
    fake_pycam_instance = FakePyCamera(tmp_path)
    fake_pycamera_mod = types.ModuleType("adafruit_pycamera")
    fake_pycamera_mod.PyCamera = lambda: fake_pycam_instance

    fake_displayio = types.ModuleType("displayio")
    fake_displayio.Bitmap = object
    fake_jpegio = types.ModuleType("jpegio")
    fake_jpegio.JpegDecoder = object

    monkeypatch.setitem(sys.modules, "adafruit_pycamera", fake_pycamera_mod)
    monkeypatch.setitem(sys.modules, "displayio", fake_displayio)
    monkeypatch.setitem(sys.modules, "jpegio", fake_jpegio)
    sys.modules.pop("remem.viewer", None)
    sys.modules.pop("remem.app", None)

    app_mod = importlib.import_module("remem.app")
    now = [0.0]

    def fake_monotonic():
        now[0] += 0.01
        return now[0]

    monkeypatch.setattr(app_mod.time, "monotonic", fake_monotonic)
    monkeypatch.setattr(app_mod.time, "sleep", lambda s: now.__setitem__(0, now[0] + s))
    return app_mod, fake_pycam_instance


def test_capture_distinguishes_preview_failure_from_missing_sd(monkeypatch, tmp_path):
    app_mod, pycam = _load_app(monkeypatch, tmp_path)
    monkeypatch.setattr(app_mod.storage, "list_sidecars", lambda: [])
    remem = app_mod.RememApp()

    # 1. Preview unavailable -> NO PREVIEW (not NEED SD CARD) and capture_jpeg skipped
    pycam.preview_frame = None
    remem.capture_memory()
    assert "NO PREVIEW" in pycam.messages
    assert "NEED SD CARD" not in pycam.messages
    assert pycam.capture_calls == 0

    # 2. Missing SD card -> NEED SD CARD
    pycam.messages.clear()
    pycam.preview_frame = FakeFrame()
    pycam.capture_error = RuntimeError("No SD Card inserted")
    remem.capture_memory()
    assert "NEED SD CARD" in pycam.messages


def test_capture_cleans_up_orphaned_jpg_if_storage_save_fails(monkeypatch, tmp_path):
    app_mod, pycam = _load_app(monkeypatch, tmp_path)
    monkeypatch.setattr(app_mod.storage, "list_sidecars", lambda: [])
    remem = app_mod.RememApp()

    # Create a prior saved photo whose path remains in last_saved_filename
    prior_jpg = tmp_path / "prior.jpg"
    prior_jpg.write_bytes(b"KEEP")
    pycam.last_saved_filename = str(prior_jpg)

    # Failing capture_jpeg must NOT remove prior_jpg
    pycam.capture_error = RuntimeError("No SD card")
    remem.capture_memory()
    assert prior_jpg.exists()

    # Successful capture_jpeg followed by failing storage.save must remove new orphan jpg
    pycam.capture_error = None
    pycam.next_capture_name = "orphan.jpg"

    def fail_save(*_args, **_kwargs):
        raise OSError("SD write error")

    monkeypatch.setattr(app_mod.storage, "save", fail_save)
    remem.capture_memory()

    assert not (tmp_path / "orphan.jpg").exists()
    assert prior_jpg.exists()
    assert "SAVE FAILED" in pycam.messages


def test_recall_checks_photo_exists_before_scene_and_gesture(monkeypatch, tmp_path):
    app_mod, pycam = _load_app(monkeypatch, tmp_path)
    from remem import motion, scene, storage

    missing_jpg = tmp_path / "missing.jpg"
    sidecar = storage.save(
        str(missing_jpg),
        scene.fingerprint(FakeFrame()),
        motion.make_signature([(0.0, 9.8, 0.0)]),
    )
    monkeypatch.setattr(app_mod.storage, "list_sidecars", lambda: [sidecar])
    remem = app_mod.RememApp()
    remem.refresh_memories()

    gesture_called = False
    monkeypatch.setattr(remem, "_record_gesture", lambda: (_ for _ in ()).throw(AssertionError("gesture should not run")))
    monkeypatch.setattr(app_mod, "show_photo", lambda *_a, **_k: (_ for _ in ()).throw(AssertionError("show_photo should not run")))

    remem.recall_selected()
    assert pycam.preview_calls == 0
    assert not gesture_called
    assert "PHOTO MISSING" in pycam.messages


def test_recall_handles_card_hotplug_events_from_viewer(monkeypatch, tmp_path):
    app_mod, pycam = _load_app(monkeypatch, tmp_path)
    from remem import motion, scene, storage

    jpg = tmp_path / "remem0000.jpg"
    jpg.write_bytes(b"JPEG")
    sidecar = storage.save(
        str(jpg),
        scene.fingerprint(FakeFrame()),
        motion.make_signature([(0.0, 9.8, 0.0)] * app_mod.GESTURE_SAMPLES),
    )
    monkeypatch.setattr(app_mod.storage, "list_sidecars", lambda: [sidecar])
    remem = app_mod.RememApp()
    remem.refresh_memories()

    monkeypatch.setattr(app_mod, "show_photo", lambda *_a, **_k: "removed")
    remem.recall_selected()
    assert pycam.unmount_calls == 1
    assert remem.memories == []
    assert "SD REMOVED" in pycam.messages

    remem.memories = [sidecar]
    monkeypatch.setattr(app_mod, "show_photo", lambda *_a, **_k: "inserted")
    remem.recall_selected()
    assert pycam.mount_calls == 1
    assert remem.memories == [sidecar]
    assert "SD READY" in pycam.messages
