# Backend module package
"""
IoT Object Detection Backend Module

This module contains:
- db.py: Database operations
- models.py: Data models
- subscriber_service.py: MQTT subscriber service
"""

from .db import DetectionDatabase, get_database
from .models import DetectionEvent, Command, DetectedObject, DetectionStats
