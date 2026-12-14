# head_bridge

Host-side client of the head protocol v1 ([`head-protocol.md`](../../docs/software/head-protocol.md)): it discovers the iPhones, connects, syncs the common clock, sends commands and receives heartbeat, faces, logs and audio. It also ships a phone simulator, so the bridge can be developed and tested without an iPhone.

| Item | Value |
| --- | --- |
| Python | 3.11 or later |
| Libraries | `websockets` (asyncio API, 14 or later), `jsonschema` 4.18 or later (Draft 2020-12), `zeroconf` (discovery only) |
| Schema | Read from [`docs/software/head-protocol.schema.json`](../../docs/software/head-protocol.schema.json) in the repository, or from the path in `HEAD_PROTOCOL_SCHEMA`. It is not copied |
| Shared tests | [`apps/head/conformance`](../head/conformance), also run by the Swift package |

## Install and test

```sh
cd apps/head-bridge
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

The tests start the simulator on the loopback interface; they need no iPhone and no network. The safe-state tests wait for the protocol's minimum timeouts, so the run takes tens of seconds.

## Use

```sh
python -m head_bridge simulate                      # fake phone; prints its ws:// URL
python -m head_bridge connect --url ws://localhost:PORT/head --expression happy --seconds 5
python -m head_bridge discover --role eyes          # needs the real app and mDNS on the network
python -m head_bridge connect --role eyes           # discover, then connect
python -m head_bridge faces --seconds 20            # camera on for faces only; prints every `faces` message
```

`faces` sends `video.config {mode: off, faces: true}` and waits up to 30 s for the answer, because the first activation can show the camera permission prompt on the phone. It prints each `faces` message (one line per face: `track_id`, box, yaw, roll, confidence; an empty list is shown too) and the heartbeat `fps`, then turns the camera off. A refusal is printed with its code (3002 permission denied, 3001 camera unavailable, 3005 no camera or detector). No image is requested or received.

From code:

```python
import asyncio
from head_bridge import BridgeConfig, HeadClient

async def main() -> None:
    client = HeadClient("ws://phone.local:PORT/head", BridgeConfig())
    await client.connect()                  # hello, hello.ack, 5 pings, clock.set
    await client.set_expression("happy")
    heartbeat = await client.wait_for("heartbeat")
    await client.close()

asyncio.run(main())
```

`run_forever(url_source, on_connected)` keeps one phone connected and reconnects with the backoff of the specification (0.5, 1, 2, then 5 s).

## What is where

| File | Purpose |
| --- | --- |
| `protocol.py` | Envelope, schema validation, error codes, binary frames |
| `clock.py` | NTP-style offset and round trip, lowest-round-trip estimator |
| `discovery.py` | `_robohead._tcp` browsing and TXT parsing |
| `client.py` | `HeadClient`: handshake, clock sync, keepalive, heartbeat watchdog, commands, reconnection |
| `simulator.py` | `PhoneSimulator`: the app side, with the rules a bridge could break |
| `display.py` | Text of `faces` messages and of `video.config` refusals |
| `cli.py` | `python -m head_bridge` |

## Known limits

- Discovery is not covered by an automated test: it needs real mDNS. Only TXT parsing and URL building are tested. Check it by hand against the app (H1).
- The simulator is a test double. It does not prove that the real app behaves the same; the shared corpus and the specification do that job.
- Interpretation decisions that the specification leaves open are listed in [`../head/conformance/README.md`](../head/conformance/README.md).
- No TLS, as in protocol v1.
