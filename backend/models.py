"""
Data Models for IoT Object Detection System.
Pydantic models for data validation and serialization.
"""

from datetime import datetime
from typing import List, Dict, Optional
from dataclasses import dataclass, field, asdict
import json


@dataclass
class BoundingBox:
    """Bounding box coordinates."""
    x1: int
    y1: int
    x2: int
    y2: int
    
    def to_list(self) -> List[int]:
        return [self.x1, self.y1, self.x2, self.y2]
    
    @classmethod
    def from_list(cls, coords: List[int]) -> 'BoundingBox':
        return cls(x1=coords[0], y1=coords[1], x2=coords[2], y2=coords[3])


@dataclass
class DetectedObject:
    """Represents a single detected object."""
    label: str
    confidence: float
    bbox: List[int]
    
    def to_dict(self) -> Dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'DetectedObject':
        return cls(
            label=data['label'],
            confidence=data['confidence'],
            bbox=data['bbox'],
        )


@dataclass
class DetectionEvent:
    """Represents a detection event from the device."""
    device_id: str
    timestamp_iso: str
    detected: bool
    objects: List[DetectedObject] = field(default_factory=list)
    frame_id: int = 0
    
    def to_dict(self) -> Dict:
        return {
            'device_id': self.device_id,
            'timestamp_iso': self.timestamp_iso,
            'detected': self.detected,
            'objects': [obj.to_dict() for obj in self.objects],
            'frame_id': self.frame_id,
        }
    
    def to_json(self) -> str:
        return json.dumps(self.to_dict())
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'DetectionEvent':
        objects = [DetectedObject.from_dict(obj) for obj in data.get('objects', [])]
        return cls(
            device_id=data['device_id'],
            timestamp_iso=data['timestamp_iso'],
            detected=data['detected'],
            objects=objects,
            frame_id=data.get('frame_id', 0),
        )
    
    @classmethod
    def from_json(cls, json_str: str) -> 'DetectionEvent':
        return cls.from_dict(json.loads(json_str))
    
    @property
    def top_object(self) -> Optional[DetectedObject]:
        """Get the object with highest confidence."""
        if not self.objects:
            return None
        return max(self.objects, key=lambda x: x.confidence)
    
    @property
    def object_count(self) -> int:
        """Get the number of detected objects."""
        return len(self.objects)


@dataclass
class Command:
    """Represents a command sent to a device."""
    timestamp_iso: str
    target_device_id: str
    command: str
    params: Dict = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        return asdict(self)
    
    def to_json(self) -> str:
        return json.dumps(self.to_dict())
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'Command':
        return cls(
            timestamp_iso=data['timestamp_iso'],
            target_device_id=data['target_device_id'],
            command=data['command'],
            params=data.get('params', {}),
        )
    
    @classmethod
    def from_json(cls, json_str: str) -> 'Command':
        return cls.from_dict(json.loads(json_str))


@dataclass
class DetectionStats:
    """Statistics about detections."""
    total_events: int = 0
    events_with_detection: int = 0
    events_without_detection: int = 0
    top_classes: List[Dict] = field(default_factory=list)
    per_hour: List[Dict] = field(default_factory=list)
    period_hours: int = 24
    
    @property
    def detection_rate(self) -> float:
        """Calculate the detection rate."""
        if self.total_events == 0:
            return 0.0
        return self.events_with_detection / self.total_events


# Supported commands
SUPPORTED_COMMANDS = [
    "ALARM_ON",
    "ALARM_OFF",
    "SET_DETECTION_THRESHOLD",
    "PAUSE_DETECTION",
    "RESUME_DETECTION",
]


def validate_command(command: str) -> bool:
    """Check if a command is supported."""
    return command in SUPPORTED_COMMANDS


if __name__ == "__main__":
    # Test the models
    print("Testing data models...")
    
    # Create a detection event
    event = DetectionEvent(
        device_id="test-device",
        timestamp_iso=datetime.now().isoformat(),
        detected=True,
        objects=[
            DetectedObject(label="person", confidence=0.95, bbox=[100, 100, 200, 300]),
            DetectedObject(label="dog", confidence=0.87, bbox=[300, 200, 400, 350]),
        ],
        frame_id=1,
    )
    
    print(f"Event: {event.to_json()}")
    print(f"Top object: {event.top_object}")
    print(f"Object count: {event.object_count}")
    
    # Create a command
    cmd = Command(
        timestamp_iso=datetime.now().isoformat(),
        target_device_id="test-device",
        command="ALARM_ON",
        params={"duration_sec": 5},
    )
    
    print(f"Command: {cmd.to_json()}")
    print(f"Valid: {validate_command(cmd.command)}")
