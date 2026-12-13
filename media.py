"""Reads Spotify's state from the Windows media session and sends commands."""

import asyncio
import threading
import time
from datetime import timezone

from winrt.windows.media.control import (
    GlobalSystemMediaTransportControlsSessionManager as SessionManager,
    GlobalSystemMediaTransportControlsSessionPlaybackStatus as PlaybackStatus,
)
from winrt.windows.storage.streams import DataReader

POLL_SECONDS = 0.5

_state = {
    "running": False, "playing": False,
    "title": "", "artist": "", "key": None, "art": None,
    "pos": 0.0, "duration": 0.0, "stamp": 0.0,
}
_lock = threading.Lock()
_loop = None
_session = None


def snapshot():
    """Thread-safe copy of the current playback state."""
    with _lock:
        return dict(_state)


def set_position(seconds):
    """Optimistically update the position (used right after a seek)."""
    with _lock:
        _state["pos"] = seconds
        _state["stamp"] = time.time()


async def _read_thumbnail(thumb_ref):
    stream = await thumb_ref.open_read_async()
    size = stream.size
    if not size:
        return None
    reader = DataReader(stream)
    await reader.load_async(size)
    buf = bytearray(size)
    reader.read_bytes(buf)
    return bytes(buf)


async def _poll_once(manager):
    global _session
    session = None
    for s in manager.get_sessions():
        if "spotify" in (s.source_app_user_model_id or "").lower():
            session = s
            break
    _session = session

    if session is None:
        with _lock:
            _state.update(running=False, playing=False, title="", artist="",
                          key=None, art=None, pos=0.0, duration=0.0)
        return

    props = await session.try_get_media_properties_async()
    playing = (session.get_playback_info().playback_status
               == PlaybackStatus.PLAYING)
    key = (props.title, props.artist, props.album_title)

    # The timeline position is valid as of `last_updated_time`.
    tl = session.get_timeline_properties()
    now = time.time()
    pos = tl.position.total_seconds()
    duration = (tl.end_time - tl.start_time).total_seconds()
    try:
        last = tl.last_updated_time
        if last.tzinfo is None:
            last = last.replace(tzinfo=timezone.utc)
        stamp = last.timestamp()
    except Exception:
        stamp = now
    if stamp <= 0 or now - stamp > 86400:
        stamp = now

    with _lock:
        same_track = _state["key"] == key
    art = None
    if not same_track and props.thumbnail:
        try:
            art = await _read_thumbnail(props.thumbnail)
        except Exception:
            art = None

    with _lock:
        _state.update(running=True, playing=playing, title=props.title,
                      artist=props.artist, key=key, pos=pos,
                      duration=duration, stamp=stamp)
        if not same_track:
            _state["art"] = art


def _worker():
    global _loop

    async def main():
        global _loop
        _loop = asyncio.get_running_loop()
        manager = await SessionManager.request_async()
        while True:
            try:
                await _poll_once(manager)
            except Exception:
                pass
            await asyncio.sleep(POLL_SECONDS)

    asyncio.run(main())


async def _command(name, *args):
    if _session is not None:
        try:
            await getattr(_session, name)(*args)
        except Exception:
            pass


def send(name, *args):
    """Run a media command, e.g. send("try_skip_next_async")."""
    if _loop is not None:
        asyncio.run_coroutine_threadsafe(_command(name, *args), _loop)


def start():
    """Start the background polling thread."""
    threading.Thread(target=_worker, daemon=True).start()