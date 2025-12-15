"""
Configuration settings for the IoT Object Detection System.
All configurable parameters are centralized here.
"""

import os
from datetime import timezone, timedelta

# =============================================================================
# MQTT BROKER CONFIGURATION
# =============================================================================
# Public brokers (no authentication required):
# - HiveMQ: broker.hivemq.com:1883
# - EMQX: broker.emqx.io:1883
# - Eclipse: mqtt.eclipseprojects.io:1883

MQTT_BROKER = os.getenv("MQTT_BROKER", "broker.hivemq.com")
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))
MQTT_KEEPALIVE = 60

# Unique namespace to avoid topic collisions on public broker
# Change this to your own identifier!
MQTT_NAMESPACE = os.getenv("MQTT_NAMESPACE", "mp2l/houss_iot_2025")

# MQTT Topics
MQTT_TOPIC_EVENTS = f"{MQTT_NAMESPACE}/events"
MQTT_TOPIC_COMMANDS = f"{MQTT_NAMESPACE}/commands"

# QoS levels: 0 = at most once, 1 = at least once, 2 = exactly once
MQTT_QOS = 1

# =============================================================================
# DEVICE CONFIGURATION
# =============================================================================
DEVICE_ID = os.getenv("DEVICE_ID", "laptop-webcam-01")

# Camera settings
CAMERA_INDEX = int(os.getenv("CAMERA_INDEX", 0))  # Default webcam
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480
CAMERA_FPS = 30

# =============================================================================
# OBJECT DETECTION CONFIGURATION
# =============================================================================
# Model choice: 'yolov8n', 'yolov8s', 'yolov8m' (n=nano/fastest, s=small, m=medium)
YOLO_MODEL = os.getenv("YOLO_MODEL", "yolov8n.pt")

# Detection confidence threshold (0.0 - 1.0)
DETECTION_CONFIDENCE_THRESHOLD = float(os.getenv("DETECTION_THRESHOLD", 0.5))

# Classes to detect (None = all classes, or list like ['person', 'car', 'dog'])
DETECTION_CLASSES = None  # Detect all COCO classes

# =============================================================================
# PUBLISHING CONFIGURATION
# =============================================================================
# Rate limiting: minimum seconds between publishes
PUBLISH_RATE_LIMIT_SECONDS = 1.0

# Publish "no detection" heartbeat every N seconds
NO_DETECTION_HEARTBEAT_SECONDS = 5.0

# Publish only on state change (reduces broker traffic)
PUBLISH_ON_STATE_CHANGE_ONLY = True

# =============================================================================
# TIMEZONE CONFIGURATION
# =============================================================================
# Africa/Tunis timezone (UTC+1)
TIMEZONE = timezone(timedelta(hours=1))
TIMEZONE_NAME = "Africa/Tunis"

# =============================================================================
# DATABASE CONFIGURATION
# =============================================================================
import pathlib

# Database file path (SQLite)
PROJECT_ROOT = pathlib.Path(__file__).parent.parent
DATABASE_PATH = PROJECT_ROOT / "data" / "detections.db"

# =============================================================================
# DASHBOARD CONFIGURATION
# =============================================================================
DASHBOARD_REFRESH_INTERVAL = 2  # seconds
DASHBOARD_MAX_ROWS_DISPLAY = 100

# =============================================================================
# LOGGING CONFIGURATION
# =============================================================================
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

# =============================================================================
# SUPPORTED COMMANDS
# =============================================================================
SUPPORTED_COMMANDS = [
    "ALARM_ON",
    "ALARM_OFF", 
    "SET_DETECTION_THRESHOLD",
    "PAUSE_DETECTION",
    "RESUME_DETECTION",
]

# =============================================================================
# HELPER FUNCTIONS
# =============================================================================
def get_config_summary() -> dict:
    """Return a summary of current configuration for logging/display."""
    return {
        "broker": f"{MQTT_BROKER}:{MQTT_PORT}",
        "namespace": MQTT_NAMESPACE,
        "device_id": DEVICE_ID,
        "events_topic": MQTT_TOPIC_EVENTS,
        "commands_topic": MQTT_TOPIC_COMMANDS,
        "model": YOLO_MODEL,
        "confidence_threshold": DETECTION_CONFIDENCE_THRESHOLD,
        "camera_index": CAMERA_INDEX,
        "database": str(DATABASE_PATH),
        "timezone": TIMEZONE_NAME,
    }


if __name__ == "__main__":
    # Print configuration summary when run directly
    import json
    print("=" * 60)
    print("IoT Object Detection System - Configuration")
    print("=" * 60)
    print(json.dumps(get_config_summary(), indent=2))
