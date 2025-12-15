"""
Dashboard pour le système IoT de détection d'objets
Mini-projet MP2L - 2025
"""

import sys
import json
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import streamlit as st
import pandas as pd
import paho.mqtt.client as mqtt

# Ajouter le chemin parent pour les imports
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from db import DetectionDatabase

# Configuration
MQTT_BROKER = "broker.hivemq.com"
MQTT_PORT = 1883
MQTT_TOPIC_EVENTS = "mp2l/houss_iot_2025/events"
MQTT_TOPIC_COMMANDS = "mp2l/houss_iot_2025/commands"
DEVICE_ID = "laptop-webcam-01"
DB_PATH = str(Path(__file__).parent.parent / "data" / "detections.db")
TIMEZONE = timezone(timedelta(hours=1))

# Configuration de la page
st.set_page_config(
    page_title="Dashboard IoT - Détection d'Objets",
    page_icon="📷",
    layout="wide",
)

# État de session
if 'mqtt_client' not in st.session_state:
    st.session_state.mqtt_client = None
if 'mqtt_connected' not in st.session_state:
    st.session_state.mqtt_connected = False


def connecter_mqtt():
    """Se connecter au broker MQTT."""
    if st.session_state.mqtt_client is None:
        try:
            client = mqtt.Client(client_id=f"dashboard-{int(time.time())}")
            client.connect(MQTT_BROKER, MQTT_PORT)
            client.loop_start()
            time.sleep(0.5)
            st.session_state.mqtt_client = client
            st.session_state.mqtt_connected = True
        except Exception as e:
            st.error(f"Erreur connexion MQTT: {e}")
    return st.session_state.mqtt_client


def envoyer_commande(commande: str, params: dict = None):
    """Envoyer une commande au device via MQTT."""
    client = connecter_mqtt()
    if client is None:
        return False
    
    payload = {
        "timestamp_iso": datetime.now(TIMEZONE).isoformat(),
        "target_device_id": DEVICE_ID,
        "command": commande,
        "params": params or {},
    }
    
    try:
        client.publish(MQTT_TOPIC_COMMANDS, json.dumps(payload), qos=1)
        return True
    except:
        return False


def main():
    """Application principale du dashboard."""
    
    # Titre
    st.title("📷 Dashboard IoT - Détection d'Objets")
    st.markdown("*Mini-projet MP2L 2025 - Houssem*")
    
    # Sidebar - Commandes
    with st.sidebar:
        st.header("🎮 Commandes")
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🚨 Alarme ON"):
                if envoyer_commande("ALARM_ON", {"duration_sec": 5}):
                    st.success("Envoyé!")
        with col2:
            if st.button("🔕 Alarme OFF"):
                if envoyer_commande("ALARM_OFF"):
                    st.success("Envoyé!")
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("⏸️ Pause"):
                if envoyer_commande("PAUSE_DETECTION"):
                    st.success("Envoyé!")
        with col2:
            if st.button("▶️ Reprendre"):
                if envoyer_commande("RESUME_DETECTION"):
                    st.success("Envoyé!")
        
        st.markdown("---")
        
        # Seuil de confiance
        st.subheader("📊 Seuil de détection")
        seuil = st.slider("Confiance", 0.1, 1.0, 0.5, 0.05)
        if st.button("Appliquer seuil"):
            if envoyer_commande("SET_DETECTION_THRESHOLD", {"confidence": seuil}):
                st.success(f"Seuil: {seuil}")
        
        st.markdown("---")
        st.markdown(f"**Broker:** {MQTT_BROKER}")
        st.markdown(f"**Topic:** {MQTT_TOPIC_EVENTS}")
        
        # Rafraîchir
        if st.button("🔄 Rafraîchir"):
            st.rerun()
    
    # Charger la base de données
    try:
        db = DetectionDatabase(DB_PATH)
    except:
        st.error("Base de données non trouvée. Lancez d'abord le subscriber!")
        return
    
    # Statistiques
    stats = db.get_detection_stats(hours=24)
    
    st.header("📈 Statistiques (24h)")
    
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total événements", stats.get('total_events', 0))
    col2.metric("Avec détection", stats.get('events_with_detection', 0))
    col3.metric("Sans détection", stats.get('events_without_detection', 0))
    
    taux = 0
    if stats.get('total_events', 0) > 0:
        taux = (stats.get('events_with_detection', 0) / stats.get('total_events', 1)) * 100
    col4.metric("Taux détection", f"{taux:.1f}%")
    
    st.markdown("---")
    
    # Top classes détectées
    st.header("🏷️ Objets les plus détectés")
    top_classes = stats.get('top_classes', [])
    
    if top_classes:
        df_classes = pd.DataFrame(top_classes)
        st.bar_chart(df_classes.set_index('top_label')['count'])
    else:
        st.info("Pas encore de données")
    
    st.markdown("---")
    
    # Dernières détections
    st.header("📋 Derniers événements")
    
    detections = db.get_recent_detections(limit=20)
    
    if detections:
        donnees = []
        for d in detections:
            objets = ""
            try:
                objs = json.loads(d.get('objects_json', '[]'))
                if objs:
                    objets = ", ".join([o['label'] for o in objs[:3]])
            except:
                pass
            
            donnees.append({
                "Heure": d.get('timestamp_iso', '')[:19],
                "Détecté": "✅" if d.get('detected') else "❌",
                "Objet principal": d.get('top_label', '-'),
                "Confiance": f"{d.get('top_confidence', 0):.2f}" if d.get('top_confidence') else "-",
                "Objets": objets or "-",
            })
        
        st.dataframe(pd.DataFrame(donnees), use_container_width=True)
    else:
        st.info("Aucun événement. Démarrez le device!")
    
    # Dernière détection
    st.markdown("---")
    st.header("🔎 Dernière détection")
    
    derniere = db.get_last_detection()
    if derniere:
        st.write(f"**Heure:** {derniere.get('timestamp_iso', 'N/A')}")
        st.write(f"**Détecté:** {'Oui ✅' if derniere.get('detected') else 'Non ❌'}")
        if derniere.get('detected'):
            st.write(f"**Objet:** {derniere.get('top_label', 'N/A')} ({derniere.get('top_confidence', 0):.0%})")
    else:
        st.info("Aucune détection")
    
    # Footer
    st.markdown("---")
    st.caption(f"Mis à jour: {datetime.now().strftime('%H:%M:%S')}")


if __name__ == "__main__":
    main()
