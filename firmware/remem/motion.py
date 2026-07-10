# SPDX-License-Identifier: MIT
"""Small, dependency-free motion signatures shared by CircuitPython and tests.

The signature deliberately records relative accelerometer motion, rather than
an absolute device orientation.  It is an expressive recall cue, not a
password or a security primitive.
"""

SIGNATURE_VERSION = 1
DEFAULT_QUANTIZATION_MPS2 = 0.35
DEFAULT_SETTLE_SAMPLES = 3
DEFAULT_MATCH_THRESHOLD = 72


def _clamp(value, lower, upper):
    return max(lower, min(upper, value))


def _baseline(samples, settle_samples):
    """Return a short initial average used to remove resting gravity bias."""
    count = min(len(samples), settle_samples)
    if count == 0:
        return (0.0, 0.0, 0.0)

    x_total = 0.0
    y_total = 0.0
    z_total = 0.0
    for x_value, y_value, z_value in samples[:count]:
        x_total += x_value
        y_total += y_value
        z_total += z_value
    return (x_total / count, y_total / count, z_total / count)


def _quantize(value, quantum):
    return int(_clamp(round(value / quantum), -127, 127))


def make_signature(raw_samples, quantum=DEFAULT_QUANTIZATION_MPS2):
    """Convert accelerometer samples in m/s² into a compact JSON-safe record."""
    if not raw_samples:
        raise ValueError("A motion signature needs at least one sample")
    if quantum <= 0:
        raise ValueError("quantum must be positive")

    baseline = _baseline(raw_samples, DEFAULT_SETTLE_SAMPLES)
    samples = []
    for x_value, y_value, z_value in raw_samples:
        samples.append(
            [
                _quantize(x_value - baseline[0], quantum),
                _quantize(y_value - baseline[1], quantum),
                _quantize(z_value - baseline[2], quantum),
            ]
        )

    return {
        "version": SIGNATURE_VERSION,
        "quantization_mps2": quantum,
        "sample_count": len(samples),
        "samples": samples,
    }


def energy(signature):
    """Return mean absolute signature movement in quantized units."""
    samples = signature.get("samples", [])
    if not samples:
        return 0.0
    total = 0
    for sample in samples:
        total += abs(sample[0]) + abs(sample[1]) + abs(sample[2])
    return total / (len(samples) * 3)


def compare(reference, candidate):
    """Compare two signatures and return a transparent 0–100 similarity score."""
    reference_samples = reference.get("samples", [])
    candidate_samples = candidate.get("samples", [])
    if not reference_samples or not candidate_samples:
        return {"similarity": 0, "mean_delta": None}

    shared_count = min(len(reference_samples), len(candidate_samples))
    total_delta = 0
    for index in range(shared_count):
        expected = reference_samples[index]
        actual = candidate_samples[index]
        total_delta += abs(expected[0] - actual[0])
        total_delta += abs(expected[1] - actual[1])
        total_delta += abs(expected[2] - actual[2])

    # Keep a one-axis gesture meaningful. Dividing by three here would make a
    # mirrored tilt appear deceptively close simply because two axes stayed still.
    mean_delta = total_delta / shared_count
    length_penalty = abs(len(reference_samples) - len(candidate_samples)) * 2
    similarity = int(_clamp(round(100 - (mean_delta * 10) - length_penalty), 0, 100))
    return {
        "similarity": similarity,
        "mean_delta": mean_delta,
        "reference_energy": energy(reference),
        "candidate_energy": energy(candidate),
    }


def matches(reference, candidate, threshold=DEFAULT_MATCH_THRESHOLD):
    """Return whether a replay is close enough to count as remembered."""
    return compare(reference, candidate)["similarity"] >= threshold
