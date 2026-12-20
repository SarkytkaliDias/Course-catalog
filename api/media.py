import os
import re
from uuid import uuid4
import anyio
from fastapi import Request
from fastapi.responses import StreamingResponse
from config import settings
from models import Lesson
from services import required, commit, ServiceError, lock_curriculum
from problem import problem, log


def remove(key):
    if key:
        try:
            (settings.video_dir / key).unlink(missing_ok=True)
        except OSError:
            log.warning("Video cleanup failed")


async def upload(request: Request, db, lid):
    required(db, Lesson, lid)
    db.rollback()  # release the connection while the client is sending
    cap = settings.max_video_mb * 1024**2
    if int(request.headers.get("content-length", 0)) > cap:
        raise ServiceError("video-too-large")
    uid = str(uuid4())
    temp = settings.video_dir / (uid + ".part")
    key = None
    saved = False
    size = 0
    prefix = bytearray()
    try:
        async with await anyio.open_file(temp, "xb") as out:
            async for block in request.stream():
                size += len(block)
                if size > cap:
                    raise ServiceError("video-too-large")
                prefix.extend(block[:8-len(prefix)])
                await out.write(block)
        if prefix[4:8] == b"ftyp":
            kind = "mp4"
        elif prefix[:4] == b"\x1a\x45\xdf\xa3":
            kind = "webm"
        else:
            raise ServiceError("unsupported-video-type", "Choose an MP4 or WebM file")
        lock_curriculum(db, lid)
        row = required(db, Lesson, lid, True)
        old = row.video_key
        key = uid + "." + kind
        os.replace(temp, settings.video_dir / key)
        row.video_key, row.video_type, row.video_size = key, kind, size
        commit(db)
        saved = True
        remove(old)
        return row
    finally:
        remove(temp.name)
        if not saved:
            remove(key)


def interval(value, size):
    match = re.fullmatch(r"bytes=(\d{0,19})-(\d{0,19})", value)
    if not match:
        return None
    a, b = match.groups()
    if not a:
        return (max(0, size-int(b)), size-1) if b and int(b) > 0 else None
    start, end = int(a), min(size-1, int(b)) if b else size-1
    return (start, end) if start <= end else None


def stream(request, row):
    if not row.video_key:
        raise ServiceError("video-not-found")
    try:
        handle = (settings.video_dir / row.video_key).open("rb")
    except OSError:
        log.warning("Video missing for lesson %d", row.id)
        raise ServiceError("video-not-found") from None
    size = os.fstat(handle.fileno()).st_size
    headers = {"Accept-Ranges": "bytes", "Cache-Control": "private, no-store",
               "X-Content-Type-Options": "nosniff"}
    ranges = request.headers.getlist("range")
    pair = interval(",".join(ranges), size) if ranges else (0, size-1)
    if not pair:
        handle.close()
        headers["Content-Range"] = f"bytes */{size}"
        return problem(request, 416, "invalid-range", headers=headers)
    start, end = pair
    if ranges:
        headers["Content-Range"] = f"bytes {start}-{end}/{size}"
    headers["Content-Length"] = str(end-start+1)

    def chunks():
        with handle:
            handle.seek(start)
            left = end-start+1
            while left:
                chunk = handle.read(min(left, 256*1024))
                if not chunk:
                    break
                left -= len(chunk)
                yield chunk

    return StreamingResponse(chunks(), 206 if ranges else 200, headers, "video/" + row.video_type)
