
import os
import json
import math
import logging
from datetime import datetime

import paho.mqtt.client as mqtt
import psycopg2


# MQTT configuration
MQTT_HOST = os.getenv("MQTT_HOST", "mqtt-broker")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_TOPIC = os.getenv("MQTT_TOPIC", "sensors/temperature")


# PostgreSQL configuration
DB_HOST = os.getenv("DB_HOST", "postgres")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("DB_NAME", "temperature_db")
DB_USER = os.getenv("DB_USER", "temperature_user")
DB_PASSWORD = os.getenv("DB_PASSWORD", "temperature_password")


# Temperature threshold
TEMPERATURE_THRESHOLD = 30.0


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [PROCESSOR] %(levelname)s: %(message)s"
)


# Validate incoming sensor data
def validate_reading(data):

    if not isinstance(data, dict):
        raise ValueError("Message must be a JSON object")

    required_fields = [
        "sensor_id",
        "temperature",
        "timestamp"
    ]

    for field in required_fields:
        if field not in data:
            raise ValueError(f"Missing field: {field}")

    sensor_id = data["sensor_id"]

    if not isinstance(sensor_id, str):
        raise ValueError("Invalid sensor ID")

    if not sensor_id.strip() or len(sensor_id) > 50:
        raise ValueError("Invalid sensor ID")

    temperature = data["temperature"]

    if isinstance(temperature, bool):
        raise ValueError("Invalid temperature")

    if not isinstance(temperature, (int, float)):
        raise ValueError("Temperature must be numeric")

    temperature = float(temperature)

    if not math.isfinite(temperature):
        raise ValueError("Temperature must be finite")

    timestamp = data["timestamp"]

    if not isinstance(timestamp, str):
        raise ValueError("Invalid timestamp")

    timestamp = datetime.fromisoformat(
        timestamp.replace("Z", "+00:00")
    )

    if timestamp.tzinfo is None:
        raise ValueError("Timestamp must include timezone")

    return sensor_id, temperature, timestamp


# Classify the temperature
def classify_temperature(temperature):

    if temperature > TEMPERATURE_THRESHOLD:
        return "HIGH"

    return "NORMAL"


# Store a reading in PostgreSQL
def save_reading(sensor_id, temperature, timestamp, status):

    connection = psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        connect_timeout=5
    )

    try:
        with connection:
            with connection.cursor() as cursor:

                cursor.execute(
                    """
                    INSERT INTO temperature_readings
                    (sensor_id, temperature, timestamp, status)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (
                        sensor_id,
                        temperature,
                        timestamp,
                        status
                    )
                )

    finally:
        connection.close()


# Called when connected to the MQTT broker
def on_connect(client, userdata, flags, reason_code, properties):

    if reason_code == 0:

        logging.info("Connected to MQTT broker")

        result, message_id = client.subscribe(
            MQTT_TOPIC,
            qos=0
        )

        if result == mqtt.MQTT_ERR_SUCCESS:
            logging.info("Subscription requested: %s", MQTT_TOPIC)
        else:
            logging.error("Subscription request failed")

    else:
        logging.error("Connection failed: %s", reason_code)


# Called when disconnected from MQTT
def on_disconnect(client, userdata, flags, reason_code, properties):

    if reason_code != 0:
        logging.warning(
            "Disconnected from MQTT broker. Reconnecting..."
        )
    else:
        logging.info("Disconnected from MQTT broker")


# Called whenever an MQTT message arrives
def on_message(client, userdata, message):

    try:

        payload = message.payload.decode("utf-8")

        logging.info("Received: %s", payload)

        data = json.loads(payload)

        sensor_id, temperature, timestamp = validate_reading(data)

        status = classify_temperature(temperature)

        save_reading(
            sensor_id,
            temperature,
            timestamp,
            status
        )

        logging.info(
            "Stored: %s | %.2f C | %s",
            sensor_id,
            temperature,
            status
        )

        if status == "HIGH":
            logging.warning(
                "HIGH TEMPERATURE ALERT: %s | %.2f C",
                sensor_id,
                temperature
            )

    except (ValueError, TypeError, OverflowError) as error:

        logging.warning("Invalid message: %s", error)

    except psycopg2.Error as error:

        logging.error("Database error: %s", error)


def main():

    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id="temperature-processor",
        protocol=mqtt.MQTTv311
    )

    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    client.on_message = on_message

    client.reconnect_delay_set(
        min_delay=1,
        max_delay=30
    )

    client.connect_async(
        MQTT_HOST,
        MQTT_PORT,
        keepalive=30
    )

    logging.info("Temperature processor started")

    try:
        client.loop_forever(retry_first_connection=True)

    except KeyboardInterrupt:
        logging.info("Stopping temperature processor")

    finally:
        client.disconnect()


if __name__ == "__main__":
    main()

