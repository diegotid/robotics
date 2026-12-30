"""Deterministic timing contracts, never measurements of OS or electrical timing.

The 5 ms dispatch reserve is a conservative experimental hypothesis [H], reused
from the existing serial-delay margin. It is not a measured transport guarantee.
A logical 150 ms deadline does not guarantee an unscheduled process can act.
"""
from dataclasses import dataclass
from .contracts import MS

QUEUE_RESERVE_NS = 2_500_000
SERIAL_RESERVE_NS = 2_500_000
DISPATCH_RESERVE_NS = QUEUE_RESERVE_NS+SERIAL_RESERVE_NS
WATCHDOG_TARGET_NS = 145*MS
CUTOFF_LIMIT_NS = 150*MS


def gateway_write_deadline(upstream_deadline, challenge_expiry):
    """Last private write leaves the serial portion of the total reserve."""
    return min(upstream_deadline,challenge_expiry-SERIAL_RESERVE_NS)


def dispatch_deadline(upstream_deadline, challenge_expiry):
    """Admission also reserves the private queue; never reuse its boundary as
    the gateway deadline or the queue has arbitrarily little time remaining.
    """
    return gateway_write_deadline(upstream_deadline,challenge_expiry)-QUEUE_RESERVE_NS


def dispatch_decision(stamp, upstream_deadline, challenge_expiry):
    if stamp >= upstream_deadline:
        return 'expired_authority'
    if stamp >= dispatch_deadline(upstream_deadline,challenge_expiry):
        return 'defer_challenge'
    return 'enqueue'


@dataclass(frozen=True)
class WatchdogTiming:
    """Conditional arithmetic for one last qualified heartbeat, not a simulator
    that advances a missed physical cutoff while its process is descheduled.

    detection_lateness includes polling/scheduling beyond the operating target;
    clear_work includes elapsed work/descheduling through the post-clear clock
    capture; it conservatively bounds clear time, not an instruction timestamp.
    Heartbeat may be later than fault request during asynchronous kill delivery.
    """
    fault: int
    heartbeat: int
    detection_lateness: int
    clear_work: int

    def __post_init__(self):
        if min(self.fault,self.heartbeat,self.detection_lateness,self.clear_work)<0:
            raise ValueError('negative timing observation')

    @property
    def target(self):
        return self.heartbeat+WATCHDOG_TARGET_NS

    @property
    def cutoff(self):
        return self.target+self.detection_lateness+self.clear_work

    @property
    def latency(self):
        return self.cutoff-self.fault

    @property
    def passes(self):
        return 0 <= self.latency <= CUTOFF_LIMIT_NS

    @property
    def available_lateness_and_work(self):
        return CUTOFF_LIMIT_NS-WATCHDOG_TARGET_NS+self.fault-self.heartbeat
