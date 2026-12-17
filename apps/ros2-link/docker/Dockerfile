# ROS 2 Jazzy environment for the Mac side of the Pi <-> Mac link.
#
# Build context is apps/ros2-link (see build.sh). The image holds everything that was lost
# when the throwaway container closed: ROS 2 Jazzy, rmw_zenoh, the demo nodes, the probe and
# the entrypoint that writes the zenoh client-session settings from one variable (ZENOH_ROUTER).
# The router address is NOT baked in: it is given at run time, so the image stays free of
# network details and works from any network.
#
# arm64 on an Apple Silicon Mac under Colima (aarch64 VM); the same file builds for amd64.
FROM ros:jazzy-ros-base

# Pin rmw_zenoh to the version installed on the Pi (both sides must match), for example
#   ./build.sh --build-arg RMW_ZENOH_VERSION='0.2.13-*'
# Empty = whatever the ROS apt repository offers today. check-versions.sh compares both sides.
ARG RMW_ZENOH_VERSION=""

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      "ros-jazzy-rmw-zenoh-cpp${RMW_ZENOH_VERSION:+=${RMW_ZENOH_VERSION}}" \
      ros-jazzy-demo-nodes-cpp \
      iputils-ping iproute2 netcat-openbsd less \
 && rm -rf /var/lib/apt/lists/* \
 && dpkg-query -W ros-jazzy-rmw-zenoh-cpp | tee /etc/rmw-zenoh-version

COPY probe/ /opt/probe/
COPY replay/ /opt/replay/
COPY docker/entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod +x /usr/local/bin/entrypoint.sh \
 && printf '#!/bin/sh\nexec python3 /opt/probe/latency_probe.py "$@"\n' > /usr/local/bin/probe \
 && printf '#!/bin/sh\nexec python3 /opt/replay/link_replay.py "$@"\n' > /usr/local/bin/link-replay \
 && chmod +x /usr/local/bin/probe /usr/local/bin/link-replay \
 && mkdir -p /results

ENV RMW_IMPLEMENTATION=rmw_zenoh_cpp \
    PROBE_OUT=/results
WORKDIR /results

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
CMD ["bash"]
