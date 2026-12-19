# SPDX-License-Identifier: MIT
"""SD-card persistence for RE:MEM sidecar records."""

import json
import os

SCHEMA_VERSION = 1
PHOTO_EXTENSION = ".jpg"
SIDECAR_EXTENSION = ".remem"


def sidecar_path(photo_path):
    """Return the metadata filename beside a captured JPEG."""
    if photo_path.lower().endswith(PHOTO_EXTENSION):
        return photo_path[: -len(PHOTO_EXTENSION)] + SIDECAR_EXTENSION
    return photo_path + SIDECAR_EXTENSION


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def save(photo_path, scene, motion):
    """Atomically write one JSON sidecar and return its path."""
    path = sidecar_path(photo_path)
    record = {
        "schema_version": SCHEMA_VERSION,
        "photo_path": photo_path,
        "scene": scene,
        "motion": motion,
    }
    tmp_path = path + ".tmp"
    try:
        with open(tmp_path, "w") as handle:
            json.dump(record, handle)
            handle.flush()
            if hasattr(os, "fsync"):
                try:
                    os.fsync(handle.fileno())
                except (AttributeError, OSError):
                    pass
        if hasattr(os, "replace"):
            os.replace(tmp_path, path)
        else:
            try:
                os.remove(path)
            except OSError:
                pass
            os.rename(tmp_path, path)
    except Exception:
        try:
            os.remove(tmp_path)
        except OSError:
            pass
        raise
    return path


def load(path):
    """Load and validate a RE:MEM sidecar."""
    with open(path, "r") as handle:
        record = json.load(handle)
    if not isinstance(record, dict):
        raise ValueError("Malformed RE:MEM sidecar")
    version = record.get("schema_version")
    if not _is_int(version) or version != SCHEMA_VERSION:
        raise ValueError("Unsupported RE:MEM sidecar version")
    for key in ("photo_path", "scene", "motion"):
        if key not in record:
            raise ValueError("Malformed RE:MEM sidecar")

    photo_path = record["photo_path"]
    scene = record["scene"]
    motion = record["motion"]
    if not isinstance(photo_path, str) or not photo_path:
        raise ValueError("Malformed RE:MEM sidecar")
    if not isinstance(scene, dict) or not isinstance(motion, dict):
        raise ValueError("Malformed RE:MEM sidecar")

    luma = scene.get("luma")
    chroma = scene.get("chroma")
    if not isinstance(luma, list) or not isinstance(chroma, list):
        raise ValueError("Malformed RE:MEM sidecar")
    if not luma or len(luma) != len(chroma):
        raise ValueError("Malformed RE:MEM sidecar")
    if not all(_is_int(v) for v in luma) or not all(_is_int(v) for v in chroma):
        raise ValueError("Malformed RE:MEM sidecar")
    if "columns" in scene and (not _is_int(scene["columns"]) or scene["columns"] < 2):
        raise ValueError("Malformed RE:MEM sidecar")
    if "rows" in scene and (not _is_int(scene["rows"]) or scene["rows"] < 2):
        raise ValueError("Malformed RE:MEM sidecar")

    samples = motion.get("samples")
    if not isinstance(samples, list) or not samples:
        raise ValueError("Malformed RE:MEM sidecar")
    for sample in samples:
        if not isinstance(sample, list) or len(sample) != 3 or not all(_is_number(v) for v in sample):
            raise ValueError("Malformed RE:MEM sidecar")

    return record


def list_sidecars(directory="/sd"):
    """Return sorted sidecars available on the mounted SD card."""
    try:
        names = os.listdir(directory)
    except OSError:
        return []
    base = directory.rstrip("/\\")
    paths = []
    for name in names:
        if name.lower().endswith(SIDECAR_EXTENSION):
            paths.append((base + "/" + name) if base else name)
    paths.sort()
    return paths
