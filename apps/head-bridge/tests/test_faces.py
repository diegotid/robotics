"""Camera for face detection only: ``video.config`` with ``faces``, the heartbeat fps and the CLI text."""

from __future__ import annotations

import asyncio

from head_bridge import SimConfig
from head_bridge.display import describe_refusal, format_faces
from head_bridge.protocol import Err, Message

from test_client_simulator import linked, until


async def test_faces_on_turns_the_camera_on_and_off() -> None:
    async with linked() as (client, phone):
        assert not phone.faces_enabled
        ack = await client.video_config("off", faces=True)
        assert ack.type == "ack" and ack.body["ok"]
        assert phone.faces_enabled and phone.video_mode == "off"
        await until(lambda: client.last_heartbeat is not None and client.last_heartbeat.body["fps"] > 0)
        assert client.last_heartbeat is not None and client.last_heartbeat.body["video"] == "off"
        ack = await client.video_config("off", faces=False)
        assert ack.body["ok"] and not phone.faces_enabled
        client.last_heartbeat = None
        await until(lambda: client.last_heartbeat is not None and client.last_heartbeat.body["fps"] == 0)


async def test_faces_are_refused_without_a_detector() -> None:
    sim = SimConfig(capabilities=["display.eyes", "camera.front"])
    async with linked(sim) as (client, phone):
        ack = await client.video_config("off", faces=True)
        assert not ack.body["ok"] and ack.body["code"] == Err.CAPABILITY_MISSING
        assert not phone.faces_enabled


async def test_mouth_role_refuses_faces() -> None:
    async with linked(SimConfig(role="mouth")) as (client, phone):
        ack = await client.video_config("off", faces=True)
        assert not ack.body["ok"] and ack.body["code"] == Err.CAPABILITY_MISSING
        assert not phone.faces_enabled
        await asyncio.sleep(0.6)
        assert client.last_heartbeat is not None and client.last_heartbeat.body["fps"] == 0


async def test_safe_state_turns_the_face_camera_off() -> None:
    async with linked() as (client, phone):
        await client.video_config("off", faces=True)
        await client.safe_state("test")
        await until(lambda: not phone.faces_enabled)


async def test_faces_messages_reach_the_client_and_the_inbox_is_bounded() -> None:
    async with linked() as (client, phone):
        face = {
            "track_id": 1,
            "box": {"x": 0.1, "y": 0.2, "w": 0.3, "h": 0.4},
            "yaw_deg": None,
            "roll_deg": 5.0,
            "confidence": None,
        }
        await phone.send_faces([face])
        message = await client.wait_for("faces")
        assert message.body["faces"][0]["track_id"] == 1
        assert client._inbox.maxlen is not None


def test_format_faces_lists_each_face_and_the_empty_list() -> None:
    body = {
        "t_capture": 1200,
        "frame": {"w": 640, "h": 480},
        "faces": [
            {
                "track_id": 3,
                "box": {"x": 0.1, "y": 0.2, "w": 0.3, "h": 0.4},
                "yaw_deg": -12.0,
                "roll_deg": None,
                "confidence": None,
            }
        ],
    }
    text = format_faces(Message("faces", 1, 1200, body))
    assert "count=1" in text and "#3" in text and "yaw=-12" in text and "roll=-" in text
    empty = format_faces(Message("faces", 2, 1300, {"t_capture": 1300, "frame": {"w": 640, "h": 480}, "faces": []}))
    assert "count=0" in empty and "empty list" in empty


def test_refusal_text_names_the_code() -> None:
    ack = Message("ack", 1, None, {"ok": False, "code": 3002}, re=5)
    assert "3002" in describe_refusal(ack) and "permission" in describe_refusal(ack)
