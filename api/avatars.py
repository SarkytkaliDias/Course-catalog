"""Decode only whitelisted raster formats, then encode a fresh metadata-free square."""
from io import BytesIO
import struct
import warnings
import zlib

from PIL import Image, ImageOps

from services import ServiceError

MAX_BYTES = 3 * 1024 * 1024
MAX_PIXELS = 12_000_000
FORMATS = ("PNG", "JPEG", "WEBP")


async def receive_avatar(request):
    length = request.headers.get("content-length")
    if length and (not length.isdecimal() or len(length) > 10 or int(length) > MAX_BYTES):
        raise ServiceError("avatar-too-large", "Choose a file up to 3 MiB.")
    raw = bytearray()
    async for part in request.stream():
        if len(part) + len(raw) > MAX_BYTES:
            raise ServiceError("avatar-too-large", "Choose a file up to 3 MiB.")
        raw.extend(part)
    return raw


def webp(raw):
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(raw), formats=FORMATS) as check:
                w, h = check.size
                if min(w, h) < 32 or max(w, h) > 4800 or w*h > MAX_PIXELS:
                    raise ServiceError("invalid-data", "Use an image from 32 px to 4800 px per side, up to 12 MP.")
                if getattr(check, "n_frames", 1) != 1:
                    raise ServiceError("invalid-data", "Choose a still image.")
                check.verify()
            with Image.open(BytesIO(raw), formats=FORMATS) as image:
                image.load()
                frame = ImageOps.exif_transpose(image)
                square = ImageOps.fit(frame, (256, 256), method=Image.Resampling.LANCZOS)
                clean = Image.new("RGB", square.size, "white")
                rgba = square.convert("RGBA")
                clean.paste(rgba, mask=rgba.getchannel("A"))
                out = BytesIO()
                clean.save(out, "WEBP", quality=84, method=4)
                if out.tell() > 131072:
                    raise ServiceError("avatar-too-large", "The encoded image is too large.")
                return out.getvalue()
    except ServiceError:
        raise
    except (struct.error, zlib.error, OSError, ValueError, SyntaxError, TypeError, OverflowError, IndexError,
            Image.DecompressionBombError, Image.DecompressionBombWarning):
        raise ServiceError("unsupported-avatar", "Use an intact JPEG, PNG or WebP image.") from None
