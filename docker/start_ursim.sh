#!/usr/bin/env bash
# Uruchamia symulator URSim (e-Series) pod adresem 192.168.56.101
# z zainstalowanym URCapem External Control. Nie wymaga ROS na hoscie.
# Uzycie: ./docker/start_ursim.sh [UR5|UR3|UR10]   (domyslnie UR5)
set -e
MODEL="${1:-UR5}"
URCAP_VERSION=1.0.5
URCAP_FILE="$HOME/.ursim/urcaps/externalcontrol-${URCAP_VERSION}.jar"

mkdir -p "$HOME/.ursim/programs" "$HOME/.ursim/urcaps"
if [ ! -f "$URCAP_FILE" ]; then
    curl -L -o "$URCAP_FILE" \
      "https://github.com/UniversalRobots/Universal_Robots_ExternalControl_URCap/releases/download/v${URCAP_VERSION}/externalcontrol-${URCAP_VERSION}.jar"
fi

docker network inspect ursim_net > /dev/null 2>&1 || \
    docker network create --subnet=192.168.56.0/24 ursim_net

echo "Panel robota: http://192.168.56.101:6080/vnc.html"
docker run --rm -it \
    --net ursim_net --ip 192.168.56.101 \
    -e ROBOT_MODEL="$MODEL" \
    -v "$HOME/.ursim/urcaps:/urcaps" \
    -v "$HOME/.ursim/programs:/ursim/programs" \
    --name ursim \
    universalrobots/ursim_e-series
