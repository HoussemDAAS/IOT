---
title: "Systeme IoT de Detection d'Objets par Deep Learning"
subtitle: "Documentation Technique"
author: "Houssem DAAS"
date: "Decembre 2025"
lang: fr
documentclass: report
geometry: margin=2.5cm
fontsize: 11pt
---

# Introduction

## Objectif du Projet

Ce document presente la documentation technique complete du systeme IoT de detection d'objets en temps reel. Le systeme utilise des techniques de Deep Learning pour identifier et classifier des objets captures par une webcam, puis transmet les evenements via le protocole MQTT vers un backend de stockage et un tableau de bord de visualisation.

## Portee du Document

Cette documentation couvre les aspects suivants :

- Architecture globale du systeme
- Description des composants logiciels
- Protocoles de communication
- Procedures d'installation et de deploiement
- Guide d'utilisation

## Public Cible

Ce document s'adresse aux developpeurs, architectes logiciels et evaluateurs techniques souhaitant comprendre, deployer ou etendre le systeme.

---

# Architecture du Systeme

## Vue d'Ensemble

Le systeme est compose de trois composants principaux interconnectes via le protocole MQTT :

1. **Device IoT** : Capture video et detection d'objets
2. **Subscriber Backend** : Reception des evenements et persistance
3. **Dashboard** : Interface de visualisation et de controle

## Diagramme d'Architecture

![Architecture du Systeme](mermaid-images/architecture.png)

## Flux de Donnees

Le flux de donnees suit un pattern publish/subscribe asynchrone :

![Flux de Donnees](mermaid-images/data-flow.png)

## Flux de Commandes

Les commandes sont envoyees depuis le dashboard vers le device IoT :

![Flux de Commandes](mermaid-images/command-flow.png)

---

# Composants du Systeme

## Structure du Projet

| Chemin | Type | Description |
|--------|------|-------------|
| `device/` | Repertoire | Code source du device IoT |
| `device/device_runtime.py` | Fichier | Point d'entree principal du device |
| `device/config.py` | Fichier | Configuration et parametres |
| `device/mqtt_client.py` | Fichier | Client MQTT pour la communication |
| `device/vision.py` | Fichier | Module de detection YOLOv8 |
| `backend/` | Repertoire | Code source du backend |
| `backend/subscriber_service.py` | Fichier | Service d'abonnement MQTT |
| `backend/db.py` | Fichier | Couche d'acces aux donnees |
| `backend/models.py` | Fichier | Modeles de donnees |
| `dashboard/` | Repertoire | Interface utilisateur |
| `dashboard/app.py` | Fichier | Application Streamlit |
| `notebooks/` | Repertoire | Documentation interactive |
| `data/` | Repertoire | Stockage des donnees SQLite |
| `yolov8n.pt` | Fichier | Modele pre-entraine YOLOv8 nano |

## Device IoT

### Responsabilites

Le composant Device IoT assure les fonctions suivantes :

- Capture video en temps reel via OpenCV
- Detection d'objets avec le modele YOLOv8
- Publication des evenements de detection via MQTT
- Reception et execution des commandes distantes
- Affichage local avec annotations visuelles

### Diagramme de Traitement

![Pipeline de Detection](mermaid-images/detection-pipeline.png)

### Parametres de Configuration

| Parametre | Valeur par Defaut | Description |
|-----------|-------------------|-------------|
| `CAMERA_INDEX` | 1 | Index de la webcam |
| `DETECTION_THRESHOLD` | 0.5 | Seuil de confiance minimum |
| `MQTT_BROKER` | broker.hivemq.com | Adresse du broker MQTT |
| `MQTT_PORT` | 1883 | Port du broker |
| `DEVICE_ID` | laptop-webcam-01 | Identifiant unique du device |

## Subscriber Backend

### Responsabilites

Le composant Subscriber Backend assure les fonctions suivantes :

- Abonnement au topic MQTT des evenements
- Deserialisation des messages JSON
- Persistance des evenements en base SQLite
- Journalisation des activites

### Schema de la Base de Donnees

| Colonne | Type | Description |
|---------|------|-------------|
| `id` | INTEGER | Cle primaire auto-incrementee |
| `device_id` | TEXT | Identifiant du device source |
| `timestamp` | TEXT | Horodatage ISO 8601 |
| `detected` | INTEGER | Indicateur de detection (0/1) |
| `objects` | TEXT | Liste des objets detectes (JSON) |
| `frame_id` | INTEGER | Numero de frame |

## Dashboard

### Responsabilites

Le composant Dashboard assure les fonctions suivantes :

- Affichage des statistiques de detection
- Visualisation des evenements recents
- Envoi de commandes au device IoT
- Rafraichissement automatique des donnees

### Interface Utilisateur

| Section | Description |
|---------|-------------|
| Statistiques | Compteurs et metriques globales |
| Evenements Recents | Tableau des 50 derniers evenements |
| Commandes | Boutons de controle du device |
| Configuration | Parametres MQTT et seuils |

---

# Protocole de Communication

## Configuration MQTT

| Parametre | Valeur |
|-----------|--------|
| Broker | broker.hivemq.com |
| Port | 1883 |
| Protocole | TCP (non securise) |
| QoS | 1 (At least once) |

## Topics MQTT

| Topic | Direction | Description |
|-------|-----------|-------------|
| `mp2l/houss_iot_2025/events` | Device vers Backend | Evenements de detection |
| `mp2l/houss_iot_2025/commands` | Dashboard vers Device | Commandes de controle |

## Format des Messages

### Evenement de Detection

Structure JSON publiee par le device lors d'une detection :

```json
{
    "device_id": "laptop-webcam-01",
    "timestamp_iso": "2025-12-15T10:30:00+01:00",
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

| Champ | Type | Description |
|-------|------|-------------|
| `device_id` | string | Identifiant unique du device |
| `timestamp_iso` | string | Horodatage ISO 8601 |
| `detected` | boolean | Presence d'objets detectes |
| `objects` | array | Liste des objets detectes |
| `frame_id` | integer | Numero sequentiel de frame |

### Commande de Controle

Structure JSON envoyee par le dashboard :

```json
{
    "timestamp_iso": "2025-12-15T10:30:05+01:00",
    "target_device_id": "laptop-webcam-01",
    "command": "ALARM_ON",
    "params": {"duration_sec": 5}
}
```

| Champ | Type | Description |
|-------|------|-------------|
| `timestamp_iso` | string | Horodatage de la commande |
| `target_device_id` | string | Device destinataire |
| `command` | string | Nom de la commande |
| `params` | object | Parametres optionnels |

## Commandes Supportees

| Commande | Description | Parametres |
|----------|-------------|------------|
| `ALARM_ON` | Active l'alarme visuelle | `duration_sec` (optionnel) |
| `ALARM_OFF` | Desactive l'alarme | Aucun |
| `PAUSE_DETECTION` | Suspend la detection | Aucun |
| `RESUME_DETECTION` | Reprend la detection | Aucun |
| `SET_DETECTION_THRESHOLD` | Modifie le seuil de confiance | `confidence` (0.0-1.0) |

---

# Installation et Deploiement

## Prerequis Systeme

| Composant | Version Minimale | Description |
|-----------|------------------|-------------|
| Python | 3.10 | Interpreteur Python |
| pip | 21.0 | Gestionnaire de paquets |
| Webcam | N/A | Peripherique de capture video |
| Connexion Internet | N/A | Acces au broker MQTT public |

## Procedure d'Installation

### Etape 1 : Preparation de l'Environnement

Creer et activer un environnement virtuel Python :

```bash
cd iot_object_detection_mqtt
python -m venv venv
.\venv\Scripts\activate
```

### Etape 2 : Installation des Dependances

Installer les paquets requis via pip :

```bash
pip install -r requirements.txt
```

### Dependances du Projet

| Paquet | Version | Description |
|--------|---------|-------------|
| ultralytics | >= 8.0 | Framework YOLOv8 |
| opencv-python | >= 4.8 | Traitement d'images |
| paho-mqtt | >= 1.6 | Client MQTT |
| streamlit | >= 1.28 | Framework dashboard |
| pandas | >= 2.0 | Manipulation de donnees |

---

# Guide d'Utilisation

## Demarrage du Systeme

Le systeme necessite le demarrage de trois composants dans l'ordre suivant :

### Terminal 1 : Subscriber Backend

```bash
cd iot_object_detection_mqtt
.\venv\Scripts\activate
python backend/subscriber_service.py
```

### Terminal 2 : Device IoT

```bash
cd iot_object_detection_mqtt
.\venv\Scripts\activate
python device/device_runtime.py --camera 1
```

### Terminal 3 : Dashboard

```bash
cd iot_object_detection_mqtt
.\venv\Scripts\activate
streamlit run dashboard/app.py
```

Le dashboard est accessible a l'adresse : `http://localhost:8501`

## Controles du Device

| Touche | Action |
|--------|--------|
| `q` | Quitter l'application |
| `p` | Basculer pause/reprise |
| `a` | Basculer alarme on/off |

## Arguments en Ligne de Commande

| Argument | Type | Description |
|----------|------|-------------|
| `--camera` | integer | Index de la webcam (defaut: 0) |

---

# Technologies Utilisees

## Stack Technique

| Categorie | Technologie | Justification |
|-----------|-------------|---------------|
| Deep Learning | YOLOv8 (Ultralytics) | Detection d'objets temps reel performante |
| Vision | OpenCV | Capture et traitement video standard |
| Communication | MQTT (Paho) | Protocole leger pour IoT |
| Persistance | SQLite | Base de donnees embarquee sans serveur |
| Interface | Streamlit | Prototypage rapide de dashboards |
| Donnees | Pandas | Manipulation et analyse de donnees |

---

# Annexes

## Annexe A : Diagrammes Mermaid Source

Les diagrammes de ce document ont ete generes a partir des sources Mermaid suivantes. Ces fichiers sont fournis pour reference et maintenance.

### Architecture (architecture.mmd)

```
graph TB
    subgraph Device IoT
        CAM[Webcam]
        YOLO[YOLOv8]
        PUB[MQTT Publisher]
    end
    subgraph Broker MQTT
        BROKER[HiveMQ Public]
    end
    subgraph Backend
        SUB[MQTT Subscriber]
        DB[(SQLite)]
    end
    subgraph Interface
        DASH[Dashboard Streamlit]
    end
    CAM --> YOLO
    YOLO --> PUB
    PUB --> BROKER
    BROKER --> SUB
    SUB --> DB
    DB --> DASH
    DASH --> BROKER
```

### Flux de Donnees (data-flow.mmd)

```
sequenceDiagram
    participant D as Device IoT
    participant B as Broker MQTT
    participant S as Subscriber
    participant DB as SQLite
    D->>D: Capture frame
    D->>D: Detection YOLO
    D->>B: Publish event
    B->>S: Forward event
    S->>DB: Insert record
```

### Flux de Commandes (command-flow.mmd)

```
sequenceDiagram
    participant U as Utilisateur
    participant W as Dashboard
    participant B as Broker MQTT
    participant D as Device IoT
    U->>W: Clic bouton
    W->>B: Publish command
    B->>D: Forward command
    D->>D: Execute action
```

## Annexe B : Construction du Document PDF

### Outils Requis

| Outil | Description | Installation |
|-------|-------------|--------------|
| Pandoc | Convertisseur de documents | pandoc.org |
| XeLaTeX | Moteur LaTeX Unicode | MiKTeX ou TeX Live |
| Mermaid CLI | Rendu des diagrammes | npm install -g @mermaid-js/mermaid-cli |

### Procedure de Generation

#### Etape 1 : Rendu des Diagrammes Mermaid

Executer les commandes suivantes dans CMD :

```cmd
mmdc -i docs/mermaid/architecture.mmd -o docs/mermaid-images/architecture.svg
mmdc -i docs/mermaid/data-flow.mmd -o docs/mermaid-images/data-flow.svg
mmdc -i docs/mermaid/command-flow.mmd -o docs/mermaid-images/command-flow.svg
mmdc -i docs/mermaid/detection-pipeline.mmd -o docs/mermaid-images/detection-pipeline.svg
```

#### Etape 2 : Generation du PDF

Executer la commande Pandoc (deux fois pour la table des matieres) :

```cmd
pandoc docs/README-PDF.md -o docs/documentation.pdf ^
  --pdf-engine=xelatex ^
  --include-in-header=docs/header.tex ^
  --resource-path=.:docs:docs/mermaid-images ^
  --toc --toc-depth=3 --number-sections
```

```cmd
pandoc docs/README-PDF.md -o docs/documentation.pdf ^
  --pdf-engine=xelatex ^
  --include-in-header=docs/header.tex ^
  --resource-path=.:docs:docs/mermaid-images ^
  --toc --toc-depth=3 --number-sections
```

### Notes Importantes

1. Utiliser CMD exclusivement (pas PowerShell) pour les commandes multiligne
2. Executer Pandoc deux fois pour resoudre les references croisees
3. Les diagrammes SVG doivent etre generes avant la compilation PDF
4. Le fichier header.tex doit etre present pour le formatage LaTeX

---

# Informations du Projet

| Information | Valeur |
|-------------|--------|
| Auteur | Houssem DAAS |
| Projet | Mini-projet MP2L |
| Annee | 2025 |
| Version | 1.0 |
