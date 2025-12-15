"""
MQTT Client Helper Module for IoT Object Detection System.
Provides robust MQTT connection, publishing, and subscription handling.
"""

import json
import time
import threading
import logging
from datetime import datetime
from typing import Callable, Optional, Any, Dict, List

import paho.mqtt.client as mqtt

# Import config - handle both package and direct imports
try:
    from . import config
except ImportError:
    import config

# Setup logging
logging.basicConfig(level=getattr(logging, config.LOG_LEVEL), format=config.LOG_FORMAT)
logger = logging.getLogger(__name__)


class MQTTClientWrapper:
    """
    Wrapper class for Paho MQTT client with automatic reconnection,
    message queuing, and callback management.
    """

    def __init__(
        self,
        broker: str = None,
        port: int = None,
        client_id: str = None,
        on_message_callback: Callable = None,
        on_connect_callback: Callable = None,
        on_disconnect_callback: Callable = None,
    ):
        """
        Initialize the MQTT client wrapper.

        Args:
            broker: MQTT broker hostname (default from config)
            port: MQTT broker port (default from config)
            client_id: Unique client identifier
            on_message_callback: Callback for received messages
            on_connect_callback: Callback for connection events
            on_disconnect_callback: Callback for disconnection events
        """
        self.broker = broker or config.MQTT_BROKER
        self.port = port or config.MQTT_PORT
        self.client_id = client_id or f"{config.DEVICE_ID}-{int(time.time())}"
        
        # Callbacks
        self._user_on_message = on_message_callback
        self._user_on_connect = on_connect_callback
        self._user_on_disconnect = on_disconnect_callback
        
        # State tracking
        self.is_connected = False
        self.subscribed_topics: List[str] = []
        self._reconnect_delay = 1
        self._max_reconnect_delay = 60
        
        # Rate limiting for publishing
        self._last_publish_time: Dict[str, float] = {}
        
        # Create MQTT client
        self.client = mqtt.Client(client_id=self.client_id, clean_session=True)
        
        # Set callbacks
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_message = self._on_message
        self.client.on_publish = self._on_publish
        
        logger.info(f"MQTT Client initialized: {self.client_id}")

    def _on_connect(self, client, userdata, flags, rc):
        """Internal callback for connection events."""
        if rc == 0:
            self.is_connected = True
            self._reconnect_delay = 1  # Reset reconnect delay
            logger.info(f"✅ Connected to MQTT broker: {self.broker}:{self.port}")
            
            # Re-subscribe to topics after reconnection
            for topic in self.subscribed_topics:
                self.client.subscribe(topic, qos=config.MQTT_QOS)
                logger.info(f"📥 Re-subscribed to: {topic}")
            
            if self._user_on_connect:
                self._user_on_connect(client, userdata, flags, rc)
        else:
            error_messages = {
                1: "Incorrect protocol version",
                2: "Invalid client identifier",
                3: "Server unavailable",
                4: "Bad username or password",
                5: "Not authorized",
            }
            error_msg = error_messages.get(rc, f"Unknown error (code {rc})")
            logger.error(f"❌ Connection failed: {error_msg}")

    def _on_disconnect(self, client, userdata, rc):
        """Internal callback for disconnection events."""
        self.is_connected = False
        
        if rc == 0:
            logger.info("🔌 Disconnected from MQTT broker (clean)")
        else:
            logger.warning(f"⚠️ Unexpected disconnect (rc={rc}). Will attempt reconnect...")
        
        if self._user_on_disconnect:
            self._user_on_disconnect(client, userdata, rc)

    def _on_message(self, client, userdata, msg):
        """Internal callback for received messages."""
        try:
            topic = msg.topic
            payload = msg.payload.decode('utf-8')
            
            logger.debug(f"📨 Received on {topic}: {payload[:100]}...")
            
            # Try to parse as JSON
            try:
                payload_data = json.loads(payload)
            except json.JSONDecodeError:
                payload_data = payload
            
            if self._user_on_message:
                self._user_on_message(topic, payload_data, msg)
                
        except Exception as e:
            logger.error(f"Error processing message: {e}")

    def _on_publish(self, client, userdata, mid):
        """Internal callback for publish confirmation."""
        logger.debug(f"📤 Message published (mid={mid})")

    def connect(self, blocking: bool = True) -> bool:
        """
        Connect to the MQTT broker.

        Args:
            blocking: If True, wait for connection to establish

        Returns:
            True if connected successfully, False otherwise
        """
        try:
            logger.info(f"🔗 Connecting to {self.broker}:{self.port}...")
            self.client.connect(self.broker, self.port, keepalive=config.MQTT_KEEPALIVE)
            
            # Start the network loop in a background thread
            self.client.loop_start()
            
            if blocking:
                # Wait for connection to establish
                timeout = 10
                start_time = time.time()
                while not self.is_connected and (time.time() - start_time) < timeout:
                    time.sleep(0.1)
                
                if not self.is_connected:
                    logger.error("Connection timeout")
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Connection error: {e}")
            return False

    def disconnect(self):
        """Disconnect from the MQTT broker gracefully."""
        logger.info("🔌 Disconnecting from MQTT broker...")
        self.client.loop_stop()
        self.client.disconnect()
        self.is_connected = False

    def subscribe(self, topic: str, qos: int = None) -> bool:
        """
        Subscribe to an MQTT topic.

        Args:
            topic: Topic string to subscribe to
            qos: Quality of Service level

        Returns:
            True if subscription was successful
        """
        qos = qos if qos is not None else config.MQTT_QOS
        
        try:
            result, mid = self.client.subscribe(topic, qos=qos)
            if result == mqtt.MQTT_ERR_SUCCESS:
                if topic not in self.subscribed_topics:
                    self.subscribed_topics.append(topic)
                logger.info(f"📥 Subscribed to: {topic}")
                return True
            else:
                logger.error(f"Failed to subscribe to {topic}")
                return False
        except Exception as e:
            logger.error(f"Subscription error: {e}")
            return False

    def publish(
        self,
        topic: str,
        payload: Any,
        qos: int = None,
        retain: bool = False,
        rate_limit: float = None,
    ) -> bool:
        """
        Publish a message to an MQTT topic.

        Args:
            topic: Topic to publish to
            payload: Message payload (will be JSON-encoded if dict/list)
            qos: Quality of Service level
            retain: Retain flag
            rate_limit: Minimum seconds between publishes to this topic

        Returns:
            True if published successfully
        """
        if not self.is_connected:
            logger.warning("Cannot publish: not connected")
            return False
        
        # Rate limiting
        if rate_limit:
            current_time = time.time()
            last_publish = self._last_publish_time.get(topic, 0)
            if (current_time - last_publish) < rate_limit:
                logger.debug(f"Rate limited: skipping publish to {topic}")
                return False
            self._last_publish_time[topic] = current_time
        
        qos = qos if qos is not None else config.MQTT_QOS
        
        try:
            # Encode payload as JSON if it's a dict or list
            if isinstance(payload, (dict, list)):
                payload_str = json.dumps(payload)
            else:
                payload_str = str(payload)
            
            result = self.client.publish(topic, payload_str, qos=qos, retain=retain)
            
            if result.rc == mqtt.MQTT_ERR_SUCCESS:
                logger.debug(f"📤 Published to {topic}")
                return True
            else:
                logger.error(f"Publish failed (rc={result.rc})")
                return False
                
        except Exception as e:
            logger.error(f"Publish error: {e}")
            return False

    def publish_detection_event(
        self,
        detected: bool,
        objects: List[Dict],
        frame_id: int = 0,
        device_id: str = None,
    ) -> bool:
        """
        Publish a detection event to the events topic.

        Args:
            detected: Whether objects were detected
            objects: List of detected objects with label, confidence, bbox
            frame_id: Frame number
            device_id: Device identifier

        Returns:
            True if published successfully
        """
        timestamp = datetime.now(config.TIMEZONE).isoformat()
        
        payload = {
            "device_id": device_id or config.DEVICE_ID,
            "timestamp_iso": timestamp,
            "detected": detected,
            "objects": objects,
            "frame_id": frame_id,
        }
        
        return self.publish(
            topic=config.MQTT_TOPIC_EVENTS,
            payload=payload,
            rate_limit=config.PUBLISH_RATE_LIMIT_SECONDS,
        )

    def publish_command(
        self,
        command: str,
        target_device_id: str = None,
        params: Dict = None,
    ) -> bool:
        """
        Publish a command to the commands topic.

        Args:
            command: Command name (e.g., 'ALARM_ON')
            target_device_id: Target device ID
            params: Additional command parameters

        Returns:
            True if published successfully
        """
        timestamp = datetime.now(config.TIMEZONE).isoformat()
        
        payload = {
            "timestamp_iso": timestamp,
            "target_device_id": target_device_id or config.DEVICE_ID,
            "command": command,
            "params": params or {},
        }
        
        return self.publish(
            topic=config.MQTT_TOPIC_COMMANDS,
            payload=payload,
        )


def test_mqtt_connectivity(broker: str = None, port: int = None, timeout: int = 10) -> bool:
    """
    Test MQTT broker connectivity.

    Args:
        broker: Broker hostname
        port: Broker port
        timeout: Connection timeout in seconds

    Returns:
        True if connection successful
    """
    broker = broker or config.MQTT_BROKER
    port = port or config.MQTT_PORT
    
    logger.info(f"🧪 Testing MQTT connectivity to {broker}:{port}...")
    
    connected_event = threading.Event()
    
    def on_connect(client, userdata, flags, rc):
        if rc == 0:
            connected_event.set()
    
    try:
        test_client = mqtt.Client(client_id=f"test-{int(time.time())}")
        test_client.on_connect = on_connect
        test_client.connect(broker, port, keepalive=30)
        test_client.loop_start()
        
        success = connected_event.wait(timeout=timeout)
        
        test_client.loop_stop()
        test_client.disconnect()
        
        if success:
            logger.info("✅ MQTT connectivity test PASSED")
        else:
            logger.error("❌ MQTT connectivity test FAILED (timeout)")
        
        return success
        
    except Exception as e:
        logger.error(f"❌ MQTT connectivity test FAILED: {e}")
        return False


if __name__ == "__main__":
    # Test the MQTT client
    print("=" * 60)
    print("MQTT Client Test")
    print("=" * 60)
    
    # Test connectivity
    if test_mqtt_connectivity():
        # Create client and test publish/subscribe
        def on_message(topic, payload, msg):
            print(f"Received: {topic} -> {payload}")
        
        client = MQTTClientWrapper(on_message_callback=on_message)
        
        if client.connect():
            # Subscribe to commands
            client.subscribe(config.MQTT_TOPIC_COMMANDS)
            
            # Publish a test event
            client.publish_detection_event(
                detected=True,
                objects=[{"label": "test", "confidence": 0.99, "bbox": [0, 0, 100, 100]}],
                frame_id=1,
            )
            
            print("Waiting for messages (press Ctrl+C to exit)...")
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                pass
            
            client.disconnect()
    
    print("Test complete.")
