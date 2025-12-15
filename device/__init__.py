# Device module package
"""
IoT Object Detection Device Module

This module contains:
- config.py: Configuration settings
- mqtt_client.py: MQTT communication helper
- vision.py: Computer vision and object detection
- device_runtime.py: Main device runtime
"""

from .config import *
from .mqtt_client import MQTTClientWrapper, test_mqtt_connectivity
from .vision import ObjectDetector, WebcamCapture, DetectedObject
