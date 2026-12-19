# Obraz z ROS 2 Humble, sterownikiem UR, usb_cam i paczka ur5_click_control.
# Budowanie (z katalogu glownego repozytorium):  ./docker/build.sh
FROM osrf/ros:humble-desktop

ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
        ros-humble-ur-robot-driver \
        ros-humble-usb-cam \
        ros-humble-cv-bridge \
        python3-opencv \
    && rm -rf /var/lib/apt/lists/*

# DDS tylko przez UDP - pewna komunikacja kontener <-> host
COPY docker/fastdds_udp.xml /fastdds_udp.xml
ENV FASTRTPS_DEFAULT_PROFILES_FILE=/fastdds_udp.xml

WORKDIR /ros2_ws
COPY src/ur5_click_control src/ur5_click_control
RUN . /opt/ros/humble/setup.sh && colcon build

RUN echo "source /opt/ros/humble/setup.bash" >> /root/.bashrc \
    && echo "source /ros2_ws/install/setup.bash" >> /root/.bashrc

COPY docker/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh
ENTRYPOINT ["/entrypoint.sh"]
CMD ["ros2", "launch", "ur5_click_control", "ur5_click_control.launch.py"]
