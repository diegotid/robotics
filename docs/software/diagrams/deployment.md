# Turtle Duo V1 — deployment and trust boundaries

Proposed, not built. Read [architecture](../turtle-duo-distributed-architecture.md)
and [contracts](../turtle-duo-ros2-contracts.md). Solid arrows are ordinary
data/control; thick arrows denote hard-wired drive authority/inhibit. The
physical safety path does not traverse any network, ROS or inference process.

**Scope review — 30 December 2026:** this is a view of the intended full system. The [accepted E1/A reference](../turtle-duo-phase2-results.md#27-december-2026--clock-a2-validation-and-dimension-a-acceptance) and [partial disconnected E2 implementation](../turtle-duo-e2-authority-integration.md) do not establish that every block/connection shown is implemented or qualified. B remains OPEN / NO-GO; C/D and physical circuit/firmware qualification remain OPEN.

## TL;DR

The proposed wiring and computing diagram separates the physical motor-enable circuit from networked computers, phones and AI services. No network or AI model can directly energize the motors.

```mermaid
flowchart TB
  subgraph Robot["Robot · safety and device plane"]
    direction TB
    subgraph HW["Independent traction circuitry"]
      off["Physical OFF<br/>cuts drive supply"]
      arm["Physical ARM edge<br/>hardware latch"]
      wd["NC bumper / external watchdog<br/>power / driver inhibit"]
      motor["Driver + wheels"]
      off ==>|energy isolation| motor
      arm ==>|default-off gate| motor
      wd ==>|asynchronous inhibit| arm
    end
    subgraph MCU["ESP32-S3"]
      local["Deterministic control<br/>encoder / sonar / no-progress<br/>lease and stop"]
      green["Green input<br/>parked event / moving stop"]
      sensors["Local sonar / encoder / NC status"]
      sensors --> local
      green --> local
      local ==>|bounded PWM| motor
      local ==>|MCU inhibit / heartbeat| wd
      arm -->|physical status only| local
    end
    subgraph Pi["Pi 4 · lean ROS 2 Jazzy"]
      gate["Motion authority + local reactive<br/>controller + velocity gate"]
      serial["Exclusive serial gateway"]
      status["Range / odometry / state / TF<br/>diagnostics"]
      router["Zenoh router"]
      charge["Conditional charge supervisor<br/>normally off"]
      gate -->|private local IPC| serial
      serial -->|state only| gate
      serial --> status
      status --> router
      router -->|fresh grant and permit| gate
      router -->|phone health| charge
    end
    serial <-->|"Wired framed USB serial<br/>challenge + lease / telemetry"| local
    subgraph Phone["Two separate iOS devices"]
      upper["Upper iPhone<br/>eyes · AV master · metadata"]
      lower["Lower iPhone<br/>mouth · optional camera"]
    end
    avsource["Independent stationary protected 5 V source"]
    avswitch["Two normally-off charge channels"]
    avsource --> avswitch
    charge -.->|policy / control only| avswitch
    avswitch -.->|one at a time; parked| upper
    avswitch -.->|one at a time; parked| lower
  end
  subgraph Edge["MacBook Pro · trusted local edge"]
    direction TB
    subgraph VM["Linux ARM64 VM · ROS 2 Jazzy"]
      gw["ROS / native gateway<br/>caregiver goal client"]
      fusion["Perception fusion / optional planning"]
      obs["Diagnostics / allowlisted recorder"]
      gw --> fusion
      gw --> obs
    end
    subgraph Native["Native macOS · separate processes"]
      bridge["Existing head_bridge<br/>AV / clock / session"]
      ui["Caregiver UI<br/>explicit bounded grant"]
      interaction["Interaction FSM<br/>games + intent validation"]
      broker["Inference broker<br/>policy / deadlines / health"]
      worker["Local model workers<br/>STT / TTS / vision / dialogue"]
      ui -->|authenticated confirm or stop| gw
      interaction <--> bridge
      interaction <--> broker
      broker <--> worker
    end
    gw <-->|restricted native API| bridge
    gw <-->|typed semantic API| interaction
    fusion <--> gw
  end
  router <-->|LAN Zenoh<br/>small ROS messages| gw
  upper <-->|local WS / qualified pairing| bridge
  lower <-->|local WS / qualified pairing| bridge
  broker -.->|optional bounded inference task<br/>outbound authenticated HTTPS| remote
  remote -.->|typed result only| broker
  subgraph Outside["Outside robot trust boundary"]
    remote["Mock / future remote worker<br/>no robot ROS or drive access"]
  end
```

The MCU's PWM alone cannot energize the driver without hardware enable. OFF
cuts traction energy even when Pi and phones continue to run. The two
phones never generate drive permission. The optional camera/media path is
direct to the Mac, not routed through the Pi. Charge switches depend on
electrical qualification; they do not power the phones via the Pi GPIO.
