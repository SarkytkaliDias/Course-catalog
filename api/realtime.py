import asyncio
import json
import secrets
import time
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from auth import CurrentUser
from config import settings
from schemas import Ticket
from problem import log

router = APIRouter()
tickets = {}
clients = {}


@router.post("/ws/ticket", response_model=Ticket)
async def issue_ticket(user: CurrentUser):
    now = time.monotonic()
    for k, (_, expiry) in list(tickets.items()):
        if expiry <= now:
            tickets.pop(k)
    key = secrets.token_urlsafe(32)
    tickets[key] = (user.id, now+30)
    return Ticket(ticket=key)


async def end_sessions(uid):
    for key, (owner, _) in list(tickets.items()):
        if owner == uid:
            tickets.pop(key, None)
    for ws, owner in list(clients.items()):
        if owner == uid:
            clients.pop(ws, None)
            try:
                await ws.close(code=4401)
            except (WebSocketDisconnect, RuntimeError, OSError):
                pass


async def broadcast(kind, cid, **counts):
    message = {"type": kind, "courseId": cid, **counts}

    async def send(ws):
        try:
            await asyncio.wait_for(ws.send_json(message), timeout=1)
        except Exception:
            clients.pop(ws, None)
            try:
                await ws.close()
            except Exception:
                pass

    await asyncio.gather(*(send(ws) for ws in list(clients)))


@router.websocket("/ws")
async def channel(ws: WebSocket):
    uid, expires = tickets.pop(ws.query_params.get("ticket"), (None, 0))
    if not uid or expires <= time.monotonic() or ws.headers.get("origin") != settings.frontend_origin:
        log.warning("WS refused actor=%s", uid or "guest")
        await ws.close(code=4401)
        return
    await ws.accept()
    if list(clients.values()).count(uid) >= 5:
        await ws.close(code=4429)
        return
    clients[ws] = uid
    try:
        while True:
            event = await ws.receive()
            if event["type"] == "websocket.disconnect":
                break
            raw = event.get("text", "")
            try:
                ok = len(raw.encode()) <= 1024 and json.loads(raw) == {"type": "ping"}
            except (ValueError, RecursionError):
                ok = False
            if not ok:
                await ws.close(code=1008)
                break
            await ws.send_json({"type": "pong"})
    except (WebSocketDisconnect, RuntimeError, OSError):
        pass
    finally:
        clients.pop(ws, None)
