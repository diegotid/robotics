# Turtle Duo V1 — policy-constrained inference dispatch

Proposed logical flow, shared by local, edge and optional remote workers.
See [architecture](../turtle-duo-distributed-architecture.md),
[provider API](../turtle-duo-ros2-contracts.md) and [experiments](../turtle-duo-inference-experiments.md).

**Scope review — 30 December 2026:** this is a view of the intended full system. The [accepted E1/A reference](../turtle-duo-phase2-results.md#27-december-2026--clock-a2-validation-and-dimension-a-acceptance) and [partial disconnected E2 implementation](../turtle-duo-e2-authority-integration.md) do not establish that every block/connection shown is implemented or qualified. B remains OPEN / NO-GO; C/D and physical circuit/firmware qualification remain OPEN.

## TL;DR

The proposed software selects an available AI service according to compatibility, deadlines, privacy and a no-spending rule. It validates results or uses a fallback; AI services cannot authorize movement.

```mermaid
flowchart TD
    req["Typed request<br/>task / input ref / epoch / deadline"]
    reg["Worker registry<br/>schema / model / health / queue"]
    privacy{"Permission + data policy<br/>and zero spend satisfied?"}
    eligible{"Compatible healthy worker<br/>within measured budget?"}
    pick["Select and reserve attempt<br/>locality / quality / tail / energy"]
    phone["Phone worker<br/>optional capability"]
    pi["Pi tiny worker<br/>parked resource-gated only"]
    mac["Native Mac worker"]
    remote["Mock or approved remote<br/>synthetic/public data default"]
    result{"Fresh matching attempt,<br/>valid schema and quality?"}
    again{"One allowed fallback<br/>within original deadline?"}
    fallback["Rules / preloaded cue<br/>or explicit unavailable"]
    accepted["Validated typed result"]
    av["Interaction / perception state<br/>AV or nonbinding evidence"]
    suggestion["Optional semantic suggestion"]
    caregiver["Explicit human confirmation<br/>trusted gateway"]
    boundary["Pi motion gate + local MCU<br/>independent hardware veto"]
    req --> privacy
    privacy -->|no| fallback
    privacy -->|yes| eligible
    reg --> eligible
    eligible -->|no| fallback
    eligible -->|yes| pick
    pick --> phone
    pick --> pi
    pick --> mac
    pick -.-> remote
    phone --> result
    pi --> result
    mac --> result
    remote -.-> result
    result -->|late / invalid / unavailable| again
    again -->|yes; recheck policy| privacy
    again -->|no| fallback
    result -->|yes| accepted
    accepted --> av
    accepted --> suggestion
    fallback --> av
    suggestion --> caregiver
    caregiver -->|separate grant, only if physically armed| boundary
```

No inference worker may create a grant or assert physical clearance. A
failed request is not retried as motion, and a late result cannot produce
a side effect in a new interaction epoch. Worker migration means choosing
a compatible preinstalled worker, not moving the safety loop or transferring
hidden model state.
