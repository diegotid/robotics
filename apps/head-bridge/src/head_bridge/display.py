"""Text formatting of messages for the command line. No I/O here, so it is easy to test."""

from __future__ import annotations

from typing import Any

from .protocol import Message

# Meaning of the refusal codes a ``video.config`` can get in its ``ack``.
VIDEO_CONFIG_CODES = {
    3001: "camera unavailable",
    3002: "camera permission denied (allow it in Settings > Privacy > Camera)",
    3005: "no camera or face detection on this phone (role mouth, or capability missing)",
}


def _number(value: Any, spec: str) -> str:
    return "-" if value is None else format(value, spec)


def format_faces(message: Message) -> str:
    """One line per ``faces`` message, followed by one indented line per face."""
    body = message.body
    faces = body.get("faces", [])
    frame = body.get("frame", {})
    header = (
        f"faces t_capture={body.get('t_capture')} ms frame={frame.get('w')}x{frame.get('h')} "
        f"count={len(faces)}"
    )
    if not faces:
        return header + " (empty list: the last face disappeared)"
    lines = [header]
    for face in faces:
        box = face["box"]
        lines.append(
            f"  #{face['track_id']} box=({box['x']:.3f},{box['y']:.3f},{box['w']:.3f},{box['h']:.3f}) "
            f"yaw={_number(face.get('yaw_deg'), '.0f')} roll={_number(face.get('roll_deg'), '.0f')} "
            f"conf={_number(face.get('confidence'), '.2f')}"
        )
    return "\n".join(lines)


def describe_refusal(ack: Message) -> str:
    """Why a ``video.config`` was refused, for the person at the bench."""
    code = ack.body.get("code")
    return f"refused (code {code}): {VIDEO_CONFIG_CODES.get(code, 'unknown reason')}"
