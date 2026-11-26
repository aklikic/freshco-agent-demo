#!/usr/bin/env python3
"""Truck delay simulator — publishes ShipmentDelayed events over MQTT.

Usage:
    python3 simulator/truck_delay.py
    python3 simulator/truck_delay.py --store 042 --delay 180 --shipment SHP-1001

Reads broker connection from .env. Publishes to topic:
    logistics/shipment/delayed/{country}/{storeId}/{shipmentId}
"""
import argparse
import json
import os
import ssl
import sys
import time
from datetime import datetime, timedelta, timezone

import paho.mqtt.client as mqtt
from dotenv import load_dotenv

# Load .env from project root
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

DEFAULT_SKUS = ["NL-MILK-001", "NL-BREAD-002", "NL-BEER-010", "NL-SOAP-005"]


def build_payload(store_id, delay_minutes, shipment_id, skus):
    now = datetime.now(timezone.utc)
    original_eta = now + timedelta(hours=0)  # was due now
    revised_eta = now + timedelta(minutes=delay_minutes)

    return {
        "shipmentId": shipment_id,
        "storeId": store_id,
        "country": "NL",
        "originalEta": original_eta.isoformat().replace("+00:00", "Z"),
        "revisedEta": revised_eta.isoformat().replace("+00:00", "Z"),
        "delayMinutes": delay_minutes,
        "skusOnBoard": skus,
        "timestamp": now.isoformat().replace("+00:00", "Z"),
    }


def publish(payload):
    host = os.environ["SOLACE_HOST"]
    username = os.environ["SOLACE_USERNAME"]
    password = os.environ["SOLACE_PASSWORD"]

    topic = f"logistics/shipment/delayed/{payload['country']}/{payload['storeId']}/{payload['shipmentId']}"

    connected = False

    def on_connect(client, userdata, flags, rc, properties=None):
        nonlocal connected
        if rc == 0:
            connected = True
        else:
            print(f"Connection failed: rc={rc}")
            sys.exit(1)

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"freshco-simulator-{int(time.time())}")
    client.username_pw_set(username, password)
    client.tls_set(cert_reqs=ssl.CERT_REQUIRED)
    client.on_connect = on_connect

    print(f"Connecting to {host}:8883...")
    client.connect(host, 8883, 10)
    client.loop_start()

    # Wait for connection
    for _ in range(50):
        if connected:
            break
        time.sleep(0.1)

    if not connected:
        print("Failed to connect within 5 seconds")
        sys.exit(1)

    message = json.dumps(payload, indent=2)
    result = client.publish(topic, message, qos=1)
    result.wait_for_publish()

    print(f"\nPublished ShipmentDelayed to: {topic}")
    print(f"Payload:\n{message}")

    client.disconnect()
    client.loop_stop()


def main():
    parser = argparse.ArgumentParser(description="Publish a ShipmentDelayed event")
    parser.add_argument("--store", default="042", help="Store ID (default: 042)")
    parser.add_argument("--delay", type=int, default=180, help="Delay in minutes (default: 180)")
    parser.add_argument("--shipment", default="SHP-1001", help="Shipment ID (default: SHP-1001)")
    parser.add_argument("--skus", nargs="+", default=DEFAULT_SKUS, help="SKUs on board")
    args = parser.parse_args()

    payload = build_payload(args.store, args.delay, args.shipment, args.skus)
    publish(payload)


if __name__ == "__main__":
    main()
