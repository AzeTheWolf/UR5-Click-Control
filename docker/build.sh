#!/usr/bin/env bash
# Buduje obraz ur5_click_control:latest
set -e
REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
docker build -f "$REPO_DIR/docker/Dockerfile" -t ur5_click_control:latest "$REPO_DIR"
