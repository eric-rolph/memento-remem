# RE:MEM novelty research note

Date researched: 2026-07-09 (public GitHub and official project material).

## Narrow claim

RE:MEM does **not** claim that no camera, art project, or research prototype has ever combined place, movement, and memory. The defensible claim is narrower:

> A targeted public-GitHub search found no project that combines an Adafruit MEMENTO's low-resolution visual fingerprint with an on-device accelerometer gesture to gate offline photo recall.

The product distinction is **scene-as-address + embodied reenactment** on a standalone CircuitPython camera. It is a creative retrieval ritual, not a security product or a generic rephotography app.

## Search scope

Targeted repository and code searches included these phrases and combinations:

- `RE:MEM`, `RE:MEM camera`, `RE:MEM photo`, `RE:MEM memento`;
- `Adafruit MEMENTO image similarity`, `Adafruit MEMENTO memory palace`;
- `memory palace camera`, `gesture password camera`, `camera unlock image similarity`;
- `image matching accelerometer camera`, `scene as a key camera`;
- `visual geocache`, and `optical dead drop`.

The public queries returned no direct implementation of the combined interaction. Search results are time-bound and incomplete by nature; private repositories, unindexed code, renamed projects, and work outside GitHub are out of scope.

## Nearest known work

| Work | What it does | Why RE:MEM is different |
| --- | --- | --- |
| [Adafruit's MEMENTO project directory](https://github.com/adafruit/Adafruit_Learning_System_Guides/tree/main/MEMENTO) | Basic camera, GIF/stop motion, timelapse, cloud/AI, remote, and other camera applications. | No scene-fingerprint plus gesture recall gate. |
| [Panorama Memento](https://github.com/dastels/Panorama_Memento) | Panorama capture on MEMENTO. | Captures a different image format; it does not make a place the retrieval address. |
| [Memento Cognitio](https://github.com/arpy8/memento-cognitio) | AI visual description and Bluetooth/TTS integration. | Its interaction is semantic description, rather than offline embodied recall. |
| [GhostViewer](https://ghostviewer.co.uk/) | Phone rephotography/alignment aid. | RE:MEM is not a rephotography tool: it uses a coarse private cue and a gesture to reveal a stored artifact. |
| [RecallSpace](https://apps.apple.com/us/app/recallspace/id6774547087) | ARKit spatial memory-palace experience. | RE:MEM is standalone, GPS-free, cloud-free, and constrained to MEMENTO's local hardware. |

## Hardware basis

The [official MEMENTO guide](https://learn.adafruit.com/adafruit-memento-camera-board?view=all) documents the camera, RGB565 live preview, 240×240 TFT, microSD storage, LIS3DH accelerometer, microphone-level sensor, buttons, buzzer, and CircuitPython workflow. The official [PyCamera library](https://github.com/adafruit/Adafruit_CircuitPython_PyCamera) exposes the live preview capture and accelerometer needed by this MVP.

The first build intentionally avoids full-resolution image analysis, cloud APIs, GPS, and ML. It keeps the on-device address to a tiny 12×9 luma/chroma fingerprint plus a compact accelerometer signature, leaving the full JPEG untouched until a reveal succeeds.
