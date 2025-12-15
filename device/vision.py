"""
Computer Vision Module for IoT Object Detection System.
Handles webcam capture and YOLOv8 object detection.
"""

import time
import logging
from typing import List, Dict, Tuple, Optional, Generator
from dataclasses import dataclass

import cv2
import numpy as np

# Import config - handle both package and direct imports
try:
    from . import config
except ImportError:
    import config

# Setup logging
logging.basicConfig(level=getattr(logging, config.LOG_LEVEL), format=config.LOG_FORMAT)
logger = logging.getLogger(__name__)


@dataclass
class DetectedObject:
    """Represents a detected object with its properties."""
    label: str
    confidence: float
    bbox: Tuple[int, int, int, int]  # x1, y1, x2, y2
    class_id: int = -1

    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "label": self.label,
            "confidence": round(self.confidence, 3),
            "bbox": list(self.bbox),
        }


class ObjectDetector:
    """
    YOLOv8-based object detector for real-time detection.
    """

    def __init__(
        self,
        model_name: str = None,
        confidence_threshold: float = None,
        target_classes: List[str] = None,
    ):
        """
        Initialize the object detector.

        Args:
            model_name: YOLOv8 model name (e.g., 'yolov8n.pt')
            confidence_threshold: Minimum confidence for detections
            target_classes: List of class names to detect (None = all)
        """
        self.model_name = model_name or config.YOLO_MODEL
        self.confidence_threshold = confidence_threshold or config.DETECTION_CONFIDENCE_THRESHOLD
        self.target_classes = target_classes or config.DETECTION_CLASSES
        self.model = None
        self.class_names = []
        
        self._load_model()

    def _load_model(self):
        """Load the YOLOv8 model."""
        try:
            from ultralytics import YOLO
            
            logger.info(f"🔄 Loading YOLOv8 model: {self.model_name}")
            self.model = YOLO(self.model_name)
            self.class_names = self.model.names
            logger.info(f"✅ Model loaded successfully. Classes: {len(self.class_names)}")
            
        except ImportError:
            logger.error("❌ Ultralytics not installed. Run: pip install ultralytics")
            raise
        except Exception as e:
            logger.error(f"❌ Failed to load model: {e}")
            raise

    def detect(self, frame: np.ndarray) -> List[DetectedObject]:
        """
        Run object detection on a frame.

        Args:
            frame: BGR image as numpy array

        Returns:
            List of DetectedObject instances
        """
        if self.model is None:
            logger.warning("Model not loaded")
            return []

        try:
            # Run inference
            results = self.model(frame, conf=self.confidence_threshold, verbose=False)
            
            detections = []
            for result in results:
                boxes = result.boxes
                if boxes is None:
                    continue
                
                for box in boxes:
                    # Extract detection info
                    class_id = int(box.cls[0])
                    confidence = float(box.conf[0])
                    bbox = tuple(map(int, box.xyxy[0].tolist()))
                    label = self.class_names.get(class_id, f"class_{class_id}")
                    
                    # Filter by target classes if specified
                    if self.target_classes and label not in self.target_classes:
                        continue
                    
                    detections.append(DetectedObject(
                        label=label,
                        confidence=confidence,
                        bbox=bbox,
                        class_id=class_id,
                    ))
            
            return detections
            
        except Exception as e:
            logger.error(f"Detection error: {e}")
            return []

    def set_confidence_threshold(self, threshold: float):
        """Update the confidence threshold."""
        self.confidence_threshold = max(0.0, min(1.0, threshold))
        logger.info(f"📊 Confidence threshold updated to: {self.confidence_threshold}")


class WebcamCapture:
    """
    Webcam capture handler with frame buffering and FPS tracking.
    """

    def __init__(
        self,
        camera_index: int = None,
        width: int = None,
        height: int = None,
        fps: int = None,
    ):
        """
        Initialize webcam capture.

        Args:
            camera_index: Camera device index
            width: Frame width
            height: Frame height
            fps: Target frames per second
        """
        self.camera_index = camera_index if camera_index is not None else config.CAMERA_INDEX
        self.width = width or config.CAMERA_WIDTH
        self.height = height or config.CAMERA_HEIGHT
        self.fps = fps or config.CAMERA_FPS
        
        self.cap: Optional[cv2.VideoCapture] = None
        self.is_opened = False
        
        # FPS tracking
        self._frame_times = []
        self._fps_window = 30  # Average over N frames
        self.current_fps = 0.0
        
        # Frame counter
        self.frame_count = 0

    def open(self) -> bool:
        """
        Open the webcam.

        Returns:
            True if webcam opened successfully
        """
        try:
            logger.info(f"📷 Opening camera {self.camera_index}...")
            
            # Try DirectShow on Windows for better compatibility
            self.cap = cv2.VideoCapture(self.camera_index, cv2.CAP_DSHOW)
            
            if not self.cap.isOpened():
                # Fallback to default backend
                self.cap = cv2.VideoCapture(self.camera_index)
            
            if not self.cap.isOpened():
                logger.error(f"❌ Failed to open camera {self.camera_index}")
                return False
            
            # Set camera properties
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
            self.cap.set(cv2.CAP_PROP_FPS, self.fps)
            
            # Verify actual settings
            actual_width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            actual_height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            actual_fps = self.cap.get(cv2.CAP_PROP_FPS)
            
            logger.info(f"✅ Camera opened: {actual_width}x{actual_height} @ {actual_fps:.1f} FPS")
            
            self.is_opened = True
            return True
            
        except Exception as e:
            logger.error(f"❌ Camera error: {e}")
            return False

    def read(self) -> Tuple[bool, Optional[np.ndarray]]:
        """
        Read a frame from the webcam.

        Returns:
            Tuple of (success, frame)
        """
        if not self.is_opened or self.cap is None:
            return False, None
        
        ret, frame = self.cap.read()
        
        if ret:
            self.frame_count += 1
            self._update_fps()
        
        return ret, frame

    def _update_fps(self):
        """Update FPS calculation."""
        current_time = time.time()
        self._frame_times.append(current_time)
        
        # Keep only recent frame times
        if len(self._frame_times) > self._fps_window:
            self._frame_times = self._frame_times[-self._fps_window:]
        
        # Calculate FPS
        if len(self._frame_times) >= 2:
            time_diff = self._frame_times[-1] - self._frame_times[0]
            if time_diff > 0:
                self.current_fps = (len(self._frame_times) - 1) / time_diff

    def release(self):
        """Release the webcam."""
        if self.cap is not None:
            self.cap.release()
            self.is_opened = False
            logger.info("📷 Camera released")


def draw_detections(
    frame: np.ndarray,
    detections: List[DetectedObject],
    show_confidence: bool = True,
    box_color: Tuple[int, int, int] = (0, 255, 0),
    text_color: Tuple[int, int, int] = (0, 255, 0),
    thickness: int = 2,
) -> np.ndarray:
    """
    Draw detection boxes and labels on a frame.

    Args:
        frame: Input BGR image
        detections: List of DetectedObject instances
        show_confidence: Whether to show confidence scores
        box_color: Bounding box color (BGR)
        text_color: Text color (BGR)
        thickness: Line thickness

    Returns:
        Frame with drawn detections
    """
    output = frame.copy()
    
    for det in detections:
        x1, y1, x2, y2 = det.bbox
        
        # Draw bounding box
        cv2.rectangle(output, (x1, y1), (x2, y2), box_color, thickness)
        
        # Prepare label text
        if show_confidence:
            label_text = f"{det.label}: {det.confidence:.2f}"
        else:
            label_text = det.label
        
        # Calculate text size for background
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = 0.6
        (text_width, text_height), baseline = cv2.getTextSize(
            label_text, font, font_scale, thickness
        )
        
        # Draw text background
        cv2.rectangle(
            output,
            (x1, y1 - text_height - 10),
            (x1 + text_width + 5, y1),
            box_color,
            -1,  # Filled
        )
        
        # Draw text
        cv2.putText(
            output,
            label_text,
            (x1 + 2, y1 - 5),
            font,
            font_scale,
            (0, 0, 0),  # Black text on colored background
            thickness,
        )
    
    return output


def draw_overlay(
    frame: np.ndarray,
    fps: float = 0.0,
    detection_count: int = 0,
    alarm_state: str = "OFF",
    paused: bool = False,
    threshold: float = 0.5,
) -> np.ndarray:
    """
    Draw status overlay on frame.

    Args:
        frame: Input BGR image
        fps: Current FPS
        detection_count: Number of objects detected
        alarm_state: Current alarm state
        paused: Whether detection is paused
        threshold: Current confidence threshold

    Returns:
        Frame with overlay
    """
    output = frame.copy()
    height, width = output.shape[:2]
    
    # Create semi-transparent overlay for text background (top bar only)
    overlay_height = 90
    
    # Create a semi-transparent black bar at the top
    overlay = output.copy()
    cv2.rectangle(overlay, (0, 0), (width, overlay_height), (0, 0, 0), -1)
    
    # Only blend the top portion
    output[0:overlay_height, :] = cv2.addWeighted(
        overlay[0:overlay_height, :], 0.6, 
        output[0:overlay_height, :], 0.4, 0
    )
    
    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = 0.5
    color = (255, 255, 255)
    thickness = 1
    
    # Draw stats
    y_offset = 20
    cv2.putText(output, f"FPS: {fps:.1f}", (10, y_offset), font, font_scale, color, thickness)
    cv2.putText(output, f"Objects: {detection_count}", (150, y_offset), font, font_scale, color, thickness)
    cv2.putText(output, f"Threshold: {threshold:.2f}", (300, y_offset), font, font_scale, color, thickness)
    
    y_offset = 45
    # Alarm state with color coding
    alarm_color = (0, 0, 255) if alarm_state == "ON" else (0, 255, 0)
    cv2.putText(output, f"ALARM: {alarm_state}", (10, y_offset), font, font_scale, alarm_color, thickness)
    
    # Paused state
    if paused:
        cv2.putText(output, "PAUSED", (150, y_offset), font, font_scale, (0, 165, 255), thickness)
    else:
        cv2.putText(output, "RUNNING", (150, y_offset), font, font_scale, (0, 255, 0), thickness)
    
    y_offset = 70
    cv2.putText(output, "Press 'q' to quit | 'p' to pause | 'a' to toggle alarm", 
                (10, y_offset), font, 0.4, (200, 200, 200), 1)
    
    return output


def test_camera(camera_index: int = None, duration: int = 5) -> bool:
    """
    Test camera accessibility.

    Args:
        camera_index: Camera index to test
        duration: Test duration in seconds

    Returns:
        True if camera works
    """
    camera_index = camera_index if camera_index is not None else config.CAMERA_INDEX
    
    logger.info(f"🧪 Testing camera {camera_index} for {duration} seconds...")
    
    cam = WebcamCapture(camera_index=camera_index)
    
    if not cam.open():
        return False
    
    start_time = time.time()
    frame_count = 0
    
    while (time.time() - start_time) < duration:
        ret, frame = cam.read()
        if ret:
            frame_count += 1
        time.sleep(0.033)  # ~30 FPS
    
    cam.release()
    
    if frame_count > 0:
        avg_fps = frame_count / duration
        logger.info(f"✅ Camera test PASSED: {frame_count} frames, {avg_fps:.1f} FPS")
        return True
    else:
        logger.error("❌ Camera test FAILED: No frames captured")
        return False


if __name__ == "__main__":
    # Test the vision module
    print("=" * 60)
    print("Vision Module Test")
    print("=" * 60)
    
    # Test camera
    if test_camera(duration=3):
        print("\nTesting object detection...")
        
        # Initialize detector
        detector = ObjectDetector()
        cam = WebcamCapture()
        
        if cam.open():
            print("Press 'q' to quit")
            
            while True:
                ret, frame = cam.read()
                if not ret:
                    break
                
                # Run detection
                detections = detector.detect(frame)
                
                # Draw results
                frame = draw_detections(frame, detections)
                frame = draw_overlay(frame, fps=cam.current_fps, detection_count=len(detections))
                
                cv2.imshow("Object Detection Test", frame)
                
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
            
            cam.release()
            cv2.destroyAllWindows()
    
    print("Test complete.")
