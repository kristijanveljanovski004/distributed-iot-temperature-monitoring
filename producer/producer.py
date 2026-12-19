
import os
import time
import json
import random
import logging
from datetime import datetime, timezone

import paho.mqtt.client as mqtt


# Configuration from environment variables
MQTT_HOST = os.getenv("MQTT_HOST", "mqtt-broker")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_TOPIC = os.getenv("MQTT_TOPIC", "sensors/temperature")

PUBLISH_INTERVAL = 5
SENSORS = ["sensor_1", "sensor_2"]


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [PRODUCER] %(levelname)s: %(message)s"
)


# Called when the producer connects to the broker
def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        logging.info("Connected to MQTT broker")
    else:
        logging.error("Connection failed: %s", reason_code)


# Called when the producer loses its connection
def on_disconnect(client, userdata, flags, reason_code, properties):
    if reason_code != 0:
        logging.warning(
            "Disconnected from MQTT broker. Reconnecting..."
        )
    else:
        logging.info("Disconnected from MQTT broker")


# Create a simulated temperature reading
def generate_reading(sensor_id):
    return {
        "sensor_id": sensor_id,
        "temperature": round(random.uniform(18.0, 40.0), 2),
        "timestamp": datetime.now(timezone.utc)
        .isoformat()
        .replace("+00:00", "Z")
    }


def main():
    # Create the MQTT client
    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id="temperature-producer",
        protocol=mqtt.MQTTv311
    )

    client.on_connect = on_connect
    client.on_disconnect = on_disconnect

    # Automatic reconnection delays
    client.reconnect_delay_set(min_delay=1, max_delay=30)

    # Connect asynchronously to the MQTT broker
    client.connect_async(
        MQTT_HOST,
        MQTT_PORT,
        keepalive=30
    )

    # Start MQTT networking in a background thread
    client.loop_start()

    logging.info("Temperature producer started")

    try:
        while True:

            if client.is_connected():

                for sensor_id in SENSORS:

                    reading = generate_reading(sensor_id)
                    message = json.dumps(reading)

                    result = client.publish(
                        MQTT_TOPIC,
                        message,
                        qos=0,
                        retain=False
                    )

                    if result.rc == mqtt.MQTT_ERR_SUCCESS:
                        logging.info(
                            "Publish requested: %s", message
                        )
                    else:
                        logging.warning(
                            "Failed to publish: %s", message
                        )

            else:
                logging.warning(
                    "Broker unavailable. Waiting for connection..."
                )

            time.sleep(PUBLISH_INTERVAL)

    except KeyboardInterrupt:
        logging.info("Stopping temperature producer")

    finally:
        client.disconnect()
        client.loop_stop()


if __name__ == "__main__":
    main()


