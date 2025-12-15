"""
Database Module for IoT Object Detection System.
Handles SQLite database operations for storing detection events.
"""

import sqlite3
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from contextlib import contextmanager

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# Default database path
DEFAULT_DB_PATH = Path(__file__).parent.parent / "data" / "detections.db"


class DetectionDatabase:
    """
    SQLite database handler for detection events.
    """

    def __init__(self, db_path: str = None):
        """
        Initialize the database connection.

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = Path(db_path) if db_path else DEFAULT_DB_PATH
        
        # Ensure directory exists
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Initialize database
        self._init_db()
        
        logger.info(f"📦 Database initialized: {self.db_path}")

    def _init_db(self):
        """Create database tables if they don't exist."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Create detections table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS detections (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    device_id TEXT NOT NULL,
                    timestamp_iso TEXT NOT NULL,
                    timestamp_unix REAL NOT NULL,
                    detected INTEGER NOT NULL,
                    objects_json TEXT,
                    top_label TEXT,
                    top_confidence REAL,
                    object_count INTEGER DEFAULT 0,
                    frame_id INTEGER,
                    received_at TEXT NOT NULL,
                    UNIQUE(device_id, timestamp_iso, frame_id)
                )
            """)
            
            # Create index for faster queries
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_detections_timestamp 
                ON detections(timestamp_unix DESC)
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_detections_device 
                ON detections(device_id)
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_detections_label 
                ON detections(top_label)
            """)
            
            # Create commands table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS commands (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp_iso TEXT NOT NULL,
                    target_device_id TEXT NOT NULL,
                    command TEXT NOT NULL,
                    params_json TEXT,
                    sent_at TEXT NOT NULL
                )
            """)
            
            conn.commit()
            logger.info("✅ Database tables created/verified")

    @contextmanager
    def _get_connection(self):
        """Context manager for database connections."""
        conn = sqlite3.connect(str(self.db_path), timeout=30.0)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def insert_detection(
        self,
        device_id: str,
        timestamp_iso: str,
        detected: bool,
        objects: List[Dict],
        frame_id: int = None,
    ) -> Optional[int]:
        """
        Insert a detection event into the database.

        Args:
            device_id: Device identifier
            timestamp_iso: ISO format timestamp
            detected: Whether objects were detected
            objects: List of detected objects
            frame_id: Frame number

        Returns:
            Inserted row ID or None if duplicate/error
        """
        try:
            # Parse timestamp
            try:
                dt = datetime.fromisoformat(timestamp_iso.replace('Z', '+00:00'))
                timestamp_unix = dt.timestamp()
            except:
                timestamp_unix = datetime.now().timestamp()
            
            # Extract top object info
            top_label = None
            top_confidence = None
            if objects and len(objects) > 0:
                # Sort by confidence and get top
                sorted_objects = sorted(objects, key=lambda x: x.get('confidence', 0), reverse=True)
                top_label = sorted_objects[0].get('label')
                top_confidence = sorted_objects[0].get('confidence')
            
            objects_json = json.dumps(objects)
            received_at = datetime.now().isoformat()
            
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT OR IGNORE INTO detections 
                    (device_id, timestamp_iso, timestamp_unix, detected, objects_json, 
                     top_label, top_confidence, object_count, frame_id, received_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    device_id,
                    timestamp_iso,
                    timestamp_unix,
                    1 if detected else 0,
                    objects_json,
                    top_label,
                    top_confidence,
                    len(objects),
                    frame_id,
                    received_at,
                ))
                conn.commit()
                
                if cursor.rowcount > 0:
                    logger.debug(f"📥 Stored detection: {device_id}, detected={detected}")
                    return cursor.lastrowid
                else:
                    logger.debug("Duplicate detection ignored")
                    return None
                    
        except Exception as e:
            logger.error(f"Error inserting detection: {e}")
            return None

    def insert_command(
        self,
        timestamp_iso: str,
        target_device_id: str,
        command: str,
        params: Dict = None,
    ) -> Optional[int]:
        """
        Insert a command record into the database.

        Args:
            timestamp_iso: ISO format timestamp
            target_device_id: Target device ID
            command: Command name
            params: Command parameters

        Returns:
            Inserted row ID or None on error
        """
        try:
            params_json = json.dumps(params or {})
            sent_at = datetime.now().isoformat()
            
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO commands 
                    (timestamp_iso, target_device_id, command, params_json, sent_at)
                    VALUES (?, ?, ?, ?, ?)
                """, (timestamp_iso, target_device_id, command, params_json, sent_at))
                conn.commit()
                return cursor.lastrowid
                
        except Exception as e:
            logger.error(f"Error inserting command: {e}")
            return None

    def get_recent_detections(
        self,
        limit: int = 100,
        device_id: str = None,
        only_detected: bool = False,
    ) -> List[Dict]:
        """
        Get recent detection events.

        Args:
            limit: Maximum number of results
            device_id: Filter by device ID
            only_detected: Only return events where objects were detected

        Returns:
            List of detection records
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                query = "SELECT * FROM detections"
                conditions = []
                params = []
                
                if device_id:
                    conditions.append("device_id = ?")
                    params.append(device_id)
                
                if only_detected:
                    conditions.append("detected = 1")
                
                if conditions:
                    query += " WHERE " + " AND ".join(conditions)
                
                query += " ORDER BY timestamp_unix DESC LIMIT ?"
                params.append(limit)
                
                cursor.execute(query, params)
                rows = cursor.fetchall()
                
                return [dict(row) for row in rows]
                
        except Exception as e:
            logger.error(f"Error fetching detections: {e}")
            return []

    def get_detection_stats(self, hours: int = 24) -> Dict:
        """
        Get detection statistics for the last N hours.

        Args:
            hours: Number of hours to look back

        Returns:
            Dictionary with statistics
        """
        try:
            cutoff_time = datetime.now().timestamp() - (hours * 3600)
            
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                # Total detections
                cursor.execute("""
                    SELECT COUNT(*) as total FROM detections 
                    WHERE timestamp_unix >= ?
                """, (cutoff_time,))
                total = cursor.fetchone()['total']
                
                # Detections with objects
                cursor.execute("""
                    SELECT COUNT(*) as with_objects FROM detections 
                    WHERE timestamp_unix >= ? AND detected = 1
                """, (cutoff_time,))
                with_objects = cursor.fetchone()['with_objects']
                
                # Top classes
                cursor.execute("""
                    SELECT top_label, COUNT(*) as count 
                    FROM detections 
                    WHERE timestamp_unix >= ? AND top_label IS NOT NULL
                    GROUP BY top_label 
                    ORDER BY count DESC 
                    LIMIT 10
                """, (cutoff_time,))
                top_classes = [dict(row) for row in cursor.fetchall()]
                
                # Detections per hour
                cursor.execute("""
                    SELECT 
                        CAST((timestamp_unix / 3600) AS INTEGER) * 3600 as hour_bucket,
                        COUNT(*) as count
                    FROM detections 
                    WHERE timestamp_unix >= ?
                    GROUP BY hour_bucket
                    ORDER BY hour_bucket
                """, (cutoff_time,))
                per_hour = [dict(row) for row in cursor.fetchall()]
                
                return {
                    "total_events": total,
                    "events_with_detection": with_objects,
                    "events_without_detection": total - with_objects,
                    "top_classes": top_classes,
                    "per_hour": per_hour,
                    "period_hours": hours,
                }
                
        except Exception as e:
            logger.error(f"Error fetching stats: {e}")
            return {}

    def get_detections_by_time(
        self,
        start_time: datetime = None,
        end_time: datetime = None,
        interval_minutes: int = 5,
    ) -> List[Dict]:
        """
        Get detection counts grouped by time interval.

        Args:
            start_time: Start of time range
            end_time: End of time range
            interval_minutes: Grouping interval in minutes

        Returns:
            List of time buckets with counts
        """
        try:
            end_time = end_time or datetime.now()
            start_time = start_time or datetime.fromtimestamp(end_time.timestamp() - 3600)
            
            interval_seconds = interval_minutes * 60
            
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute("""
                    SELECT 
                        CAST((timestamp_unix / ?) AS INTEGER) * ? as time_bucket,
                        COUNT(*) as total_events,
                        SUM(CASE WHEN detected = 1 THEN 1 ELSE 0 END) as detected_events
                    FROM detections 
                    WHERE timestamp_unix >= ? AND timestamp_unix <= ?
                    GROUP BY time_bucket
                    ORDER BY time_bucket
                """, (interval_seconds, interval_seconds, start_time.timestamp(), end_time.timestamp()))
                
                return [dict(row) for row in cursor.fetchall()]
                
        except Exception as e:
            logger.error(f"Error fetching time series: {e}")
            return []

    def get_last_detection(self, device_id: str = None) -> Optional[Dict]:
        """
        Get the most recent detection event.

        Args:
            device_id: Filter by device ID

        Returns:
            Detection record or None
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                if device_id:
                    cursor.execute("""
                        SELECT * FROM detections 
                        WHERE device_id = ?
                        ORDER BY timestamp_unix DESC LIMIT 1
                    """, (device_id,))
                else:
                    cursor.execute("""
                        SELECT * FROM detections 
                        ORDER BY timestamp_unix DESC LIMIT 1
                    """)
                
                row = cursor.fetchone()
                return dict(row) if row else None
                
        except Exception as e:
            logger.error(f"Error fetching last detection: {e}")
            return None

    def get_recent_commands(self, limit: int = 20) -> List[Dict]:
        """
        Get recent commands.

        Args:
            limit: Maximum number of results

        Returns:
            List of command records
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT * FROM commands 
                    ORDER BY id DESC LIMIT ?
                """, (limit,))
                return [dict(row) for row in cursor.fetchall()]
                
        except Exception as e:
            logger.error(f"Error fetching commands: {e}")
            return []

    def clear_old_data(self, days: int = 7) -> int:
        """
        Delete old detection records.

        Args:
            days: Delete records older than N days

        Returns:
            Number of deleted records
        """
        try:
            cutoff_time = datetime.now().timestamp() - (days * 24 * 3600)
            
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    DELETE FROM detections WHERE timestamp_unix < ?
                """, (cutoff_time,))
                conn.commit()
                
                deleted = cursor.rowcount
                logger.info(f"🗑️ Deleted {deleted} old records")
                return deleted
                
        except Exception as e:
            logger.error(f"Error clearing old data: {e}")
            return 0


# Singleton instance
_db_instance = None


def get_database(db_path: str = None) -> DetectionDatabase:
    """
    Get the database instance (singleton pattern).

    Args:
        db_path: Database path (only used on first call)

    Returns:
        DetectionDatabase instance
    """
    global _db_instance
    if _db_instance is None:
        _db_instance = DetectionDatabase(db_path)
    return _db_instance


if __name__ == "__main__":
    # Test the database module
    print("=" * 60)
    print("Database Module Test")
    print("=" * 60)
    
    db = DetectionDatabase()
    
    # Insert test data
    print("\nInserting test detection...")
    row_id = db.insert_detection(
        device_id="test-device",
        timestamp_iso=datetime.now().isoformat(),
        detected=True,
        objects=[
            {"label": "person", "confidence": 0.95, "bbox": [100, 100, 200, 300]},
            {"label": "dog", "confidence": 0.87, "bbox": [300, 200, 400, 350]},
        ],
        frame_id=1,
    )
    print(f"Inserted row ID: {row_id}")
    
    # Get recent detections
    print("\nRecent detections:")
    detections = db.get_recent_detections(limit=5)
    for d in detections:
        print(f"  - {d['timestamp_iso']}: {d['top_label']} ({d['top_confidence']:.2f})")
    
    # Get stats
    print("\nStatistics:")
    stats = db.get_detection_stats(hours=24)
    print(f"  Total events: {stats.get('total_events', 0)}")
    print(f"  With detection: {stats.get('events_with_detection', 0)}")
    print(f"  Top classes: {stats.get('top_classes', [])}")
    
    print("\nTest complete.")
