# SPDX-License-Identifier: MIT
"""RE:MEM application flow for the Adafruit MEMENTO camera."""

import gc
import os
import time

import adafruit_pycamera

from remem import motion, scene, storage
from remem.viewer import show_photo

CAPTURE_RESOLUTION = 2  # 640x480; JPEG is saved while preview remains low resolution.
GESTURE_SECONDS = 2.0
GESTURE_SAMPLES = 25
SCENE_THRESHOLD = 68
MOTION_THRESHOLD = 72


def _file_exists(path):
    try:
        os.stat(path)
        return True
    except OSError:
        return False


class RememApp:
    """A compact, offline scene-and-gesture recall loop."""

    def __init__(self):
        self.pycam = adafruit_pycamera.PyCamera()
        self.pycam.mode = 0
        self.pycam.resolution = CAPTURE_RESOLUTION
        self.pycam.led_level = 1
        self.pycam.led_color = 0
        self.pycam.effect = 0
        self.memories = []
        self.selected_index = 0

    def refresh_memories(self):
        self.memories = storage.list_sidecars()
        if self.memories:
            self.selected_index %= len(self.memories)
        else:
            self.selected_index = 0

    def _message(self, text, color=0xFFFFFF, pause=0.0):
        print(text.replace("\n", " / "))
        self.pycam.display_message(text, color=color)
        if pause:
            time.sleep(pause)

    def _record_gesture(self):
        """Record a fixed-duration gesture in the current camera coordinate frame."""
        samples = []
        interval = GESTURE_SECONDS / GESTURE_SAMPLES
        start = time.monotonic()
        for index in range(GESTURE_SAMPLES):
            x_value, y_value, z_value = self.pycam.accel.acceleration
            samples.append((x_value, y_value, z_value))
            deadline = start + ((index + 1) * interval)
            while time.monotonic() < deadline:
                time.sleep(0.01)
        return motion.make_signature(samples)

    def _preview_fingerprint(self):
        frame = self.pycam.continuous_capture()
        if frame is None:
            raise RuntimeError("Camera preview frame unavailable")
        return scene.fingerprint(frame)

    def capture_memory(self):
        """Enroll the framed scene, then a deliberate two-second gesture."""
        photo_path = None
        saved = False
        try:
            self._message("ANCHORING\nSCENE", color=0x00DDEE)
            scene_signature = self._preview_fingerprint()
            self._message("CAPTURING\nPHOTO", color=0x00DDEE)
            self.pycam.capture_jpeg(filename_prefix="remem")
            photo_path = self.pycam.last_saved_filename
            if not photo_path:
                raise RuntimeError("JPEG capture did not create a file")

            self.pycam.live_preview_mode()
            self._message("SIGN IT\nMOVE 2 SEC", color=0xFFD000)
            self.pycam.tone(720, 0.06)
            motion_signature = self._record_gesture()
            storage.save(photo_path, scene_signature, motion_signature)
            saved = True
            self.refresh_memories()
            self.selected_index = len(self.memories) - 1
            self.pycam.tone(1200, 0.08)
            self.pycam.tone(1600, 0.08)
            self._message("RE:MEM\nSAVED", color=0x00DD44, pause=0.7)
        except RuntimeError as error:
            print("Capture failed:", error)
            message = str(error).lower()
            if "preview" in message:
                self._message("NO PREVIEW", color=0xFF3030, pause=1.2)
            elif "sd" in message or "card" in message or "did not create a file" in message:
                self._message("NEED SD CARD", color=0xFF3030, pause=1.2)
            else:
                self._message("SAVE FAILED", color=0xFF3030, pause=1.2)
        except Exception as error:  # Hardware failures should leave a readable on-device trace.
            print("Capture failed:", repr(error))
            self._message("SAVE FAILED", color=0xFF3030, pause=1.2)
        finally:
            if photo_path and not saved:
                try:
                    os.remove(photo_path)
                except OSError:
                    pass
            gc.collect()
            self.pycam.live_preview_mode()

    def recall_selected(self):
        """Reveal the selected photo only after scene and gesture checks both pass."""
        if not self.memories:
            self._message("NO RE:MEMS\nSHUTTER: SAVE", color=0xFFD000, pause=1.0)
            self.pycam.live_preview_mode()
            return

        try:
            record = storage.load(self.memories[self.selected_index])
            photo_path = record["photo_path"]
            if not _file_exists(photo_path):
                self._message("PHOTO MISSING", color=0xFF3030, pause=1.0)
                return

            self._message("FIND THE\nSIGHTLINE", color=0x00DDEE)
            live_scene = self._preview_fingerprint()
            scene_result = scene.compare(record["scene"], live_scene)
            print("Scene similarity:", scene_result["similarity"])
            if scene_result["similarity"] < SCENE_THRESHOLD:
                self.pycam.tone(180, 0.16)
                self._message("NOT HERE\n%03d%%" % scene_result["similarity"], color=0xFF3030, pause=1.0)
                return

            self._message("REPEAT\nTHE SIGN", color=0xFFD000)
            self.pycam.tone(720, 0.06)
            live_motion = self._record_gesture()
            motion_result = motion.compare(record["motion"], live_motion)
            print("Motion similarity:", motion_result["similarity"])
            if motion_result["similarity"] < MOTION_THRESHOLD:
                self.pycam.tone(180, 0.16)
                self._message("SIGN NO\n%03d%%" % motion_result["similarity"], color=0xFF3030, pause=1.0)
                return

            self.pycam.tone(1100, 0.06)
            self.pycam.tone(1600, 0.10)
            self._message("REMEMBERED", color=0x00DD44, pause=0.25)
            card_event = show_photo(self.pycam, photo_path)
            if card_event == "removed":
                self._on_card_removed()
            elif card_event == "inserted":
                self._on_card_inserted()
        except RuntimeError as error:
            print("Recall failed:", error)
            if "preview" in str(error).lower():
                self._message("NO PREVIEW", color=0xFF3030, pause=1.0)
            else:
                self._message("READ FAILED", color=0xFF3030, pause=1.0)
        except Exception as error:
            print("Recall failed:", repr(error))
            self._message("READ FAILED", color=0xFF3030, pause=1.0)
        finally:
            gc.collect()
            self.pycam.live_preview_mode()

    def _on_card_removed(self):
        print("SD card removed")
        self.pycam.unmount_sd_card()
        self.memories = []
        self.selected_index = 0
        self._message("SD REMOVED", color=0xFF3030, pause=0.5)

    def _on_card_inserted(self):
        print("SD card inserted")
        self._message("MOUNTING\nSD", color=0xFFFFFF)
        try:
            self.pycam.mount_sd_card()
            self.refresh_memories()
            self._message("SD READY", color=0x00DD44, pause=0.4)
        except OSError as error:
            print("SD mount failed:", error)
            self._message("SD FAILED", color=0xFF3030, pause=0.8)

    def _select_next(self, step):
        if not self.memories:
            self.pycam.tone(180, 0.05)
            return
        self.selected_index = (self.selected_index + step) % len(self.memories)
        position = self.selected_index + 1
        self.pycam.tone(560, 0.03)
        self._message("RE:MEM\n%02d / %02d" % (position, len(self.memories)), color=0x00DDEE, pause=0.35)
        self.pycam.live_preview_mode()

    def run(self):
        self.refresh_memories()
        self.pycam.live_preview_mode()
        self._message("RE:MEM\nSHUTTER: SAVE", color=0x00DDEE, pause=0.8)
        self.pycam.live_preview_mode()

        while True:
            frame = self.pycam.continuous_capture()
            if frame is not None:
                self.pycam.blit(frame)
            self.pycam.keys_debounce()

            if self.pycam.shutter.short_count:
                self.capture_memory()
            elif self.pycam.up.fell:
                self._select_next(-1)
            elif self.pycam.down.fell:
                self._select_next(1)
            elif self.pycam.select.fell:
                self.recall_selected()

            if self.pycam.card_detect.fell:
                self._on_card_removed()
                self.pycam.live_preview_mode()
            elif self.pycam.card_detect.rose:
                self._on_card_inserted()
                self.pycam.live_preview_mode()


def run():
    """Construct and run the device application."""
    RememApp().run()
