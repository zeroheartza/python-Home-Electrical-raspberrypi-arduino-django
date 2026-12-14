"""MQTT -> InfluxDB bridge.

Subscribes to the power readings the ESP8266 publishes (watts, as plain text)
and writes each one to InfluxDB 1.x as a point in the "power" measurement.

Topic layout: <MQTT_TOPIC_PREFIX>/<device>, e.g. home/power/node1
The last topic segment becomes the "device" tag, so several meters can share
one broker and still be told apart in Grafana.

All settings come from environment variables (see .env.example).
"""

import logging
import os
from datetime import datetime, timezone

import paho.mqtt.client as mqtt
from influxdb import InfluxDBClient

log = logging.getLogger("mqtt_to_influx")

MQTT_HOST = os.environ.get("MQTT_HOST", "localhost")
MQTT_PORT = int(os.environ.get("MQTT_PORT", "1883"))
MQTT_USERNAME = os.environ.get("MQTT_USERNAME") or None
MQTT_PASSWORD = os.environ.get("MQTT_PASSWORD") or None
MQTT_TOPIC_PREFIX = os.environ.get("MQTT_TOPIC_PREFIX", "home/power").rstrip("/")

INFLUX_HOST = os.environ.get("INFLUX_HOST", "localhost")
INFLUX_PORT = int(os.environ.get("INFLUX_PORT", "8086"))
INFLUX_DB = os.environ.get("INFLUX_DB", "home_power")

MEASUREMENT = "power"


def parse_message(topic, payload, now=None):
    """Turn one MQTT message into an InfluxDB point, or None if it is not a reading."""
    try:
        watts = float(payload.decode("utf-8").strip())
    except (UnicodeDecodeError, ValueError):
        return None
    if watts != watts or watts < 0:  # NaN or negative: sensor error
        return None

    device = topic.rsplit("/", 1)[-1] if "/" in topic else topic
    return {
        "measurement": MEASUREMENT,
        "tags": {"device": device},
        "time": (now or datetime.now(timezone.utc)).isoformat(),
        "fields": {"value": watts},
    }


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    influx = InfluxDBClient(host=INFLUX_HOST, port=INFLUX_PORT)
    influx.create_database(INFLUX_DB)  # no-op if it already exists
    influx.switch_database(INFLUX_DB)

    def on_connect(client, userdata, flags, rc, properties=None):
        topic = f"{MQTT_TOPIC_PREFIX}/#"
        client.subscribe(topic)
        log.info("connected to MQTT %s:%s, subscribed to %s", MQTT_HOST, MQTT_PORT, topic)

    def on_message(client, userdata, msg):
        point = parse_message(msg.topic, msg.payload)
        if point is None:
            log.warning("skipped non-numeric payload on %s: %r", msg.topic, msg.payload[:50])
            return
        influx.write_points([point])
        log.info("%s -> %.2f W", point["tags"]["device"], point["fields"]["value"])

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="mqtt-to-influx")
    if MQTT_USERNAME:
        client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(MQTT_HOST, MQTT_PORT)
    client.loop_forever()  # reconnects automatically


if __name__ == "__main__":
    main()
