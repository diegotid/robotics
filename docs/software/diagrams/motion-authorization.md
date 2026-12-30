# Turtle Duo V1 — authorization, expiry and recovery

Proposed sequence. See [motion contracts](../turtle-duo-ros2-contracts.md).
Only a physical ARM edge can set the hardware latch after valid local
conditions. No remote rearm and no automatic restart after any fault.
Begin with physical OFF and qualified hardware; diagram does not authorize
energizing a real motor.

**Scope review — 30 December 2026:** this is a view of the intended full system. The [accepted E1/A reference](../turtle-duo-phase2-results.md#27-december-2026--clock-a2-validation-and-dimension-a-acceptance) and [partial disconnected E2 implementation](../turtle-duo-e2-authority-integration.md) do not establish that every block/connection shown is implemented or qualified. B remains OPEN / NO-GO; C/D and physical circuit/firmware qualification remain OPEN.

## TL;DR

The proposed sequence requires deliberate local activation of the physical arming control, a new authenticated goal and independent safety checks. Completion or faults cancel permission to move; there is no automatic restart.

```mermaid
sequenceDiagram
    actor C as Caregiver
    participant H as Hardware gate / OFF
    participant M as ESP32-S3
    participant P as Pi authority + gate
    participant E as Trusted edge gateway
    participant I as Inference (untrusted proposals)

    Note over H,P: Power-up disabled, new boot/serial session, zero output
    P->>M: HELLO, check local status
    M-->>P: Disarmed / healthy status
    I-->>E: Optional bounded semantic suggestion
    C->>H: Deliberate new physical ARM (local)
    H-->>M: Arm latch status (not a motor command)
    M-->>P: Fresh arm epoch / valid local status
    P-->>E: Observed arm epoch and qualified capabilities
    C->>E: Explicitly confirm one bounded primitive
    E->>P: Authenticated goal + grant bound to epoch
    P->>M: REGISTER_GOAL with fresh challenge and bounds
    M-->>P: ACK (accepted only, no motion yet)
    loop While grant and all required local evidence are fresh
        E->>P: Seq + original timestamp + expiring permit
        M-->>P: State / independent single-use challenge
        P->>P: Local reactive proposal and validation, cap expiry
        P->>M: Gated command with remaining lease
        M->>M: Validate goal, challenge, feedback, sonar and lease
        M->>H: Qualifying watchdog edges / bounded control
    end
    alt Fault, cutoff, green stop, stale permit or serial loss
        H->>H: Clear latch / cut energy where applicable
        M->>M: Inhibit and retire local goal
        P->>P: Invalidate authorization, latch fault
        P-->>E: Terminal abort + physical confirmation or unknown
        Note over H,E: If Pi/link unavailable, hardware and MCU expire independently
        E-->>P: Late/queued permit or old grant
        P-->>E: Reject, no rearm
        C->>H: Inspect / clear conditions, new local ARM edge
        Note over C,E: New epoch AND new explicit grant required
    else Normal completion or cancel
        P->>M: Inhibit / retire goal
        M->>H: Clear permit/latch
        M-->>P: Stopped confirmation or unknown
        P-->>E: Terminal result, cannot resume
    end
```

Faults may occur at any step, not only in the loop. The diagram does not
imply sequential dependency among hardware stop, MCU expiry and Pi expiry:
each independently vetoes motion, and the actual time to torque removal and
stationary dummy must be measured. A network STOP is supplemental.
