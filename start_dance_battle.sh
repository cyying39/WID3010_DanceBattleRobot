#!/bin/bash
GAME_DIR="/home/mustar/Downloads/Robots_DanceBattle"
source /opt/ros/noetic/setup.bash
source /home/mustar/catkin_ws/devel/setup.bash

echo "============================================"
echo "   DanceBattleRobot — Juno2 Launcher"
echo "============================================"

echo "[1/6] Cleaning up old processes..."
pkill -f "roscore" 2>/dev/null || true
pkill -f "usb_cam_node" 2>/dev/null || true
pkill -f "google_tts" 2>/dev/null || true
pkill -f "google_sr" 2>/dev/null || true
pkill -f "main.py" 2>/dev/null || true
sleep 2

echo "[2/6] Starting roscore..."
roscore &
sleep 3

echo "[3/6] Starting Juno2 camera (/dev/video2)..."
rosrun usb_cam usb_cam_node _video_device:=/dev/video2 _image_width:=640 _image_height:=480 _pixel_format:=yuyv _framerate:=15 &
sleep 6

echo "[4/6] Starting TTS..."
rosrun robotedge_speech google_tts.py &
sleep 2

echo "[5/6] Starting Speech Recognition..."
rosrun robotedge_speech google_sr.py &
sleep 2

echo "[6/6] Starting game..."
echo "Say 'start game' or press SPACE to begin!"
cd "$GAME_DIR"
python3 main.py

echo "Shutting down..."
pkill -f "roscore" 2>/dev/null || true
pkill -f "usb_cam_node" 2>/dev/null || true
pkill -f "google_tts" 2>/dev/null || true
pkill -f "google_sr" 2>/dev/null || true
echo "Done!"
