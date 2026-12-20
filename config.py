import os
from dotenv import load_dotenv

load_dotenv()

MQTT_HOST = os.getenv("MQTT_HOST", "")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_USERNAME = os.getenv("MQTT_USERNAME", "")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD", "")
MQTT_TOPIC = os.getenv("MQTT_TOPIC", "group01/#")

APP_PORT = int(os.getenv("APP_PORT", "5055"))

MYSQL_CONFIG = {
    "host": os.getenv("MYSQL_HOST", "127.0.0.1"),
    "port": int(os.getenv("MYSQL_PORT", "3308")),
    "database": os.getenv("MYSQL_DATABASE", "equipment"),
    "user": os.getenv("MYSQL_USER", "equipment"),
    "password": os.getenv("MYSQL_PASSWORD", "")
}
