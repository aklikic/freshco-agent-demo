#!/usr/bin/env python3
"""Generate AsyncAPI specs from Event Portal data.

The EP MCP's asyncApi export endpoint is removed (deprecated Jan 2025, removed Jan 2026).
The replacement endpoint isn't exposed in the MCP server yet.
So we generate the specs from the event/schema data we already have.
"""
import json, os, yaml

DOMAIN = "FreshCo Store Ops"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
SCHEMAS_DIR = os.path.join(PROJECT_DIR, "specs", "schemas")

EVENTS = {
    "ShipmentDelayed": {
        "topic": "logistics/shipment/delayed/{country}/{storeId}/{shipmentId}",
        "description": "Truck delay detected by logistics system",
    },
    "TransferApproved": {
        "topic": "store/transfer/approved/{country}/{storeId}/{transferId}",
        "description": "Transfer approved by human or auto-approved by system",
    },
    "TransferDenied": {
        "topic": "store/transfer/denied/{country}/{storeId}/{transferId}",
        "description": "Transfer denied by human",
    },
    "TransferRequested": {
        "topic": "store/transfer/requested/{country}/{storeId}/{transferId}",
        "description": "Command to WMS to execute the transfer",
    },
    "TransferCompleted": {
        "topic": "store/transfer/completed/{country}/{storeId}/{transferId}",
        "description": "WMS acknowledgement after processing",
    },
}

APPS = {
    "TruckSimulator": {
        "description": "MQTT truck delay simulator",
        "publishes": ["ShipmentDelayed"],
        "subscribes": [],
    },
    "StoreOpsAgents": {
        "description": "Agent Mesh workflow: impact, decision, replenishment, approval",
        "publishes": ["TransferApproved", "TransferDenied", "TransferRequested"],
        "subscribes": ["ShipmentDelayed"],
    },
    "WMS": {
        "description": "Warehouse Management System consumer",
        "publishes": ["TransferCompleted"],
        "subscribes": ["TransferRequested"],
    },
    "Analytics": {
        "description": "Analytics/BI consumer",
        "publishes": [],
        "subscribes": ["ShipmentDelayed", "TransferApproved", "TransferDenied",
                       "TransferRequested", "TransferCompleted"],
    },
    "Audit": {
        "description": "Compliance audit log",
        "publishes": [],
        "subscribes": ["ShipmentDelayed", "TransferApproved", "TransferDenied",
                       "TransferRequested", "TransferCompleted"],
    },
}


def load_schema(event_name):
    path = os.path.join(SCHEMAS_DIR, f"{event_name}.json")
    with open(path) as f:
        schema = json.load(f)
    # Remove $schema and $id — not valid inside AsyncAPI payload
    schema.pop("$schema", None)
    schema.pop("$id", None)
    return schema


def make_asyncapi(app_name, app_def):
    channels = {}

    for event_name in app_def["publishes"]:
        event = EVENTS[event_name]
        channels[event["topic"]] = channels.get(event["topic"], {})
        channels[event["topic"]]["publish"] = {
            "operationId": f"publish{event_name}",
            "summary": event["description"],
            "message": {"$ref": f"#/components/messages/{event_name}"},
        }

    for event_name in app_def["subscribes"]:
        event = EVENTS[event_name]
        channels[event["topic"]] = channels.get(event["topic"], {})
        channels[event["topic"]]["subscribe"] = {
            "operationId": f"subscribe{event_name}",
            "summary": event["description"],
            "message": {"$ref": f"#/components/messages/{event_name}"},
        }

    all_events = set(app_def["publishes"] + app_def["subscribes"])
    messages = {}
    for event_name in sorted(all_events):
        event = EVENTS[event_name]
        messages[event_name] = {
            "name": event_name,
            "title": event_name,
            "summary": event["description"],
            "contentType": "application/json",
            "payload": load_schema(event_name),
        }

    return {
        "asyncapi": "2.5.0",
        "info": {
            "title": app_name,
            "version": "1.0.0",
            "description": f"{app_def['description']} — part of {DOMAIN}",
        },
        "channels": channels,
        "components": {"messages": messages},
    }


if __name__ == "__main__":
    out_dir = os.path.join(PROJECT_DIR, "specs")
    for app_name, app_def in APPS.items():
        spec = make_asyncapi(app_name, app_def)
        path = os.path.join(out_dir, f"{app_name}.yaml")
        with open(path, "w") as f:
            yaml.dump(spec, f, default_flow_style=False, sort_keys=False, allow_unicode=True)
        print(f"  {app_name}.yaml")

    print(f"\nGenerated {len(APPS)} AsyncAPI specs in specs/")
