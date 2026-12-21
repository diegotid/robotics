"""Local speech adapters. All WAV/PCM and recognized text live in RAM only."""
from __future__ import annotations

import asyncio
import io
import json
import math
import struct
import urllib.request
import wave
from urllib.parse import urlparse


def wav_bytes(pcm: bytes, rate: int = 16000) -> bytes:
    out = io.BytesIO()
    with wave.open(out, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm)
    return out.getvalue()


def recognize(pcm: bytes, endpoint: str) -> str:
    """whisper.cpp /inference, multipart WAV in memory; no ffmpeg/temp files.

    Use a server with stderr/stdout discarded: its diagnostics may contain text.
    Refuse remote endpoints and proxies/redirects, including localhost redirects.
    """
    u = urlparse(endpoint)
    if u.scheme != 'http' or u.hostname not in ('127.0.0.1', '::1') or u.username or u.password:
        raise ValueError('STT must be an HTTP loopback endpoint')
    boundary = 'head-h1-memory-only'
    data = bytearray()
    for key, value in [('response_format', 'json'), ('language', 'es'), ('temperature', '0.0')]:
        data.extend(f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n{value}\r\n'.encode())
    data.extend(f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="memory.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode())
    data.extend(wav_bytes(pcm))
    data.extend(f'\r\n--{boundary}--\r\n'.encode())

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            raise ValueError('STT redirects disabled')

    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    req = urllib.request.Request(endpoint, data=bytes(data), headers={'Content-Type': f'multipart/form-data; boundary={boundary}'})
    with opener.open(req, timeout=90) as response:
        result = json.load(response)
    if not isinstance(result.get('text'), str):
        raise ValueError('STT response has no text')
    return result['text']


async def synthesize(text: str, executable: str = 'espeak-ng') -> bytes:
    """eSpeak NG stdout WAV -> 16 kHz s16le mono in memory, no speaker on Mac."""
    process = await asyncio.create_subprocess_exec(executable, '--stdout', '-v', 'es', '-s', '155', text,
                                                   stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL)
    try:
        data, _ = await asyncio.wait_for(process.communicate(), 30)
    except BaseException:
        if process.returncode is None:
            process.kill()
        await process.wait()
        raise
    if process.returncode:
        raise RuntimeError('TTS failed')
    with wave.open(io.BytesIO(data), 'rb') as w:
        if w.getnchannels() != 1 or w.getsampwidth() != 2:
            raise ValueError('TTS must output mono s16le WAV')
        source_rate = w.getframerate()
        source = w.readframes(w.getnframes())
    values = struct.unpack(f'<{len(source)//2}h', source)
    # Linear resampling is sufficient for the synthetic bench phrase (not production TTS).
    count = int(len(values)*16000/source_rate)
    output = []
    for n in range(count):
        pos = n*source_rate/16000
        i, fraction = int(pos), pos-int(pos)
        output.append(round(values[i]*(1-fraction) + values[min(i+1, len(values)-1)]*fraction))
    # Protocol frames must last >=20 ms: zero pad the last frame.
    output.extend([0] * (-len(output) % 320))
    return struct.pack(f'<{len(output)}h', *output)


def tone(seconds: float, rate: int) -> bytes:
    return b''.join(struct.pack('<h', int(1800*math.sin(2*math.pi*660*i/rate)))
                    for i in range(round(seconds*rate/ (rate//50))*(rate//50)))
