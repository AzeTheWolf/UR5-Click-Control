#!/usr/bin/env bash
# Uruchamia projekt w kontenerze (kamera + node'y + sterownik UR + RViz).
# Dodatkowe argumenty trafiaja do ros2 launch, np.:
#   ./docker/run.sh input:=aruco
#   ./docker/run.sh mode:=pan launch_rviz:=false
# Terminal w kontenerze zamiast launcha:
#   ./docker/run.sh bash
set -e
xhost +local:root > /dev/null

DEVICES=()
for dev in /dev/video* /dev/dri; do
    [ -e "$dev" ] && DEVICES+=(--device "$dev")
done

if [ "$1" = "bash" ]; then
    CMD=(bash)
else
    CMD=(ros2 launch ur5_click_control ur5_click_control.launch.py "$@")
fi

docker run -it --rm \
    --net=host --ipc=host \
    -e DISPLAY -e QT_X11_NO_MITSHM=1 -e LIBGL_ALWAYS_SOFTWARE \
    -e ROS_DOMAIN_ID="${ROS_DOMAIN_ID:-0}" \
    -v /tmp/.X11-unix:/tmp/.X11-unix:rw \
    "${DEVICES[@]}" \
    --name ur5_click_control \
    ur5_click_control:latest \
    "${CMD[@]}"
