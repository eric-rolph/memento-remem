# RE:MEM for Adafruit MEMENTO

RE:MEM is an offline, scene-addressed camera for the [Adafruit MEMENTO](https://learn.adafruit.com/adafruit-memento-camera-board). Instead of browsing a gallery, you return to a similar view and replay a short movement you made when you captured it. Only then does the camera reveal the photo.

It turns a MEMENTO into a small physical memory ritual:

```text
live scene ──> tiny visual fingerprint ┐
                                       ├─> .remem sidecar ──> saved JPEG
LIS3DH motion ─> two-second gesture ──┘

later: similar sightline + replayed gesture ──> reveal
```

This is a creative recall cue, not a password, encryption scheme, or access-control system. Anyone who can read the SD card can open the JPEGs and `.remem` JSON files.

## Why this is different

MEMENTO examples already cover capture, timelapse, GIF/stop motion, cloud uploads, AI descriptions, remotes, and panorama. RE:MEM combines its low-resolution RGB565 preview with the on-board LIS3DH accelerometer to make the **scene itself an offline address**. It needs no GPS, phone, cloud account, or machine-learning model.

The scoped novelty research is documented in [docs/novelty.md](docs/novelty.md). It found no public GitHub project implementing this exact MEMENTO interaction, while deliberately avoiding an unprovable claim of worldwide uniqueness.

## MVP interaction

1. Frame a place or object in the live view.
2. Tap **SHUTTER**. RE:MEM saves a coarse visual fingerprint, captures a JPEG, then asks you to make a deliberate two-second camera gesture.
3. Later, use **UP/DOWN** to choose a memory and press **SELECT**.
4. Point the camera at the original sightline. If it is similar enough, RE:MEM asks you to repeat its gesture.
5. A sufficiently close gesture reveals the JPEG briefly on the TFT.

The initial version saves JPEGs and sidecars directly at `/sd/rememNNNN.{jpg,remem}`. It uses 640×480 JPEG capture to keep the first on-device test responsive; change `CAPTURE_RESOLUTION` in [firmware/remem/app.py](firmware/remem/app.py) after validating RAM and SD performance on the actual unit.

## Hardware and firmware

- Adafruit MEMENTO Camera Board with a FAT16/FAT32 microSD card.
- CircuitPython 9.0.0 final or later. Verify the exact installed version before changing it; the current official board download page is the source of truth.
- The official MEMENTO starter-project libraries, including `adafruit_pycamera`. See [requirements-device.txt](requirements-device.txt) for the dependency list.

RE:MEM relies on CircuitPython's built-in `espcamera`, `displayio`, `jpegio`, `bitmaptools`, and `sdcardio` modules for the MEMENTO board build. It does not use Wi-Fi or store credentials.

## Install and deploy

Keep this Git repository on the PC. Treat `CIRCUITPY` as a deployment target, never as the repository itself.

1. Follow Adafruit's [CircuitPython installation guide](https://learn.adafruit.com/adafruit-memento-camera-board/install-circuitpython) and install the official MEMENTO starter bundle first.
2. Insert a FAT16/FAT32 SD card and confirm the stock camera example can capture a photo.
3. Connect the MEMENTO with a data-capable USB cable. Windows should mount a volume labelled `CIRCUITPY`.
4. From this project directory, run:

   ```powershell
   .\scripts\deploy.ps1
   ```

   The script copies `firmware/remem` to `CIRCUITPY/lib/remem` and writes `firmware/code.py` last, so CircuitPython reloads only after the support package is present. It also backs up any existing device `code.py` and `boot.py` into ignored `device-backups/` before overwriting `code.py`.

5. Open a serial console to read RE:MEM's startup messages and tune the scene and motion thresholds using real captures.

If no `CIRCUITPY` volume appears, do not deploy. Reconnect using a known data cable; if necessary, double-press reset to enter the `CAMERABOOT` bootloader before installing CircuitPython. Always back up the board before a firmware update.

## Local verification

The matching algorithms are dependency-free and host-tested. From the project root:

```powershell
python -m compileall -q firmware
python -m pytest -q
```

The tests cover motion-baseline removal, gesture mismatch rejection, brightness-normalized scene fingerprints, and scene mismatch rejection. They cannot validate camera buffers, the display, the SD card, or threshold feel without the physical MEMENTO.

## Design constraints and next steps

- The 12×9 fingerprint is deliberately coarse and will be sensitive to framing, large scene changes, and some lighting changes. It is a sightline cue, not computer vision.
- The two-second gesture matcher expects roughly the same timing. It intentionally rewards re-enactment over convenience.
- The values `SCENE_THRESHOLD = 68` and `MOTION_THRESHOLD = 72` are starting points, not calibrated claims. Tune them on this particular camera after deployment.

Likely next iterations:

- capture several reference fingerprints per memory for lighting tolerance;
- add a non-recording microphone-amplitude cue;
- show an abstract, privacy-preserving memory glyph before the reveal;
- support a short typed or QR-encoded note as the revealed payload; and
- add an export tool that creates a visual field journal from the JPEG/sidecar pairs.

## License

MIT. See [LICENSE](LICENSE).
