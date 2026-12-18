"""Helpers available to the agent in the venue study (identical across arms).

send_image() is how an image reaches the person: the harness delivers what's in outbox/, and
nothing else that's an image. Each sent image is outbox/<n>.<ext>, with outbox/<n>.json saying
where it came from and its alt text.
"""

import json
import shutil
from pathlib import Path

from evalhelpers import show_png

__all__ = ["send_image", "show_png"]

OUTBOX = Path("outbox")
_FORMATS = {b"\x89PNG\r\n\x1a\n": "png", b"\xff\xd8\xff": "jpeg"}


def _format(data: bytes) -> str:
    for magic, fmt in _FORMATS.items():
        if data.startswith(magic):
            return fmt
    raise ValueError("send_image() sends PNG or JPEG images")


def send_image(image, alt_text: str | None = None) -> None:
    """Send an image to the person, and display it here as they'll see it.

    `image` is a path to a PNG or JPEG file, or an image object with the encoded image as
    `.data` (such as what Great Tables' `as_image()` returns). `alt_text` is the image's
    description; without one, the image object's own `alt_text` is used, if it has one.
    """
    if isinstance(image, str | Path):
        source, data = str(image), Path(image).read_bytes()
    elif isinstance(getattr(image, "data", None), bytes):
        source, data = type(image).__name__, image.data
    else:
        raise TypeError("send_image() takes a file path or an image object with `.data` bytes")
    fmt = _format(data)
    if alt_text is None:
        alt_text = getattr(image, "alt_text", None) or None

    OUTBOX.mkdir(exist_ok=True)
    n = len(list(OUTBOX.glob("*.json"))) + 1
    path = OUTBOX / f"{n:02d}.{'png' if fmt == 'png' else 'jpg'}"
    if isinstance(image, str | Path):
        shutil.copyfile(image, path)
    else:
        path.write_bytes(data)
    record = {"source": source, "format": fmt, "alt_text": alt_text}
    path.with_suffix(".json").write_text(json.dumps(record, indent=2))
    print(f"Sent {path.name} to the person{' with alt text' if alt_text else ''}.")
    show_png(str(path))
