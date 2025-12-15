"""
Script principal du device IoT de détection d'objets
Capture webcam + YOLOv8 + MQTT
Mini-projet MP2L - 2025
"""

import sys
import json
import time
import argparse
from datetime import datetime, timezone, timedelta

import cv2
from ultralytics import YOLO
import paho.mqtt.client as mqtt

# Configuration
MQTT_BROKER = "broker.hivemq.com"
MQTT_PORT = 1883
MQTT_TOPIC_EVENTS = "mp2l/houss_iot_2025/events"
MQTT_TOPIC_COMMANDS = "mp2l/houss_iot_2025/commands"
DEVICE_ID = "laptop-webcam-01"
YOLO_MODEL = "yolov8n.pt"
CONFIDENCE_THRESHOLD = 0.5
TIMEZONE = timezone(timedelta(hours=1))


class DeviceIoT:
    """Device IoT de détection d'objets."""
    
    def __init__(self, camera_index=0):
        self.camera_index = camera_index
        self.device_id = DEVICE_ID
        
        # État du device
        self.alarme = "OFF"
        self.pause = False
        self.seuil = CONFIDENCE_THRESHOLD
        self.running = True
        self.frame_id = 0
        
        # Charger le modèle YOLO
        print(f"📦 Chargement du modèle {YOLO_MODEL}...")
        self.model = YOLO(YOLO_MODEL)
        print(f"✅ Modèle chargé ({len(self.model.names)} classes)")
        
        # Client MQTT
        self.mqtt_client = mqtt.Client(client_id=f"{self.device_id}-{int(time.time())}")
        self.mqtt_client.on_connect = self.on_connect
        self.mqtt_client.on_message = self.on_message
        self.mqtt_client.on_disconnect = self.on_disconnect
        self.mqtt_connecte = False
        
        self.derniere_publication = 0
    
    def on_connect(self, client, userdata, flags, rc):
        """Callback connexion MQTT."""
        if rc == 0:
            self.mqtt_connecte = True
            print(f"✅ Connecté au broker MQTT")
            client.subscribe(MQTT_TOPIC_COMMANDS, qos=1)
            print(f"📥 Abonné aux commandes: {MQTT_TOPIC_COMMANDS}")
        else:
            print(f"❌ Erreur connexion MQTT: {rc}")
    
    def on_disconnect(self, client, userdata, rc):
        """Callback déconnexion MQTT."""
        self.mqtt_connecte = False
        if rc != 0:
            print(f"⚠️ Déconnexion MQTT inattendue")
    
    def on_message(self, client, userdata, msg):
        """Callback réception commande."""
        try:
            payload = json.loads(msg.payload.decode('utf-8'))
            target = payload.get('target_device_id', '')
            
            if target == self.device_id or target == '*':
                commande = payload.get('command', '')
                params = payload.get('params', {})
                
                print(f"\n📩 COMMANDE: {commande}")
                
                if commande == "ALARM_ON":
                    self.alarme = "ON"
                    print("🚨 ALARME ACTIVÉE")
                elif commande == "ALARM_OFF":
                    self.alarme = "OFF"
                    print("🔕 ALARME DÉSACTIVÉE")
                elif commande == "PAUSE_DETECTION":
                    self.pause = True
                    print("⏸️ DÉTECTION EN PAUSE")
                elif commande == "RESUME_DETECTION":
                    self.pause = False
                    print("▶️ DÉTECTION REPRISE")
                elif commande == "SET_DETECTION_THRESHOLD":
                    self.seuil = float(params.get('confidence', 0.5))
                    print(f"📊 SEUIL: {self.seuil}")
        except Exception as e:
            print(f"Erreur commande: {e}")
    
    def detecter_objets(self, frame):
        """Détecter les objets dans une image."""
        results = self.model(frame, conf=self.seuil, verbose=False)
        
        detections = []
        for result in results:
            if result.boxes is None:
                continue
            for box in result.boxes:
                class_id = int(box.cls[0])
                confidence = float(box.conf[0])
                bbox = tuple(map(int, box.xyxy[0].tolist()))
                label = self.model.names.get(class_id, f"class_{class_id}")
                
                detections.append({
                    'label': label,
                    'confidence': round(confidence, 3),
                    'bbox': list(bbox),
                })
        
        return detections
    
    def dessiner_detections(self, frame, detections):
        """Dessiner les boîtes de détection sur l'image."""
        for det in detections:
            x1, y1, x2, y2 = det['bbox']
            label = f"{det['label']}: {det['confidence']:.2f}"
            
            # Dessiner la boîte
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            
            # Dessiner le label
            cv2.rectangle(frame, (x1, y1-25), (x1+len(label)*10, y1), (0, 255, 0), -1)
            cv2.putText(frame, label, (x1+2, y1-5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 2)
        
        return frame
    
    def dessiner_overlay(self, frame, fps, nb_objets):
        """Dessiner l'overlay d'information."""
        h, w = frame.shape[:2]
        
        # Fond semi-transparent
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (w, 70), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.5, frame, 0.5, 0, frame)
        
        # Texte
        cv2.putText(frame, f"FPS: {fps:.1f}", (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
        cv2.putText(frame, f"Objets: {nb_objets}", (150, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
        cv2.putText(frame, f"Seuil: {self.seuil:.2f}", (300, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
        
        # État alarme
        couleur = (0, 0, 255) if self.alarme == "ON" else (0, 255, 0)
        cv2.putText(frame, f"ALARME: {self.alarme}", (10, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.6, couleur, 2)
        
        # État pause
        if self.pause:
            cv2.putText(frame, "PAUSE", (200, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 165, 255), 2)
        
        # Instructions
        cv2.putText(frame, "q=quitter | p=pause | a=alarme", (10, 65), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200, 200, 200), 1)
        
        return frame
    
    def publier_detection(self, detected, objects):
        """Publier un événement de détection via MQTT."""
        if not self.mqtt_connecte:
            return False
        
        # Limiter le rate
        maintenant = time.time()
        if maintenant - self.derniere_publication < 1.0:
            return False
        
        payload = {
            "device_id": self.device_id,
            "timestamp_iso": datetime.now(TIMEZONE).isoformat(),
            "detected": detected,
            "objects": objects,
            "frame_id": self.frame_id,
        }
        
        self.mqtt_client.publish(MQTT_TOPIC_EVENTS, json.dumps(payload), qos=1)
        self.derniere_publication = maintenant
        return True
    
    def demarrer(self):
        """Démarrer le device."""
        print("\n" + "=" * 50)
        print("🚀 Démarrage du Device IoT")
        print("=" * 50)
        
        # Connexion MQTT
        print(f"Connexion à {MQTT_BROKER}:{MQTT_PORT}...")
        try:
            self.mqtt_client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
            self.mqtt_client.loop_start()
            time.sleep(1)
        except Exception as e:
            print(f"❌ Erreur MQTT: {e}")
        
        # Ouvrir la caméra
        print(f"Ouverture caméra {self.camera_index}...")
        cap = cv2.VideoCapture(self.camera_index, cv2.CAP_DSHOW)
        if not cap.isOpened():
            cap = cv2.VideoCapture(self.camera_index)
        
        if not cap.isOpened():
            print("❌ Impossible d'ouvrir la caméra")
            return
        
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        print("✅ Caméra ouverte")
        
        print("\nCommandes clavier:")
        print("  q - Quitter")
        print("  p - Pause/Reprendre")
        print("  a - Alarme ON/OFF")
        print("\n")
        
        # Variables FPS
        fps_times = []
        fps = 0.0
        dernier_etat = False
        
        try:
            while self.running:
                debut = time.time()
                
                ret, frame = cap.read()
                if not ret:
                    continue
                
                self.frame_id += 1
                detections = []
                
                # Détection si pas en pause
                if not self.pause:
                    detections = self.detecter_objets(frame)
                    
                    # Publier si changement d'état
                    detected = len(detections) > 0
                    if detected != dernier_etat:
                        if self.publier_detection(detected, detections):
                            status = "détection" if detected else "rien"
                            print(f"📤 Publié: {status}, {len(detections)} objets")
                        dernier_etat = detected
                
                # Dessiner
                frame = self.dessiner_detections(frame, detections)
                frame = self.dessiner_overlay(frame, fps, len(detections))
                
                # Afficher
                cv2.imshow("Detection IoT - MP2L", frame)
                
                # Touches clavier
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    print("\nQuitter...")
                    self.running = False
                elif key == ord('p'):
                    self.pause = not self.pause
                    print(f"{'⏸️ Pause' if self.pause else '▶️ Reprise'}")
                elif key == ord('a'):
                    self.alarme = "OFF" if self.alarme == "ON" else "ON"
                    print(f"Alarme: {self.alarme}")
                
                # Calculer FPS
                fps_times.append(time.time() - debut)
                if len(fps_times) > 30:
                    fps_times = fps_times[-30:]
                fps = 1.0 / (sum(fps_times) / len(fps_times))
                
        except KeyboardInterrupt:
            print("\nInterrompu")
        finally:
            cap.release()
            cv2.destroyAllWindows()
            self.mqtt_client.loop_stop()
            self.mqtt_client.disconnect()
            print("✅ Device arrêté")


def main():
    parser = argparse.ArgumentParser(description="Device IoT de détection d'objets")
    parser.add_argument("--camera", type=int, default=0, help="Index de la caméra")
    args = parser.parse_args()
    
    device = DeviceIoT(camera_index=args.camera)
    device.demarrer()


if __name__ == "__main__":
    main()
