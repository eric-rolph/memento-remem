# SPDX-License-Identifier: MIT
"""Low-resolution scene fingerprints for the MEMENTO RGB565 live preview.

These fingerprints are intentionally coarse.  They help the camera recognize
that it has returned to a similar sightline without retaining another photo.
They are not facial recognition, object recognition, or a security control.
"""

FINGERPRINT_VERSION = 1
DEFAULT_COLUMNS = 12
DEFAULT_ROWS = 9
DEFAULT_MATCH_THRESHOLD = 68


def _clamp(value, lower, upper):
    return max(lower, min(upper, value))


def _rgb565_parts(pixel):
    return ((pixel >> 11) & 0x1F, (pixel >> 5) & 0x3F, pixel & 0x1F)


def _luma_and_chroma(pixel):
    """Approximate luma and red/blue chroma from one RGB565 pixel."""
    red, green, blue = _rgb565_parts(pixel)
    # Keep the calculation integer-only: CircuitPython can execute it cheaply.
    luma = ((red * 8 * 77) + (green * 4 * 150) + (blue * 8 * 29)) // 256
    chroma = (red * 8) - (blue * 8)
    return (luma, chroma)


def _sample_positions(width, height, columns, rows):
    positions = []
    for row in range(rows):
        y_value = min(height - 1, ((row * 2 + 1) * height) // (rows * 2))
        for column in range(columns):
            x_value = min(width - 1, ((column * 2 + 1) * width) // (columns * 2))
            positions.append((x_value, y_value))
    return positions


def fingerprint(bitmap, columns=DEFAULT_COLUMNS, rows=DEFAULT_ROWS):
    """Create a brightness-normalized visual fingerprint from an RGB565 bitmap."""
    if columns < 2 or rows < 2:
        raise ValueError("Scene fingerprints need at least a 2x2 grid")

    luma_values = []
    chroma_values = []
    for x_value, y_value in _sample_positions(bitmap.width, bitmap.height, columns, rows):
        luma, chroma = _luma_and_chroma(bitmap[x_value, y_value])
        luma_values.append(luma)
        chroma_values.append(chroma)

    luma_mean = sum(luma_values) // len(luma_values)
    chroma_mean = sum(chroma_values) // len(chroma_values)
    # Relative luma makes the fingerprint more tolerant of a brighter or darker revisit.
    luma = [_clamp(((value - luma_mean) // 16) + 8, 0, 15) for value in luma_values]
    chroma = [_clamp(((value - chroma_mean) // 8) + 8, 0, 15) for value in chroma_values]

    return {
        "version": FINGERPRINT_VERSION,
        "columns": columns,
        "rows": rows,
        "luma": luma,
        "chroma": chroma,
    }


def compare(reference, candidate):
    """Compare two fingerprints, returning a 0–100 scene-similarity score."""
    required = ("columns", "rows", "luma", "chroma")
    if any(key not in reference or key not in candidate for key in required):
        return {"similarity": 0, "mean_luma_delta": None, "mean_chroma_delta": None}
    if reference["columns"] != candidate["columns"] or reference["rows"] != candidate["rows"]:
        return {"similarity": 0, "mean_luma_delta": None, "mean_chroma_delta": None}

    reference_luma = reference["luma"]
    candidate_luma = candidate["luma"]
    reference_chroma = reference["chroma"]
    candidate_chroma = candidate["chroma"]
    if len(reference_luma) != len(candidate_luma) or not reference_luma:
        return {"similarity": 0, "mean_luma_delta": None, "mean_chroma_delta": None}
    if len(reference_chroma) != len(candidate_chroma):
        return {"similarity": 0, "mean_luma_delta": None, "mean_chroma_delta": None}

    luma_delta = sum(abs(left - right) for left, right in zip(reference_luma, candidate_luma))
    chroma_delta = sum(abs(left - right) for left, right in zip(reference_chroma, candidate_chroma))
    mean_luma_delta = luma_delta / len(reference_luma)
    mean_chroma_delta = chroma_delta / len(reference_chroma)
    # Luma describes the scene structure; chroma makes a smaller supporting contribution.
    similarity = int(_clamp(round(100 - (mean_luma_delta * 8) - (mean_chroma_delta * 2)), 0, 100))
    return {
        "similarity": similarity,
        "mean_luma_delta": mean_luma_delta,
        "mean_chroma_delta": mean_chroma_delta,
    }


def matches(reference, candidate, threshold=DEFAULT_MATCH_THRESHOLD):
    """Return whether the live scene is close enough to act as the address."""
    return compare(reference, candidate)["similarity"] >= threshold
