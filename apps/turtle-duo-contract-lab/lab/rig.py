"""Virtual-time scenario scheduler. No real device, socket or ROS graph."""
from dataclasses import replace
from .contracts import Context, Primitive, ClockExchange, ClockReply, mac, MS, uid
from .model import FakePhysical, FakeMCU, MockEdge, MockPi, MemoryWire, Evidence


class Rig:
    def __init__(self):
        self.elapsed = 1000*MS
        self.hw = FakePhysical()
        self.mcu = FakeMCU(self.hw)
        self.wire = MemoryWire(self.mcu)
        self.edge = MockEdge()
        self.pi = MockPi(self.edge.boot,self.edge.session,self.edge.key,self.wire)
        self.mcu.handshake(self.pi.boot,self.pi.session,self.mt)
        self.map_id = uid()
        self.exchange = ClockExchange(self.pi.boot,self.edge.boot,self.edge.key,self.map_id)
        self.evidence_args = {}
        self.refresh_evidence()
        self.refresh_map()
        self.observe()

    @property
    def pt(self):
        return self.elapsed+200*MS

    @property
    def et(self):
        return self.elapsed+803*MS

    @property
    def mt(self):
        return self.elapsed+40*MS

    def refresh_map(self, outbound=3, inbound=7, processing=2):
        # Four timestamp captures, actual one-way asymmetry injected only by rig.
        t0 = self.pt-(outbound+inbound+processing)*MS
        t1 = self.et-(inbound+processing)*MS
        t2 = self.et-inbound*MS
        request=self.exchange.begin(t0)
        reply=ClockReply(request,self.edge.boot,self.map_id,t1,t2)
        reply=replace(reply,tag=mac(self.edge.key,reply))
        return self.pi.set_mapping(self.exchange.finish(reply,self.pt),self.pt,self.mt)

    def refresh_evidence(self):
        kwargs=dict(self.evidence_args)
        kwargs.setdefault("beam_stamps",(self.mt,)*4)
        self.mcu.evidence = Evidence(self.mt,**kwargs)

    def observe(self):
        e=self.mcu.evidence
        # Synthetic serial measurement adapter: preserve per-beam age, subtract 2 ms uncertainty.
        translated = replace(e,stamp=self.pt-(self.mt-e.stamp)-2*MS,
                             beam_stamps=tuple(self.pt-(self.mt-t)-2*MS for t in e.beam_stamps))
        self.pi.observe(self.mcu.snapshot(self.pt,translated,2*MS),self.pt,self.mt)

    def advance(self, ms, *, pi=True, mcu=True, observe=True, refresh=True, clock=True):
        # A suspended MCU cannot receive an inhibit via a Python callback.
        # The independent simulated cutoff still ticks.
        if not mcu:
            self.wire.connected=False
        # exact 1 ms simulated scheduler; no assertion about OS scheduling.
        for _ in range(ms):
            self.elapsed += MS
            self.hw.tick(self.mt)
            if refresh:
                self.refresh_evidence()
            if mcu:
                self.mcu.tick(self.mt)
            if pi:
                if clock and self.elapsed % (500*MS)==0:
                    self.refresh_map()
                if observe and self.wire.connected and mcu:
                    self.observe()
                self.pi.tick(self.pt,self.mt)

    def arm(self):
        self.hw.set_off(False)
        self.mcu.local_arm(False,self.mt)
        epoch=self.mcu.local_arm(True,self.mt)
        self.observe()
        return epoch

    def authorize(self, primitive=None):
        p = primitive or Primitive()
        c = Context(self.pi.boot,self.mcu.boot,self.edge.boot,self.hw.epoch,uid(),uid(),self.edge.session)
        g = self.edge.confirm(c,p,self.et,self.map_id,caregiver=True)
        return g,self.pi.admit(g,p,c,self.pt,self.mt)

    def pulse(self):
        p=self.edge.permit(self.et,self.map_id)
        if p:
            self.pi.permit(p,self.pt,self.mt)
        return self.send()

    def send(self, **kw):
        if (not self.pi.grant or not self.pi.last_permit_seq
                or (self.pi.last_cmd_time is not None and self.pt-self.pi.last_cmd_time < 50*MS)):
            return None
        challenge=self.mcu.issue_challenge(self.mt)
        return self.pi.command(self.pt,self.mt,challenge,self.pt,**kw)

    def moving(self):
        assert self.arm()
        g,ok=self.authorize()
        assert ok
        self.pulse()
        self.advance(50)
        self.pulse()
        assert self.mcu.output > 0
        return g
