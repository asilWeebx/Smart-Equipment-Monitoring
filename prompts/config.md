Create config.py with the settings of the application.

Import os and load_dotenv from dotenv, and call load_dotenv() first.
Read every value with os.getenv(name, default):

- MQTT_HOST, default empty string
- MQTT_PORT, default 1883, converted with int
- MQTT_USERNAME, default empty string
- MQTT_PASSWORD, default empty string
- MQTT_TOPIC, default "group01/#"
- APP_PORT, default 5055, converted with int

Create a dictionary MYSQL_CONFIG with the keys host, port, database, user, password.
They come from MYSQL_HOST (default "127.0.0.1"), MYSQL_PORT (default 3308, int),
MYSQL_DATABASE (default "equipment"), MYSQL_USER (default "equipment")
and MYSQL_PASSWORD (default empty string).

Use only module-level variables, no classes and no functions.
