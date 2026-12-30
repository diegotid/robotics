# 3. Electronics and power: separate energy from commands

[Guide index](README.md) · [Previous: mechanics](02-mechanics.md) · [Next: software and communications](04-software-and-communications.md)

If the motors are switched off, why might the face remain awake? Turtle Duo separates traction energy from computing and phone power. This lets a caregiver isolate the drive while retaining an explanation or a parked activity, provided the remaining system is healthy. Understanding that division begins with a few electrical quantities.

## Voltage, current, power and energy

**Voltage**, measured in volts (V), is an electrical potential difference. **Current**, measured in amperes (A), is the rate of electric charge flow. A supply's current rating states what it can support under specified conditions; it does not mean it forces that current through every connected load. Voltage and polarity must still match the load, and faults need protection.

For a simple direct-current estimate, power is voltage multiplied by current. A hypothetical 5 V load drawing 1 A uses 5 watts (W). **Energy** is power accumulated over time: sustaining 5 W for two hours uses 10 watt-hours (Wh). Watts describe the present rate; watt-hours describe an amount available or consumed.

As a synthetic example, a source delivering 20 usable Wh to a steady 5 W load would imply four hours. If conversion losses reduced that usable energy to 16 Wh, it would imply 3.2 hours. Neither calculation predicts Quillo's runtime. Display brightness, audio, inference bursts, temperature, cell condition and supply shutdown behavior vary. A bank's advertised charge capacity also cannot be compared directly with another voltage rail without the appropriate energy conversion.

## Follow three separate branches

![Functional Rev A electrical architecture showing traction, local enable, compute and conditional parked phone charging](../design/electrical.svg)

*Proposed functional architecture. Panel D is conditional parked charging. This diagram does not specify a released circuit, pinout or wiring procedure; exact components and protections remain unqualified.*

The proposed **traction branch** uses four matched nickel–metal hydride (NiMH) AA cells, nominally 4.8 V. It includes protection, an independently operated physical OFF and the motor driver. The kit's stock five-cell holder is not an approved substitution. A motor driver's **H-bridge** is an arrangement of electronic switches that can apply controlled voltage to a motor. Pulse-width modulation (PWM) varies the fraction of time it is driven. Driver capability does not authorize a direction: V1 still disables user reverse.

The **compute branch** uses a separate protected 5 V bank for the Pi and qualified peripherals, including the ESP's wired connection. It needs adequate voltage during transients, not just enough average energy. A brief voltage dip can reset a controller or corrupt its assumptions even if the battery is far from empty. Level protection and reference arrangements must prevent damage and unintended powering through signal or Universal Serial Bus (USB) connections.

Each **phone** retains its internal battery. Permanent Lightning connections are a cable-management proposal, not proof of data connectivity or permission to charge during motion. The conditional charging design uses an independent protected stationary source and two normally-off switching channels, initially one phone at a time while parked. The Pi sets policy; it does not provide charging power through its general-purpose input/output (GPIO) pins or USB ports.

## Starting, stopping and surviving a fault

A motor's current can rise sharply when starting or blocked. **Stall current** describes the blocked-shaft condition under stated supply conditions; normal running current does not establish it. The current review records conflicting motor references, including 0.47 A versus 2.8 A stall figures at 6 V. Choosing the smaller value would invent certainty. Actual motor identity, loaded performance and driver qualification remain release blockers.

A fuse protects against specified overcurrent conditions according to its rating and time behavior. An electronic current limit can bound current much sooner in normal control. Neither is automatically a substitute for independent traction isolation or a qualified safe force. The relevant wiring, connectors, driver, cells and cutoff must all tolerate the actual conditions.

Physical OFF, manual ARM and a watchdog serve distinct purposes. OFF interrupts traction energy. ARM deliberately enables a local latch only when its required conditions hold. A **watchdog** removes permission when qualifying controller activity ceases. The driver must default off during reset, loss of logic power and other defined faults; software cannot remotely set the physical latch.

Sending zero speed is different from disabling a driver, and both differ from proving the wheels stationary. An unpowered motor may coast. Energy can remain in components, and a supply can be backfed through an unintended path. These are reasons for measured electrical and mechanical tests rather than confidence from a block diagram.

## Charging and affordability need their own evidence

Charging policy is proposed to use fresh battery/thermal status and local electrical feedback. Missing or stale telemetry must not leave charging enabled; a finite hardware charge lease and normally-off outputs are required design elements. There is no assumed operating-system fixed charge cap on these phones. Their suitability and supervised endurance require validation, independently of whether a switch can deliver 5 V.

I keep the cost limit accumulated across the project, including necessary protection, tools, services and repair. An expected refund is not a realized refund. The complete reference remains over the €500 cap, so even an apparently compatible cheap part does not release a purchase. Safety functions remain required when the financial plan is revised.

**Explore further:** [power baseline](../platform/turtle-duo.md#3-traction-and-electrical-architecture), [technical bill of materials](../platform/turtle-duo-bom.md), [open motor, circuit and charging decisions](../platform/turtle-duo-review.md), [S01–S03, S09 and S13](../platform/turtle-duo-safety.md#verification-matrix).
