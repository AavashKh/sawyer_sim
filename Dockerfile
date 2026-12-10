FROM osrf/ros:melodic-desktop-full

ENV DEBIAN_FRONTEND=noninteractive
SHELL ["/bin/bash", "-c"]

# 1. Bypass EOL bionic signature checks and install base tools
RUN ulimit -n 1024 && \
    rm -f /etc/apt/sources.list.d/*.list && \
    sed -i 's/^deb /deb [trusted=yes] /g' /etc/apt/sources.list && \
    apt-get update && \
    apt-get install -y --no-install-recommends \
      ca-certificates \
      curl \
      lsb-release \
      git

# 2. Add the archived ROS Melodic repo and install Sawyer simulation dependencies
RUN ulimit -n 1024 && \
    echo "deb [trusted=yes arch=$(dpkg --print-architecture)] http://packages.ros.org/ros/ubuntu $(lsb_release -cs) main" \
      > /etc/apt/sources.list.d/ros1-latest.list && \
    apt-get update && \
    apt-get install -y \
      python-wstool \
      mesa-utils \
      ros-melodic-gazebo-ros-control \
      ros-melodic-ros-control \
      ros-melodic-ros-controllers \
      ros-melodic-control-toolbox \
      ros-melodic-realtime-tools \
      ros-melodic-hardware-interface \
      ros-melodic-xacro \
      ros-melodic-tf-conversions \
      ros-melodic-kdl-parser \
      ros-melodic-joystick-drivers \
    && rm -rf /var/lib/apt/lists/*

# 3. Install Sawyer simulation ROS dependencies (Gazebo 9 is already in the base image)
RUN apt-get update && apt-get install -y \
      ros-melodic-gazebo-ros-control \
      ros-melodic-ros-control \
      ros-melodic-ros-controllers \
      ros-melodic-control-toolbox \
      ros-melodic-realtime-tools \
      ros-melodic-hardware-interface \
      ros-melodic-xacro \
      ros-melodic-tf-conversions \
      ros-melodic-kdl-parser \
      ros-melodic-joystick-drivers \
    && rm -rf /var/lib/apt/lists/*

# Create Catkin workspace and fetch Sawyer repositories
WORKDIR /root/ros_ws/src
RUN wstool init . && \
    git clone https://github.com/RethinkRobotics/sawyer_simulator.git && \
    git clone -b melodic-devel https://github.com/RethinkRobotics-opensource/sns_ik.git && \
    wstool merge sawyer_simulator/sawyer_simulator.rosinstall && \
    wstool update

# Copy intera.sh helper and build workspace
WORKDIR /root/ros_ws
RUN cp src/intera_sdk/intera.sh . && chmod +x intera.sh && \
    source /opt/ros/melodic/setup.bash && \
    catkin_make

RUN echo "source /opt/ros/melodic/setup.bash" >> /root/.bashrc && \
    echo "source /root/ros_ws/devel/setup.bash" >> /root/.bashrc

CMD ["bash"]
