# SPDX-License-Identifier: MIT
"""JPEG viewing helpers for the MEMENTO TFT."""

import gc
import time

import displayio
from jpegio import JpegDecoder


def _fit(bitmap, image_width, image_height):
    scale = 0
    while (image_width >> scale) > bitmap.width or (image_height >> scale) > bitmap.height:
        scale += 1
        if scale >= 3:
            break

    scaled_width = image_width >> scale
    scaled_height = image_height >> scale
    if scaled_width > bitmap.width:
        x_value, source_x = 0, (scaled_width - bitmap.width) // 2
    else:
        x_value, source_x = (bitmap.width - scaled_width) // 2, 0
    if scaled_height > bitmap.height:
        y_value, source_y = 0, (scaled_height - bitmap.height) // 2
    else:
        y_value, source_y = (bitmap.height - scaled_height) // 2, 0
    return scale, x_value, y_value, source_x, source_y


def show_photo(pycam, path, seconds=4):
    """Decode and display a photo briefly, allowing shutter/select to dismiss it."""
    gc.collect()
    decoder = JpegDecoder()
    bitmap = displayio.Bitmap(pycam.display.width, pycam.display.height, 65536)
    card_event = None
    try:
        bitmap.fill(0)
        image_width, image_height = decoder.open(path)
        scale, x_value, y_value, source_x, source_y = _fit(bitmap, image_width, image_height)
        decoder.decode(bitmap, x=x_value, y=y_value, x1=source_x, y1=source_y, scale=scale)
        pycam.blit(bitmap, y_offset=0)

        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            pycam.keys_debounce()
            card_detect = getattr(pycam, "card_detect", None)
            if card_detect is not None:
                if card_detect.fell:
                    card_event = "removed"
                    break
                if card_detect.rose:
                    card_event = "inserted"
                    break
            if pycam.shutter.fell or pycam.select.fell:
                break
            time.sleep(0.02)
    finally:
        del bitmap
        gc.collect()
    return card_event
