#!/usr/bin/env python3
"""WMS consumer — subscribes to TransferRequested, deduplicates, publishes TransferCompleted.

Usage:
    python3 wms/consumer.py

Reads broker connection from .env. Subscribes to q.wms.transfers queue
(created in Phase 3). For Phase 2 testing, subscribes directly to topic:
    store/transfer/requested/>

Deduplicates on transferId (in-memory set).
Publishes TransferCompleted to:
    store/transfer/completed/{country}/{storeId}/{transferId}
"""
import json
import os
import signal
import ssl
import sys
import time
from datetime import datetime, timezone

import paho.mqtt.client as mqtt
from dotenv import load_dotenv

# Load .env from project root
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

processed_transfers = set()
running = True


def on_connect(client, userdata, flags, rc, properties=None):
    if rc == 0:
        # MQTT uses # for multi-level wildcard (Solace uses > for SMF)
        topic = "store/transfer/requested/#"
        client.subscribe(topic, qos=1)
        print(f"Connected. Subscribed to: {topic}")
        print("Waiting for TransferRequested events... (Ctrl+C to stop)\n")
    else:
        print(f"Connection failed: rc={rc}")
        sys.exit(1)


def on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode())
    except json.JSONDecodeError:
        print(f"  [ERROR] Invalid JSON on {msg.topic}")
        return

    transfer_id = payload.get("transferId", "unknown")

    # Deduplicate
    if transfer_id in processed_transfers:
        print(f"  [DEDUP] Transfer {transfer_id} already processed — skipping")
        return

    processed_transfers.add(transfer_id)

    # Log clearly
    store_id = payload.get("storeId", "?")
    source = payload.get("sourceStoreId", "?")
    items = payload.get("items", [])
    total = payload.get("totalCost", 0)
    severity = payload.get("severity", "?")
    approved_by = payload.get("approvedBy", "?")

    print(f"  [TRANSFER] {transfer_id}")
    print(f"    Store {store_id} ← Store {source}")
    print(f"    Severity: {severity}, Approved by: {approved_by}")
    print(f"    Items:")
    for item in items:
        print(f"      {item.get('productName', '?')}: {item.get('quantity', '?')} units @ €{item.get('unitCost', '?')}")
    print(f"    Total cost: €{total:.2f}")

    # Publish TransferCompleted
    completed = {
        "transferId": transfer_id,
        "storeId": store_id,
        "country": payload.get("country", "NL"),
        "sourceStoreId": source,
        "status": "completed",
        "completedAt": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    }

    completed_topic = f"store/transfer/completed/{completed['country']}/{store_id}/{transfer_id}"
    client.publish(completed_topic, json.dumps(completed), qos=1)
    print(f"    → Published TransferCompleted to: {completed_topic}\n")


def main():
    host = os.environ["SOLACE_HOST"]
    username = os.environ["SOLACE_USERNAME"]
    password = os.environ["SOLACE_PASSWORD"]

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"freshco-wms-{int(time.time())}")
    client.username_pw_set(username, password)
    client.tls_set(cert_reqs=ssl.CERT_REQUIRED)
    client.on_connect = on_connect
    client.on_message = on_message

    def shutdown(sig, frame):
        print("\nShutting down WMS consumer...")
        client.disconnect()
        sys.exit(0)

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    print(f"WMS Consumer starting — connecting to {host}:8883...")
    client.connect(host, 8883, 10)
    client.loop_forever()


if __name__ == "__main__":
    main()
