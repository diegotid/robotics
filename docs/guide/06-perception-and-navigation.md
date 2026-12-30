# 6. Perception and navigation: sensing is not knowing

[Guide index](README.md) · [Previous: Physical AI](05-physical-ai.md) · [Next: accessible interaction](07-accessible-interaction.md)

A sensor reading is evidence about the world, produced under particular conditions. It is not the world itself. A camera can miss a nearby low object, an ultrasonic sensor can return no echo, and a wheel can rotate without the robot advancing. Quillo's design needs to preserve these uncertainties rather than turn missing information into clearance.

## Cameras provide different kinds of information

An **image** contains pixel values. **Metadata** describes something derived from the image, such as a detected face box, capture time and validity. The current eyes-role phone supports anonymous face metadata. It does not provide a qualified dual-camera stream, metric depth or persistent identity tracking. Snapshot and WebRTC capture are refused by the current app on both roles; lower-role capture needs adaptation.

A face box can suggest where to draw pupils. It does not, by itself, tell the robot how far away someone is. Image size depends on object size, distance and camera optics. A bounding box without calibration and a valid geometric model cannot establish a safe stopping distance.

**Field of view** (FOV) is the angular span visible to a camera in a particular mode. Resolution, cropping and app orientation can change the usable view. **Intrinsic calibration** describes the camera's projection and distortion. **Extrinsic calibration** describes its position and orientation relative to the robot. Both need to match the actual capture mode and mounted geometry before metric fusion.

The [Rev A layout](../design/layout.svg) helps locate the proposed cameras, but does not measure their coverage. Both phones tilt back, so their front cameras look upward. The upper view is relatively more useful for floor visibility; the lower view is relatively more useful for faces. Neither can be assumed to see the region immediately beside the bumper.

Consider the baseline's illustrative geometry: upper lens height 0.197 m, upward pitch 15°, symmetric vertical FOV 50°. The lowest ray points only 10° below horizontal. On a flat floor its intersection is about `0.197 / tan(10°) = 1.12 m` from the lens. With a 30° upward pitch, the lower camera would see no flat floor under the same assumed FOV. These are geometric examples, not measured camera specifications or detection ranges. Lens offset, crop, brackets and actual ground targets still need checking.

Two viewpoints also do not automatically form **stereo vision**. The phones are asynchronous and have separate clocks, lenses and capture pipelines. Combining observations requires valid timing, calibration and uncertainty; otherwise they remain separate evidence. More cameras can add contradictions and processing cost as well as coverage.

## Local proximity and wheel feedback

The proposed local sensing uses four sequential ultrasonic range channels, wheel feedback and four normally closed bumper zones. Ultrasonic **sonar** estimates distance from echo travel time. Target angle, softness, size and nearby sensors affect echoes. Sequential triggering reduces interference but also means each direction is revisited less frequently.

No echo means **unknown**, not clear. A soft or angled target might fail to return a useful echo. If a sector required by the intended swept path is unknown, the permitted response is to inhibit or stop and ask for help. The sensing plan may need restriction or revision if it cannot establish useful coverage; vision cannot override that local veto.

An **encoder** measures rotation through electrical transitions. Combining wheel rotation with assumed radius and track gives **odometry**, an estimate of relative motion. Slip, missed counts and uncertain direction can make it wrong. The candidate single-channel feedback cannot certify signed travel or ground displacement. A moving wheel count is not proof that the chassis escaped an obstacle, and missing progress must not cause repeated pushing.

## What reactive navigation means for V1

Reactive navigation uses current local evidence and a bounded objective rather than requiring a global map. The intended V1 controller executes one finite forward segment, or a separately qualified short turn, within distance, duration and speed bounds. Physical ARM, a fresh caregiver-authorized goal, a live edge permit and valid local sensing are still required.

This gives a concrete behavior to test: proceed only within the qualified sector, slow or stop as required, finish or terminate the task, and ask for assistance. It does not include automatic reverse, contact recovery, retry or whole-home exploration. If required information is absent, remaining parked is a valid outcome.

## Mapping is a later research question

**Localization** estimates where the robot is in a reference frame. **Mapping** represents the environment. **Simultaneous Localization and Mapping** (SLAM) estimates both together. **Nav2** is a ROS 2 navigation framework that needs suitable localization, odometry, transforms and obstacle representations; it does not create trustworthy sensor evidence by its name alone.

The earlier custom-base simulation used a different geometry and laser-based pipeline. Its outcomes cannot qualify Turtle Duo. The current E13 research proposal instead investigates visual odometry/SLAM using existing phones and edge compute, initially in replay and shadow mode. It is post-V1 work, not a reinstated lidar purchase or V1 delivery dependency. Sparse sonar readings must not be disguised as a complete laser scan or free-space map.

I can preserve reactive V1 even if visual mapping proves impractical. Learning that the available cameras cannot support a reliable mapping mode is more useful than presenting an attractive map without evidence.

**Explore further:** [perception and progressive navigation](../software/turtle-duo-distributed-architecture.md#6-perception-and-progressive-navigation), [local sensing requirements S06–S09](../platform/turtle-duo-safety.md#verification-matrix), [E13 proposal](../software/turtle-duo-inference-experiments.md#9-e13-post-v1-visual-slam-and-nav2).
