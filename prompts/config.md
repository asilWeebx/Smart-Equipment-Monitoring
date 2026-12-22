Create config.py with the application settings, including TLS and alarm thresholds.

Import os and load_dotenv from dotenv, and call load_dotenv() first.
Read every value with os.getenv(name, default):

- MQTT_HOST, default empty string
- MQTT_PORT, default 8883, converted with int
- MQTT_TLS, default "true". MQTT_TLS is True only when the value in lower case is "true".
- MQTT_CA_CERTS, default empty string. It is the path of a CA certificate file.
- MQTT_USERNAME, default empty string
- MQTT_PASSWORD, default empty string
- MQTT_TOPIC, default "group01/#"
- APP_PORT, default 5055, converted with int
- STALE_SECONDS, default 10, converted with int

Create a dictionary ALARM_THRESHOLDS with three float values:
- "temperature_high" from ALARM_TEMPERATURE_HIGH, default 80
- "vibration_high" from ALARM_VIBRATION_HIGH, default 4.5
- "oil_level_low" from ALARM_OIL_LEVEL_LOW, default 25

Create a dictionary MYSQL_CONFIG with the keys host, port, database, user, password.
They come from MYSQL_HOST (default "127.0.0.1"), MYSQL_PORT (default 3308, int),
MYSQL_DATABASE (default "equipment"), MYSQL_USER (default "equipment")
and MYSQL_PASSWORD (default empty string).

Use only module-level variables, no classes and no functions.
