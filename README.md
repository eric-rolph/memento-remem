# RE:MEM for Adafruit MEMENTO

RE:MEM turns the [Adafruit MEMENTO](https://learn.adafruit.com/adafruit-memento-camera-board) camera board into a camera that shows a photo again only when you go back to the same view and repeat a short movement.

There is no gallery to browse. The view and your two-second gesture are the way back to each photo, which makes looking at one a small physical memory ritual.

- **Fully offline.** It needs no phone, GPS, cloud account or machine-learning model, and it doesn't use Wi-Fi or store credentials.
- **Nothing to wire.** You need the MEMENTO, a microSD card and a USB data cable.

> [!NOTE]
> This is a creative recall cue, not a password, encryption or access control. Anyone who can read the SD card can open the JPEG photos and the `.remem` files, which are plain JSON.

## How to use it

**Save a memory**

1. Frame a place or object in the live view.
2. Tap **SHUTTER**. The camera records a coarse fingerprint of the view and takes the photo.
3. When the screen says `SIGN IT / MOVE 2 SEC`, make a deliberate two-second movement with the camera.

**Bring it back**

1. Choose a memory with **UP** or **DOWN**.
2. Point the camera at the original view **first**, then press **SELECT**. It checks the view straight away.
3. If the view is similar enough, the screen says `REPEAT / THE SIGN`. Repeat your movement with about the same timing.
4. A close enough match shows the photo for 4 seconds. Press **SHUTTER** or **SELECT** to close it sooner.

Each memory is two files on the card: `/sd/rememNNNN.jpg` is the photo, and `/sd/rememNNNN.remem` holds its view fingerprint and gesture.

## What you need

- Adafruit MEMENTO Camera Board
- A microSD card formatted as FAT16 or FAT32
- A USB cable that carries data, not only power
- CircuitPython 9.0.0 or later, a final release
- Adafruit's MEMENTO starter bundle, which includes `adafruit_pycamera`. [requirements-device.txt](requirements-device.txt) lists every library

RE:MEM also uses `espcamera`, `displayio`, `jpegio`, `bitmaptools` and `sdcardio`, which are built into CircuitPython for this board.

## Install

The deploy script is for Windows PowerShell. Keep this repository on your PC and treat the `CIRCUITPY` drive as a copy target, never as the repository itself. Back up the board before you update its firmware.

1. Follow Adafruit's [CircuitPython installation guide](https://learn.adafruit.com/adafruit-memento-camera-board/install-circuitpython), then install the MEMENTO starter bundle.
2. Insert the SD card and check that Adafruit's own camera example can take a photo.
3. Connect the board by USB. Windows should show a drive called `CIRCUITPY`.
4. From this project folder, run:

   ```powershell
   .\scripts\deploy.ps1
   ```

5. Open a serial console to see the start-up messages and the match scores.

The script first backs up the board's `code.py` and `boot.py` to `device-backups/`, which Git ignores. It then copies `firmware/remem` to `lib/remem` and writes `code.py` last, so the board restarts only when everything is in place. If it picks the wrong drive, add `-DriveLetter E` with your own letter. On macOS or Linux, copy the same files by hand, `firmware/code.py` last.

## If something goes wrong

| What you see | What to do |
| --- | --- |
| No `CIRCUITPY` drive | Don't deploy. Try a known data cable. If that fails, double-press reset to enter the `CAMERABOOT` bootloader, then install CircuitPython |
| `NEED SD CARD` or `SD FAILED` | Check that the card is in and formatted as FAT16 or FAT32 |
| `NO RE:MEMS` | Nothing is saved on this card yet. Tap SHUTTER to save one |
| `NOT HERE` and a percentage | The view scored below 68. Match the original framing and light more closely |
| `SIGN NO` and a percentage | The movement scored below 72. Repeat it with the same shape and timing |
| `PHOTO MISSING` | The `.remem` file is there but its JPEG isn't |
| `SAVE FAILED`, `READ FAILED` or `NO PREVIEW` | Read the full error in the serial console |

## Tuning

These settings are at the top of [firmware/remem/app.py](firmware/remem/app.py).

| To change | Setting | Now |
| --- | --- | --- |
| How closely the view must match | `SCENE_THRESHOLD` | `68` out of 100 |
| How closely the movement must match | `MOTION_THRESHOLD` | `72` out of 100 |
| Photo size | `CAPTURE_RESOLUTION` | `2`, which is 640×480 |

The two thresholds are starting points, not calibrated values. Tune them with real captures on your own camera. The small photo size keeps the first on-device test quick. Check memory and SD card speed before you raise it.

**What to expect:** the 12×9 fingerprint is deliberately coarse. It allows for overall brightness, but it is sensitive to framing, big changes in the scene and some lighting changes. It is a cue for the view, not computer vision. The gesture check expects roughly the same timing, so it rewards re-enactment over convenience.

## Why this is different

MEMENTO examples already cover capture, timelapse, GIF and stop motion, cloud uploads, AI descriptions, remotes and panorama. RE:MEM combines the low-resolution preview with the on-board LIS3DH motion sensor, so the **scene itself becomes an offline address**.

A search in July 2026 found no public GitHub project with this exact MEMENTO interaction. That is not a claim that nobody has done it anywhere. See [docs/novelty.md](docs/novelty.md) for the search and its limits.

## Development

The matching code has no dependencies, so its tests run on a PC. You need Python and `pytest`.

```powershell
python -m compileall -q firmware
python -m pytest -q
```

The tests cover the view and gesture matching, `.remem` files, photo viewing and the app flow with stand-in hardware. They can't check the real camera, display, SD card or how the thresholds feel.

**Likely next steps**

- Several view fingerprints per memory, to cope better with lighting
- A microphone-level cue that doesn't record sound
- An abstract memory glyph before the reveal that keeps the photo private
- A short typed or QR-encoded note as the thing revealed
- An export tool that makes a visual field journal from the photos and their `.remem` files

## License

MIT. See [LICENSE](LICENSE).
