"""Finite W0 correctness tests; no model, motion graph or physical devices."""
import asyncio
import json
import os
import struct
import time
import unittest

from flow_w0 import (DEADLINE_NS, MAX_FRAME, REVISION, Worker, exchange,
                     packet, request, result_reason, verified)


class EnvelopeTests(unittest.TestCase):
    def test_authentication_and_frame_bound(self):
        key = os.urandom(32)
        data = packet(key, {'value': 1})
        self.assertEqual(struct.unpack('!I', data[:4])[0], len(data)-4)
        self.assertEqual(verified(key, data[4:]), {'value': 1})
        with self.assertRaises(ValueError):
            verified(os.urandom(32), data[4:])
        with self.assertRaises(ValueError):
            packet(key, {'value': 'x'*MAX_FRAME})

    def test_original_deadline_context_and_output(self):
        req = request('a'*32, 1)
        reply = dict(kind='w0_result', role='worker', session=req['session'],
                     seq=1, schema=1, worker=REVISION, status='OK',
                     token=req['token'], deadline_ns=req['deadline_ns'])
        self.assertEqual(result_reason(reply, req, req['deadline_ns']-1), 'usable')
        self.assertEqual(result_reason(reply, req, req['deadline_ns']), 'expired')
        self.assertEqual(result_reason(dict(reply, schema=True), req, req['created_ns']), 'schema_or_worker')
        self.assertEqual(result_reason(dict(reply, seq=True), req, req['created_ns']), 'context')
        self.assertEqual(result_reason(dict(reply, deadline_ns=req['deadline_ns']+1), req,
                                       req['created_ns']), 'deadline_binding')
        self.assertEqual(result_reason(dict(reply, token='bad'), req, req['created_ns']), 'wrong_token')


class ServiceTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.key = os.urandom(32)
        self.session = 'b'*32
        self.worker = Worker(self.key, self.session, faults=True)
        self.server = await asyncio.start_server(self.worker.handle, '127.0.0.1', 0,
                                                 limit=MAX_FRAME+4, backlog=2)
        self.port = self.server.sockets[0].getsockname()[1]

    async def asyncTearDown(self):
        self.server.close()
        await self.server.wait_closed()

    async def call(self, seq, fault='none', **kwargs):
        return await asyncio.to_thread(exchange, self.port, self.key,
                                       request(self.session, seq, fault), **kwargs)

    async def test_real_transport_normal_and_wrong_output(self):
        self.assertTrue((await self.call(1))['usable'])
        for n, fault in enumerate(['wrong_schema', 'wrong_worker', 'bad_token'], 2):
            self.assertFalse((await self.call(n, fault))['usable'])

    async def test_busy_rejection_without_waiting_queue(self):
        pending = asyncio.create_task(self.call(1, 'delay'))
        bound = time.monotonic()+1
        while not self.worker.busy and time.monotonic() < bound:
            await asyncio.sleep(.001)
        self.assertTrue(self.worker.busy)
        other = await self.call(2)
        self.assertEqual(other['terminal'], 'OVERLOADED')
        self.assertFalse(other['usable'])
        self.assertTrue((await pending)['usable'])
        self.assertEqual(self.worker.high_executing, 1)
        self.assertLessEqual(self.worker.high_connections, 2)

    async def test_duplicate_and_observed_late_reply(self):
        result = await self.call(1, 'duplicate')
        self.assertEqual([x['reason'] for x in result['replies']], ['usable', 'duplicate'])
        result = await self.call(2, 'late', observe_ms=400)
        self.assertFalse(result['usable'])
        self.assertEqual(result['replies'][0]['reason'], 'expired')
        self.assertGreaterEqual(result['replies'][0]['elapsed_ms'], 1000)

    async def test_denied_context_and_authority_fields(self):
        req = request(self.session, 1)
        req['session'] = 'c'*32
        result = await asyncio.to_thread(exchange, self.port, self.key, req)
        self.assertFalse(result['usable'])
        req = request(self.session, 2)
        req['motion/permit'] = 'forbidden'
        result = await asyncio.to_thread(exchange, self.port, self.key, req)
        self.assertEqual(result['terminal'], 'POLICY_DENIED')
        self.assertFalse(result['usable'])


if __name__ == '__main__':
    unittest.main()
