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


def save(photo_path, scene, motion):
    """Write one JSON sidecar and return its path."""
    path = sidecar_path(photo_path)
    record = {
        "schema_version": SCHEMA_VERSION,
        "photo_path": photo_path,
        "scene": scene,
        "motion": motion,
    }
    with open(path, "w") as handle:
        json.dump(record, handle)
    return path


def load(path):
    """Load and minimally validate a RE:MEM sidecar."""
    with open(path, "r") as handle:
        record = json.load(handle)
    if record.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("Unsupported RE:MEM sidecar version")
    for key in ("photo_path", "scene", "motion"):
        if key not in record:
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
