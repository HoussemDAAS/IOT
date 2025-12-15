# 🎯 Mini-Projet IoT : Détection d'Objets par Deep Learning

## 📋 Description du Projet

Ce projet implémente un **système IoT de détection d'objets en temps réel** utilisant :
- **YOLOv8** pour la détection d'objets (Deep Learning)
- **MQTT** pour la communication entre les composants
- **SQLite** pour le stockage des événements
- **Streamlit** pour le dashboard de visualisation

---

## 🏗️ Architecture du Système

```
┌─────────────────┐        MQTT         ┌─────────────────┐
│   DEVICE IoT    │ ─────────────────▶  │    SUBSCRIBER   │
│  (Webcam+YOLO)  │    (événements)     │    (Backend)    │
│                 │ ◀─────────────────  │                 │
└────────┬────────┘    (commandes)      └────────┬────────┘
         │                                       │
         │                                       │ SQLite
         │                                       ▼
         │                              ┌─────────────────┐
         │                              │   BASE DE       │
         │                              │   DONNÉES       │
         │                              └────────┬────────┘
         │                                       │
         │                                       ▼
         │                              ┌─────────────────┐
         └─────────────────────────────▶│   DASHBOARD     │
                    commandes           │  (Streamlit)    │
                                        └─────────────────┘
```

---

## 📁 Structure du Projet

```
iot_object_detection_mqtt/
├── device/                    # Code du device IoT
│   ├── device_runtime.py      # Script principal
│   ├── config.py              # Configuration
│   ├── mqtt_client.py         # Client MQTT
│   └── vision.py              # Détection YOLOv8
├── backend/                   # Backend (subscriber)
│   ├── subscriber_service.py  # Service MQTT subscriber
│   ├── db.py                  # Gestion base de données
│   └── models.py              # Modèles de données
├── dashboard/                 # Interface web
│   └── app.py                 # Application Streamlit
├── notebooks/                 # Notebook Jupyter
│   └── 01_object_detection_and_mqtt_device.ipynb
├── data/                      # Données (base SQLite)
├── yolov8n.pt                 # Modèle YOLOv8 nano
├── requirements.txt           # Dépendances Python
└── README.md                  # Ce fichier
```

---

## 🛠️ Installation

### 1. Prérequis
- Python 3.10 ou supérieur
- Webcam fonctionnelle
- Connexion Internet (pour le broker MQTT)

### 2. Créer l'environnement virtuel

```bash
cd iot_object_detection_mqtt
python -m venv venv

# Windows
.\venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

### 3. Installer les dépendances

```bash
pip install -r requirements.txt
```

---

## 🚀 Utilisation

### Étape 1 : Démarrer le Subscriber (Backend)

Dans un premier terminal :
```bash
cd iot_object_detection_mqtt
.\venv\Scripts\activate
python backend/subscriber_service.py
```

### Étape 2 : Démarrer le Device IoT

Dans un deuxième terminal :
```bash
cd iot_object_detection_mqtt
.\venv\Scripts\activate
python device/device_runtime.py --camera 1
```

> **Note** : Utilisez `--camera 0` ou `--camera 1` selon votre webcam.

### Étape 3 : Démarrer le Dashboard

Dans un troisième terminal :
```bash
cd iot_object_detection_mqtt
.\venv\Scripts\activate
streamlit run dashboard/app.py
```

Le dashboard sera accessible sur : **http://localhost:8501**

---

## 🎮 Contrôles du Device

| Touche | Action |
|--------|--------|
| `q` | Quitter le programme |
| `p` | Pause / Reprendre la détection |
| `a` | Activer / Désactiver l'alarme |

---

## 📡 Configuration MQTT

| Paramètre | Valeur |
|-----------|--------|
| Broker | `broker.hivemq.com` |
| Port | `1883` |
| Topic événements | `mp2l/houss_iot_2025/events` |
| Topic commandes | `mp2l/houss_iot_2025/commands` |

---

## 📊 Format des Messages MQTT

### Événement de détection (device → subscriber)
```json
{
    "device_id": "laptop-webcam-01",
    "timestamp_iso": "2025-01-15T10:30:00+01:00",
    "detected": true,
    "objects": [
        {
            "label": "person",
            "confidence": 0.85,
            "bbox": [100, 50, 300, 400]
        }
    ],
    "frame_id": 123
}
```

### Commande (dashboard → device)
```json
{
    "timestamp_iso": "2025-01-15T10:30:05+01:00",
    "target_device_id": "laptop-webcam-01",
    "command": "ALARM_ON",
    "params": {"duration_sec": 5}
}
```

---

## 📝 Commandes Supportées

| Commande | Description | Paramètres |
|----------|-------------|------------|
| `ALARM_ON` | Activer l'alarme | `duration_sec` (optionnel) |
| `ALARM_OFF` | Désactiver l'alarme | - |
| `PAUSE_DETECTION` | Mettre en pause | - |
| `RESUME_DETECTION` | Reprendre | - |
| `SET_DETECTION_THRESHOLD` | Modifier le seuil | `confidence` (0.0-1.0) |

---

## 🔧 Technologies Utilisées

- **Python 3.10+** - Langage de programmation
- **YOLOv8** (Ultralytics) - Modèle de détection d'objets
- **OpenCV** - Capture vidéo et affichage
- **Paho-MQTT** - Client MQTT
- **SQLite** - Base de données locale
- **Streamlit** - Dashboard web
- **Pandas** - Manipulation de données

---

## 👤 Auteur

**Houssem DAAS**  
Mini-projet MP2L - 2025

---

## 📜 Licence

Ce projet est réalisé dans le cadre d'un mini-projet académique.
