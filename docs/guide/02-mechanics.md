# 2. Mechanics: making a small robot stand and move

[Guide index](README.md) · [Previous: meet Quillo](01-meet-quillo.md) · [Next: electronics and power](03-electronics-and-power.md)

Why can a robot with strong phone brackets still fall over when someone presses its button? Strength and stability answer different questions. Strength concerns whether parts bend, break or detach. Stability concerns whether the whole assembly remains supported. Turtle Duo needs both, including during parked interaction.

## Two wheels can steer without a steering joint

Turtle Duo uses **differential drive**. Each side wheel has its own motor. Equal forward wheel speeds ideally produce straight travel; different speeds produce a curve. The rear ball caster supports the chassis while allowing it to change heading. Unlike a steered car wheel, the caster does not choose the direction.

In an ideal rolling model, forward speed is the average of the two wheel speeds. Angular speed depends on their difference divided by the distance between wheel contacts, called the track width. These relationships explain the mechanism; they do not establish the real trajectory. Tyre compression, wheel-radius differences, caster resistance and slipping change the result. Actual loaded dimensions and feedback must be measured.

A turn also moves more than the robot's centre. The outside wheel, bumper corners, phone supports and cables trace different arcs. The **swept envelope** is all the space occupied during that maneuver. A clear point directly in front of one sensor cannot establish that the full turning envelope is clear. This is one reason the baseline permits only qualified short turns rather than unrestricted rotation.

## The support triangle matters more than the deck outline

![Rev A side, top and support-layout views with nominal dimensions](../design/layout.svg)

*Proposed/calculated Rev A geometry in millimetres. Vendor references and hypothetical contact points require measurement; this is not a drill template or manufacturing drawing.*

On a flat floor, the two wheel contacts and rear caster form a support triangle. The circular deck is not the support boundary: much of it can overhang the contacts. **Centre of gravity** describes the effective location of the assembly's weight. On a level stationary robot, its vertical projection needs an adequate margin inside the support triangle.

Mass is the amount of matter; weight is the gravitational force acting on that mass. Where the mass sits matters as well as how much there is. A synthetic comparison makes this intuitive: put the same heavy box near the floor of a small cart, then high above it. The total mass is unchanged, but the high box gives sideways forces and floor tilt more opportunity to overturn the cart.

This is why I place energy storage and other substantial components low where the layout allows. The phones remain relatively high because their screens must be visible. The design is a compromise between expression, access, wiring clearance and stability, not an exercise in minimizing height alone.

The current nominal calculation estimates a complete mass of 1.648 kg, a minimum horizontal stability margin of about 33.4 mm and an intrinsic tipping angle of about 21.6°. Those numbers belong to assumed masses and contacts. Other studied geometry produces smaller margins. Weighing the actual components, measuring their positions and checking supplier load limits remain necessary.

## A small force can have a large effect

**Torque**, or moment, is a force's turning effect: force multiplied by its perpendicular lever arm. A push high on the phones has a longer lever arm than the same push near the deck. The baseline's nominal screening calculation suggests that only about 2.36 N at a height of 229 mm could begin tipping a freely standing robot. This is a warning about the assumed geometry, not a measured force rating.

The front button can also create a tipping moment when pressed downward outside the effective support region. A bracket that survives a load test does not solve that whole-robot problem. Parked restraint, reachable input force, anti-tip pad engagement and full-assembly stability need separate evaluation with dummies. A person is never the load-test fixture.

## Retention and guarding complete the picture

**Positive retention** uses physical ledges, clips and end stops so a phone cannot escape merely because friction drops. Padded backers protect the device; braced supports resist leverage; independent secondary retention addresses a primary mount failure. Adhesive, a tight friction clamp or a charging cable cannot substitute for that arrangement. Two-bolt angle locking is proposed to keep the fixed pitch from drifting.

Visible drive wheels are conditional on protection against accessible pinch and snag points. The inner tyre-to-frame gap, axle and wiring deserve as much attention as sharp outer edges. A compliant bumper needs space to travel without colliding with fixed sensors or the wheels. Anti-tip pads must be assessed for catching on seams as well as preventing overturn.

I can use a mass spreadsheet and geometry script to find weak assumptions before handling hardware. They cannot establish actual fastener retention, phone-glass protection, caster loading or safe contact force. The next valid evidence must come from the specified unpowered fit checks and restrained dummy tests under their own release gates.

**Explore further:** [mechanical baseline](../platform/turtle-duo.md#2-mechanical-rev-a--proposed--calculated), [mass inputs](../design/masses.csv), [screening calculator](../design/check_layout.py), [safety matrix, especially S10–S12](../platform/turtle-duo-safety.md#verification-matrix).
