"""
Service Subscriber MQTT pour le système IoT
Reçoit les événements et les stocke dans SQLite
Mini-projet MP2L - 2025
"""

import sys
import json
import time
from datetime import datetime
from pathlib import Path

import paho.mqtt.client as mqtt

# Ajouter le chemin parent
sys.path.insert(0, str(Path(__file__).parent))

from db import DetectionDatabase

# Configuration
MQTT_BROKER = "broker.hivemq.com"
MQTT_PORT = 1883
MQTT_TOPIC = "mp2l/houss_iot_2025/events"
DB_PATH = str(Path(__file__).parent.parent / "data" / "detections.db")


class SubscriberMQTT:
    """Service subscriber qui reçoit les événements MQTT et les stocke."""
    
    def __init__(self):
        self.broker = MQTT_BROKER
        self.port = MQTT_PORT
        self.topic = MQTT_TOPIC
        
        # Initialiser la base de données
        self.db = DetectionDatabase(DB_PATH)
        
        # Client MQTT
        self.client = mqtt.Client(client_id=f"subscriber-{int(time.time())}")
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
        self.client.on_disconnect = self.on_disconnect
        
        self.connecte = False
        self.messages_recus = 0
        
        print("=" * 50)
        print("📡 Service Subscriber MQTT")
        print(f"   Broker: {self.broker}:{self.port}")
        print(f"   Topic: {self.topic}")
        print(f"   Database: {DB_PATH}")
        print("=" * 50)
    
    def on_connect(self, client, userdata, flags, rc):
        """Callback de connexion."""
        if rc == 0:
            self.connecte = True
            print(f"✅ Connecté au broker MQTT")
            client.subscribe(self.topic, qos=1)
            print(f"📥 Abonné au topic: {self.topic}")
        else:
            print(f"❌ Erreur connexion: {rc}")
    
    def on_disconnect(self, client, userdata, rc):
        """Callback de déconnexion."""
        self.connecte = False
        if rc != 0:
            print(f"⚠️ Déconnexion inattendue (rc={rc})")
    
    def on_message(self, client, userdata, msg):
        """Callback de réception de message."""
        self.messages_recus += 1
        
        try:
            # Décoder le payload
            payload = json.loads(msg.payload.decode('utf-8'))
            
            # Extraire les données
            device_id = payload.get('device_id', 'unknown')
            timestamp = payload.get('timestamp_iso', datetime.now().isoformat())
            detected = payload.get('detected', False)
            objects = payload.get('objects', [])
            frame_id = payload.get('frame_id', 0)
            
            # Calculer les statistiques
            object_count = len(objects)
            top_label = objects[0]['label'] if objects else None
            top_confidence = objects[0]['confidence'] if objects else None
            
            # Stocker dans la base
            self.db.insert_detection(
                device_id=device_id,
                timestamp_iso=timestamp,
                detected=detected,
                objects_json=json.dumps(objects),
                object_count=object_count,
                top_label=top_label,
                top_confidence=top_confidence,
                frame_id=frame_id,
            )
            
            # Afficher
            status = "🟢 Détection" if detected else "⚪ Rien"
            objets = ", ".join([o['label'] for o in objects[:3]]) if objects else "-"
            print(f"[{self.messages_recus}] {status} | Objets: {objets}")
            
        except Exception as e:
            print(f"❌ Erreur: {e}")
    
    def demarrer(self):
        """Démarrer le service."""
        print("\n🚀 Démarrage du subscriber...")
        print("   Appuyez sur Ctrl+C pour arrêter\n")
        
        try:
            self.client.connect(self.broker, self.port, keepalive=60)
            self.client.loop_forever()
        except KeyboardInterrupt:
            print("\n⏹️ Arrêt demandé")
        finally:
            self.client.disconnect()
            print(f"📊 Total messages reçus: {self.messages_recus}")
            print("✅ Service arrêté")


def main():
    """Point d'entrée principal."""
    subscriber = SubscriberMQTT()
    subscriber.demarrer()


if __name__ == "__main__":
    main()
