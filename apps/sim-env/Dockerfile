# Phase 1 simulation environment spike, on top of the ros2-link image.
#
# FROM the image built by apps/ros2-link/docker/build.sh (ROS 2 Jazzy, rmw_zenoh, probe, link-replay).
# The base Dockerfile is not edited. Build with ./build.sh (it builds the base first if it is missing).
#
# Each group of packages is its own RUN, so a failure names the group that broke. Packages are only
# downloaded here, at build time; nothing in the scripts needs the internet at run time.
#
# STATUS: built (5.28 GB, arm64) and run on an M1 Pro under Colima; results in README.md. The base
# image must be recent: an older robotics/ros2-mac:jazzy without /opt/replay breaks the replay check.
ARG BASE=robotics/ros2-mac:jazzy
FROM ${BASE}

# 0 = take the Gazebo Harmonic that the ROS repository provides through ros-jazzy-ros-gz.
# 1 = add the OSRF apt repository first and install gz-harmonic from it (fallback if the ROS
#     packages do not pull Gazebo in by themselves on arm64).
ARG ADD_OSRF_REPO=0
# 1 = also install MuJoCo in /opt/venv (plan B; only needed if Gazebo is not viable).
ARG WITH_MUJOCO=0

# 1. Software rendering stack, virtual display and small tools used by the scripts.
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      xvfb xauth x11-utils mesa-utils \
      libgl1-mesa-dri libegl1 libegl-mesa0 libgles2 libglx-mesa0 libosmesa6 \
      procps python3-venv python3-pip \
 && rm -rf /var/lib/apt/lists/*

# 2. Gazebo (Harmonic is the release that matches Jazzy) and its ROS bridge.
RUN if [ "${ADD_OSRF_REPO}" = "1" ]; then \
      apt-get update && apt-get install -y --no-install-recommends curl gnupg lsb-release ca-certificates \
      && curl -fsSL https://packages.osrfoundation.org/gazebo.gpg -o /usr/share/keyrings/pkgs-osrf-archive-keyring.gpg \
      && echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/pkgs-osrf-archive-keyring.gpg] http://packages.osrfoundation.org/gazebo/ubuntu-stable $(lsb_release -cs) main" \
           > /etc/apt/sources.list.d/gazebo-stable.list \
      && apt-get update && apt-get install -y --no-install-recommends gz-harmonic; \
    fi \
 && apt-get update \
 && apt-get install -y --no-install-recommends \
      ros-jazzy-ros-gz-sim ros-jazzy-ros-gz-bridge ros-jazzy-ros-gz-image \
 && rm -rf /var/lib/apt/lists/*

# 3. Navigation and SLAM (packages only; no configuration is written here).
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      ros-jazzy-navigation2 ros-jazzy-nav2-bringup ros-jazzy-slam-toolbox \
      ros-jazzy-robot-localization ros-jazzy-tf2-ros-py ros-jazzy-tf2-tools \
 && rm -rf /var/lib/apt/lists/*

# 4. Optional MuJoCo (plan B). A venv that sees the system packages, so rclpy is importable.
RUN if [ "${WITH_MUJOCO}" = "1" ]; then \
      python3 -m venv --system-site-packages /opt/venv && /opt/venv/bin/pip install --no-cache-dir mujoco; \
    fi

# The ROS packages above must not have moved rmw_zenoh away from the version the Pi has.
RUN test "$(dpkg-query -W ros-jazzy-rmw-zenoh-cpp)" = "$(cat /etc/rmw-zenoh-version)" \
 && dpkg-query -W ros-jazzy-rmw-zenoh-cpp

COPY scripts/ /opt/sim-env/scripts/
COPY worlds/ /opt/sim-env/worlds/
COPY mujoco/ /opt/sim-env/mujoco/
RUN chmod +x /opt/sim-env/scripts/*.sh

ENV SIM_ENV=/opt/sim-env \
    SIM_RESULTS=/results
WORKDIR /results
# Same entrypoint as the base: sources ROS 2 and, with ZENOH_ROUTER unset, configures no router.
CMD ["bash"]
