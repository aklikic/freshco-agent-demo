# Feature Specification — FreshCo Stock-out Firefighter

> Technology-agnostic. This spec defines *what* the system does, not *how* it's built.

### What changed during build

This spec was written before implementation. These items changed:

- **ReplenishmentAgent:** spec says "separate service" (section 7.3) — built as a **native
  Agent Mesh agent**. LangGraph/A2A swap deferred. Same behavior, different runtime.
- **Tools:** spec defines SQL tools querying read models — tools are **stubbed with hardcoded
  demo data** because the STR sandbox blocks host filesystem access.
- **HITL:** spec defines approval rules (section 7.4) — HITL works via **desktop app chat
  or CLI only**, not via event mesh entrypoint (requires interactive session).
- **A2A governance (G5):** not tested — ReplenishmentAgent is native, not external.

See `setup-log.md` for the full build evidence.

## 1. Business problem

A grocery chain loses revenue when delivery trucks arrive late and shelves go empty before
restocking. Today a store manager notices hours later, calls around, and manually arranges
a transfer from a nearby store. The response is slow, inconsistent, and unaudited.

## 2. Desired outcome

An automated, event-driven system that:
1. Detects a truck delay **within seconds** of the logistics system reporting it.
2. Determines which products will run out before the truck arrives.
3. Proposes a fix (stock transfer from the nearest store with surplus).
4. Routes the proposal through human approval with role-based authority limits.
5. Executes the transfer command to the warehouse management system.
6. Audits every decision and action.

```mermaid
flowchart LR
    A[Truck delayed] -->|event| B[Detect delay]
    B --> C[Assess impact]
    C --> D{Severity?}
    D -->|low| E[Log only]
    D -->|medium| F[Propose transfer]
    D -->|high| F
    F --> G{Approval required?}
    G -->|no, medium| H[Execute transfer]
    G -->|yes, high| I[Human approves]
    I -->|approved| H
    I -->|denied| J[Log denial]
    H --> K[WMS processes transfer]

    style A fill:#e74c3c,color:#fff
    style K fill:#27ae60,color:#fff
    style I fill:#f39c12,color:#fff
```

## 3. Scenario

**Company:** FreshCo — a fictional Dutch grocery chain with 60 stores.

**Trigger:** Delivery truck carrying shipment `SHP-1001` to **store 042** (Amsterdam Oost)
is reported 3 hours late. Estimated new arrival: 15:00 instead of 12:00.

**Stores involved:**
| Store | Location | Role |
|-------|----------|------|
| 042 | Amsterdam Oost | Receiving store (truck delayed) |
| 017 | Amsterdam West | Nearest store with surplus stock |
| 089 | Utrecht Centrum | Backup store |

## 4. Event Storming

Discovery of the domain events, commands, and actors. This is how we arrived at the
events, data model, and agent design in the sections that follow.

```mermaid
flowchart LR
    HS[Truck is late<br/>shelves will empty] ~~~ A1

    A1[Logistics<br/>system] --> E1[Shipment<br/>Delayed]
    E1 --> C1[Assess<br/>impact]
    C1 --> A2[ImpactAgent]
    A2 -.-> R1[Inventory +<br/>stock levels]
    A2 -.-> R2[Sales rates<br/>by hour]
    A2 --> E2[Impact<br/>Assessed]

    E2 --> C2[Propose<br/>transfer]
    C2 --> A3[Replenishment<br/>Agent]
    A3 -.-> R3[Store<br/>directory]
    A3 --> E3[Transfer<br/>Proposed]

    E3 --> C3[Approve<br/>transfer]
    C3 --> A4[Store / Regional<br/>manager]
    A4 --> E4[Transfer<br/>Approved]
    A4 --> E7[Transfer<br/>Denied]

    E4 --> C4[Publish transfer<br/>command]
    C4 --> E5[Transfer<br/>Requested]

    E5 --> A5[WMS]
    A5 --> E6[Transfer<br/>Completed]

    style HS fill:#ff6b6b,color:#fff
    style E1 fill:#e67e22,color:#fff
    style E2 fill:#e67e22,color:#fff
    style E3 fill:#e67e22,color:#fff
    style E4 fill:#e67e22,color:#fff
    style E5 fill:#e67e22,color:#fff
    style E6 fill:#e67e22,color:#fff
    style E7 fill:#e67e22,color:#fff
    style C1 fill:#3498db,color:#fff
    style C2 fill:#3498db,color:#fff
    style C3 fill:#3498db,color:#fff
    style C4 fill:#3498db,color:#fff
    style A1 fill:#f1c40f,color:#333
    style A2 fill:#f1c40f,color:#333
    style A3 fill:#f1c40f,color:#333
    style A4 fill:#f1c40f,color:#333
    style A5 fill:#f1c40f,color:#333
    style R1 fill:#27ae60,color:#fff
    style R2 fill:#27ae60,color:#fff
    style R3 fill:#27ae60,color:#fff
```

The diagram reads left-to-right as a timeline. Dashed lines (-.->)  indicate read model
lookups. The fork at the approval step shows both outcomes: approved → requested → WMS → completed;
denied → end (audit logged, no WMS action).

### Event Storming legend

| Color | Element | Examples in this domain |
|-------|---------|----------------------|
| Orange | Domain events (things that happened) | ShipmentDelayed, TransferApproved, TransferDenied, TransferRequested, TransferCompleted |
| Blue | Commands (actions triggered by events) | Assess impact, Propose transfer, Approve transfer, Publish transfer command |
| Yellow | Actors (who/what issues commands) | Logistics system, ImpactAgent, ReplenishmentAgent, Store/Regional manager, WMS |
| Green | Read models (data queried, not modified) | Inventory, Sales rates, Store directory |
| Red | Hot spots (pain points, risks) | Truck is late → shelves will empty |
| Dashed | Internal events (workflow-internal) | ImpactAssessed, TransferProposed — no broker topic |

### What the commands do

**Assess impact** — When a truck is delayed, the question is: *which products will run out
before it arrives?* The ImpactAgent queries current stock levels and hourly sales rates for
each SKU on the delayed truck, then projects forward: `current stock - (sales per hour × hours
of delay)`. Any SKU that drops to or below its reorder point is "at risk."

**Example:** Store 042 has 24 units of milk. It sells ~8.5 per hour. The truck is 3 hours late.
Projected stock at arrival: `24 - (8.5 × 3) = -1.5` → milk will stock out before the truck
arrives. Beer sells only 2 per hour → `30 - (2 × 3) = 24` → beer is fine.

**Severity classification** — The assessment determines how urgently to act:

| Severity | Condition | What happens |
|----------|-----------|-------------|
| **Low** | No SKU at risk | Log only. The delay doesn't threaten stock levels. |
| **Medium** | Only non-perishable SKUs at risk, ≤ 5 items | Auto-approve a store transfer — the cost of empty shelves outweighs the transfer cost, and the items won't spoil. |
| **High** | Any perishable SKU at risk, OR > 5 SKUs at risk | Require human approval — perishables are time-sensitive and high-volume transfers are expensive. A manager must decide. |

**Propose transfer** — For medium or high severity, the ReplenishmentAgent finds the nearest
store with surplus stock for each at-risk SKU, preferring a single source store to keep
logistics simple, and calculates the total cost.

**Approve transfer** — For high severity only. The approval-router checks the transfer cost
against the approver's role: store managers can approve up to EUR 500 for their own store;
anything above goes to a regional manager. _(See section 7.4 for the full rules.)_

### Key discoveries from Event Storming

1. **7 events, 2 scopes:** 5 events cross system boundaries and need broker topics.
   2 events (ImpactAssessed, TransferProposed) are workflow-internal — they flow within
   the DAG and are captured by Agent Mesh observability, not the broker.

2. **Approval produces two distinct events:** TransferApproved (a decision) and
   TransferRequested (a command to WMS) are separate. TransferDenied is a valid
   alternative outcome — it needs audit logging but triggers no WMS action.

3. **Three read models drive agent decisions:** Inventory, sales rates, and store directory.
   All three are queried by agents, not modified — they're read models, not aggregates.

4. **The hot spot is time:** The value of this system is speed — detecting stock-out risk
   within seconds, not hours. Every design choice should minimize latency.

## 5. Data model

### 5.1 Inventory

| Field | Type | Example |
|-------|------|---------|
| store_id | string | "042" |
| sku | string | "NL-MILK-001" |
| product_name | string | "Whole Milk 1L" |
| category | enum | perishable, non_perishable, frozen |
| current_stock | int | 24 |
| reorder_point | int | 10 |

### 5.2 Sales rate

| Field | Type | Example |
|-------|------|---------|
| store_id | string | "042" |
| sku | string | "NL-MILK-001" |
| hour | int (0-23) | 10 |
| avg_units_sold | float | 8.5 |

### 5.3 Store directory

| Field | Type | Example |
|-------|------|---------|
| store_id | string | "042" |
| name | string | "Amsterdam Oost" |
| lat / lon | float | 52.361 / 4.928 |
| transfer_time_min | map[store_id → int] | {"017": 25, "089": 45} |

**Scale:** 3 stores, ~30 SKUs, hourly sales curves for peak hours (08:00–20:00).

## 6. Events

### Event summary

| # | Event | Scope | Published by | Topic |
|---|-------|-------|-------------|-------|
| 6.1 | ShipmentDelayed | Boundary | Logistics system | `logistics/shipment/delayed/...` |
| 6.2 | ImpactAssessed | Workflow-internal | ImpactAgent | — (DAG internal) |
| 6.3 | TransferProposed | Workflow-internal | ReplenishmentAgent | — (DAG internal) |
| 6.4 | TransferApproved | Boundary | ApprovalAgent / system | `store/transfer/approved/...` |
| 6.5 | TransferDenied | Boundary | ApprovalAgent | `store/transfer/denied/...` |
| 6.6 | TransferRequested | Boundary | Workflow (publish step) | `store/transfer/requested/...` |
| 6.7 | TransferCompleted | Boundary | WMS | `store/transfer/completed/...` |

Workflow-internal events flow within the DAG and don't need broker topics. They are
documented here for completeness and audit traceability — Agent Mesh observability
captures them as agent interaction logs.

---

### 6.1 ShipmentDelayed

Trigger event. Published when the logistics system detects a truck is running late.

**Scope:** Boundary (logistics system → broker)

```json
{
  "shipmentId": "SHP-1001",
  "storeId": "042",
  "country": "NL",
  "originalEta": "2026-11-26T12:00:00Z",
  "revisedEta": "2026-11-26T15:00:00Z",
  "delayMinutes": 180,
  "skusOnBoard": ["NL-MILK-001", "NL-BREAD-002", "NL-BEER-010", "NL-SOAP-005"],
  "timestamp": "2026-11-26T09:00:00Z"
}
```

**Topic pattern:** `logistics/shipment/delayed/{country}/{storeId}/{shipmentId}`
**Example:** `logistics/shipment/delayed/NL/042/SHP-1001`

---

### 6.2 ImpactAssessed

Result of the ImpactAgent's analysis. Passed to the decision node within the workflow.

**Scope:** Workflow-internal (ImpactAgent → Decision node)

```json
{
  "shipmentId": "SHP-1001",
  "storeId": "042",
  "delayMinutes": 180,
  "atRiskSkus": [
    {
      "sku": "NL-MILK-001",
      "productName": "Whole Milk 1L",
      "category": "perishable",
      "currentStock": 24,
      "projectedStockAtEta": 3,
      "reorderPoint": 10,
      "hoursUntilStockout": 2.5,
      "urgency": "critical"
    },
    {
      "sku": "NL-BREAD-002",
      "productName": "Whole Wheat Bread",
      "category": "perishable",
      "currentStock": 18,
      "projectedStockAtEta": 6,
      "reorderPoint": 8,
      "hoursUntilStockout": 3.1,
      "urgency": "high"
    }
  ],
  "safeSkus": ["NL-BEER-010", "NL-SOAP-005"],
  "severity": "high",
  "timestamp": "2026-11-26T09:01:15Z"
}
```

**No topic** — flows within the workflow DAG. Logged via Agent Mesh observability.

---

### 6.3 TransferProposed

The ReplenishmentAgent's recommendation. Passed to the approval step within the workflow.

**Scope:** Workflow-internal (ReplenishmentAgent → ApprovalAgent)

```json
{
  "shipmentId": "SHP-1001",
  "storeId": "042",
  "sourceStoreId": "017",
  "sourceStoreName": "Amsterdam West",
  "transferTimeMin": 25,
  "items": [
    {"sku": "NL-MILK-001", "productName": "Whole Milk 1L", "quantity": 40, "unitCost": 0.89},
    {"sku": "NL-BREAD-002", "productName": "Whole Wheat Bread", "quantity": 25, "unitCost": 1.20}
  ],
  "totalCost": 65.60,
  "severity": "high",
  "timestamp": "2026-11-26T09:03:45Z"
}
```

**No topic** — flows within the workflow DAG. Logged via Agent Mesh observability.

---

### 6.4 TransferApproved

A human or the system approved the transfer. Published to the broker for audit and
analytics. Followed immediately by TransferRequested (the command to WMS).

**Scope:** Boundary (workflow → broker)

```json
{
  "transferId": "TRF-0007",
  "shipmentId": "SHP-1001",
  "storeId": "042",
  "country": "NL",
  "sourceStoreId": "017",
  "totalCost": 65.60,
  "severity": "high",
  "approvedBy": "regional_mgr_nl",
  "approvedAt": "2026-11-26T09:05:30Z",
  "autoApproved": false,
  "timestamp": "2026-11-26T09:05:30Z"
}
```

**Topic pattern:** `store/transfer/approved/{country}/{storeId}/{transferId}`

**Note:** For medium-severity auto-approved transfers, `approvedBy` = `"system"`,
`autoApproved` = `true`.

---

### 6.5 TransferDenied

A human denied the transfer. Published to the broker for audit. No WMS action follows.

**Scope:** Boundary (workflow → broker)

```json
{
  "transferId": "TRF-0007",
  "shipmentId": "SHP-1001",
  "storeId": "042",
  "country": "NL",
  "sourceStoreId": "017",
  "totalCost": 65.60,
  "severity": "high",
  "deniedBy": "store_mgr_042",
  "deniedAt": "2026-11-26T09:05:30Z",
  "reason": "cost_exceeds_authority",
  "timestamp": "2026-11-26T09:05:30Z"
}
```

**Topic pattern:** `store/transfer/denied/{country}/{storeId}/{transferId}`

---

### 6.6 TransferRequested

Command event. Published after approval. Tells WMS to execute the transfer.

**Scope:** Boundary (workflow → WMS via broker)

```json
{
  "transferId": "TRF-0007",
  "storeId": "042",
  "country": "NL",
  "sourceStoreId": "017",
  "reason": "shipment_delay",
  "triggerShipmentId": "SHP-1001",
  "items": [
    {"sku": "NL-MILK-001", "productName": "Whole Milk 1L", "quantity": 40, "unitCost": 0.89},
    {"sku": "NL-BREAD-002", "productName": "Whole Wheat Bread", "quantity": 25, "unitCost": 1.20}
  ],
  "totalCost": 65.60,
  "severity": "high",
  "approvedBy": "regional_mgr_nl",
  "approvedAt": "2026-11-26T09:05:30Z",
  "autoApproved": false,
  "timestamp": "2026-11-26T09:05:31Z"
}
```

**Topic pattern:** `store/transfer/requested/{country}/{storeId}/{transferId}`

---

### 6.7 TransferCompleted

Acknowledgement event. Published by WMS after processing the transfer.

**Scope:** Boundary (WMS → broker)

```json
{
  "transferId": "TRF-0007",
  "storeId": "042",
  "country": "NL",
  "sourceStoreId": "017",
  "status": "completed",
  "completedAt": "2026-11-26T09:35:00Z",
  "timestamp": "2026-11-26T09:35:01Z"
}
```

**Topic pattern:** `store/transfer/completed/{country}/{storeId}/{transferId}`

---

### Topic taxonomy

Convention: `{domain}/{entity}/{verb}/{country}/{storeId}/{id}`

| Topic | Event |
|-------|-------|
| `logistics/shipment/delayed/NL/042/SHP-1001` | ShipmentDelayed |
| `store/transfer/approved/NL/042/TRF-0007` | TransferApproved |
| `store/transfer/denied/NL/042/TRF-0007` | TransferDenied |
| `store/transfer/requested/NL/042/TRF-0007` | TransferRequested |
| `store/transfer/completed/NL/042/TRF-0007` | TransferCompleted |

## 7. Agents

### 7.1 ImpactAgent

**Trigger event:** ShipmentDelayed (section 6.1)
**Command:** Assess Impact
**Input data:** ShipmentDelayed payload (storeId, delayMinutes, revisedEta, skusOnBoard)
**Output event:** ImpactAssessed (section 6.2)

**Tools:**

| Tool | Purpose | Reads |
|------|---------|-------|
| `query_inventory` | Get current stock for each SKU at a given store | Inventory (5.1) |
| `query_sales_rates` | Get average hourly sales for each SKU at a given store for a time window | Sales rate (5.2) |

**Behavior:**
1. Call `query_inventory` for the delayed store: current stock for each SKU on the truck.
2. Call `query_sales_rates` for the delay window (current hour → revised ETA).
3. Calculate projected stock at revised ETA: `current_stock - SUM(avg_units_sold)` for each hour.
4. Flag SKUs where projected stock ≤ reorder point as "at risk".
5. Classify severity (see section 7.2).
6. Return at-risk SKUs sorted by urgency (perishable first, then by hours-until-stockout).

```mermaid
flowchart TD
    A[Command: Assess Impact<br/>data: ShipmentDelayed payload] --> B[Query inventory for store]
    B --> C[Query sales rates for delay window]
    C --> D[Calculate projected stock per SKU]
    D --> E{Projected stock ≤ reorder point?}
    E -->|yes| F[Flag as at-risk]
    E -->|no| G[SKU is safe]
    F --> H[Sort: perishable first, then urgency]
    H --> I[Output: ImpactAssessed event]

    style A fill:#3498db,color:#fff
    style I fill:#e67e22,color:#fff
    style F fill:#f39c12,color:#fff
    style G fill:#27ae60,color:#fff
```

**Example output:**
```json
{
  "storeId": "042",
  "delayMinutes": 180,
  "atRiskSkus": [
    {
      "sku": "NL-MILK-001",
      "productName": "Whole Milk 1L",
      "category": "perishable",
      "currentStock": 24,
      "projectedStockAtEta": 3,
      "reorderPoint": 10,
      "hoursUntilStockout": 2.5,
      "urgency": "critical"
    },
    {
      "sku": "NL-BREAD-002",
      "productName": "Whole Wheat Bread",
      "category": "perishable",
      "currentStock": 18,
      "projectedStockAtEta": 6,
      "reorderPoint": 8,
      "hoursUntilStockout": 3.1,
      "urgency": "high"
    }
  ],
  "safeSkus": ["NL-BEER-010", "NL-SOAP-005"],
  "severity": "high"
}
```

### 7.2 Decision node — severity classification

**Input event:** ImpactAssessed (section 6.2)
**Output:** Severity level → determines workflow routing

| Condition | Severity | Workflow route |
|-----------|----------|----------------|
| No SKU at risk | low | Log only, no transfer |
| Only non-perishable SKUs at risk, ≤ 5 SKUs | medium | Propose Transfer → auto-approve → execute |
| Any perishable SKU at risk, OR > 5 SKUs at risk | high | Propose Transfer → human approval → execute |

### 7.3 ReplenishmentAgent

**Command:** Propose Transfer
**Input data:** ImpactAssessed payload (at-risk SKUs, severity) + store directory (read model)
**Output event:** TransferProposed (section 6.3)

**Tools:**

| Tool | Purpose | Reads |
|------|---------|-------|
| `query_store_inventory` | Check stock at candidate source stores for specific SKUs | Inventory (5.1) |
| `lookup_store_directory` | Get nearby stores with transfer times | Store directory (5.3) |

**Behavior:**
1. Call `lookup_store_directory` to find nearby stores sorted by transfer time.
2. For each at-risk SKU, call `query_store_inventory` on candidate stores to find one with surplus (current stock > reorder point + requested quantity).
3. Prefer a single source store to minimize logistics.
4. Calculate total cost: `SUM(quantity * unit_cost)`.
5. Return a transfer proposal.

**Deployment note:** This agent runs as a separate service with its own lifecycle — it is
not embedded in the main workflow runtime. This is a spec-level choice: the replenishment
logic may be owned by a different team, updated independently, or replaced without changing
the workflow. The implementation plan (plan.md D4) uses this separation to demonstrate
cross-framework agent interoperability.

```mermaid
flowchart TD
    A[At-risk SKU list] --> B[For each SKU: find nearest store with surplus]
    B --> C[Prefer single source store]
    C --> D[Calculate quantities and total cost]
    D --> E[Return transfer proposal]

    style A fill:#e74c3c,color:#fff
    style E fill:#27ae60,color:#fff
```

**Example output:**
```json
{
  "sourceStoreId": "017",
  "sourceStoreName": "Amsterdam West",
  "transferTimeMin": 25,
  "items": [
    {"sku": "NL-MILK-001", "productName": "Whole Milk 1L", "quantity": 40, "unitCost": 0.89},
    {"sku": "NL-BREAD-002", "productName": "Whole Wheat Bread", "quantity": 25, "unitCost": 1.20}
  ],
  "totalCost": 65.60
}
```

### 7.4 ApprovalAgent

**Command:** Approve Transfer
**Input data:** TransferProposed payload (source store, items, totalCost, severity)
**Output event:** TransferApproved (section 6.4) or TransferDenied (section 6.5)

**Tools:**

| Tool | Purpose | Side effect |
|------|---------|-------------|
| `check_approval_authority` | Given a user role and transfer cost, return whether the user can approve | None (read-only check) |
| `submit_transfer` | Present the transfer for human approval; block until approved or denied | Publishes TransferApproved or TransferDenied |
| `publish_event` | Publish the approval/denial event to the broker | TransferApproved or TransferDenied on broker topic |

**Approval rules:**

| Role | Can approve up to | Scope |
|------|-------------------|-------|
| Store manager | EUR 500 | Own store only |
| Regional manager | Unlimited | All stores in region |

- **High severity:** approval required. Check cost: if ≤ EUR 500, present to store manager;
  if > EUR 500, route directly to regional manager (store manager cannot approve).
- **Medium severity:** auto-approved — system emits TransferApproved with `autoApproved: true`.
- **Low severity:** no transfer, no approval needed.

### 7.5 WMS consumer

**Trigger event:** TransferRequested (section 6.6)
**Command:** Execute Transfer
**Output event:** TransferCompleted (section 6.7)

**Note:** The WMS consumer is not an AI agent — it's a traditional message consumer.
No tools or LLM calls. Listed here because it's an actor in the Event Storming flow.

**Behavior:**
1. Receive from a queue partitioned by storeId (ordering guarantee per store).
2. Deduplicate on transferId (idempotent — reprocessing the same transfer is a no-op).
3. Log the transfer details clearly.
4. Publish TransferCompleted event.

## 8. End-to-end flow

```mermaid
sequenceDiagram
    participant Truck as Truck Simulator
    participant Broker as Event Broker
    participant Q1 as Store Ops Queue
    participant Q2 as Analytics Queue
    participant Q3 as Audit Queue
    participant IA as ImpactAgent
    participant DN as Decision Node
    participant RA as ReplenishmentAgent<br/>(via A2A)
    participant HM as Human Approver
    participant Q4 as WMS Queue<br/>(partitioned)
    participant WMS as WMS Consumer

    Truck->>Broker: 1. ShipmentDelayed (MQTT)
    Broker->>Q1: 2. Fan-out
    Broker->>Q2: 2. Fan-out
    Broker->>Q3: 2. Fan-out
    Q1->>IA: 3. Consume event
    IA->>IA: 4. query_inventory + query_sales_rates → at-risk SKUs
    IA->>DN: 5. At-risk SKU list
    DN->>DN: 6. Classify severity

    alt low severity
        DN->>Broker: 6a. Log only, no transfer
    end

    alt medium severity
        DN->>RA: 7. Propose transfer
        RA->>RA: 8. Find source store, calculate quantities
        RA->>Broker: 9a. TransferApproved (auto, logged)
        RA->>Broker: 9b. TransferRequested
        Broker->>Q4: 10. Partitioned by storeId
    end

    alt high severity
        DN->>RA: 7. Propose transfer
        RA->>RA: 8. Find source store, calculate quantities
        RA->>HM: 9a. Approval required (routed by cost/role)
        HM->>Broker: 10a. TransferApproved
        HM->>Broker: 10b. TransferRequested
        Broker->>Q4: 11. Partitioned by storeId
    end

    Q4->>WMS: 12. Consume (idempotent, dedupe)
    WMS->>Broker: 13. TransferCompleted
```

## 9. Fan-out pattern

The same ShipmentDelayed event is consumed by three independent subscribers:

```mermaid
flowchart TD
    P[Truck Simulator] -->|publish| T[logistics/shipment/delayed/NL/042/SHP-1001]
    T --> Q1[Store Ops Queue<br/>Agent workflow processes delay]
    T --> Q2[Analytics Queue<br/>Dashboard / BI ingestion]
    T --> Q3[Audit Queue<br/>Compliance log, immutable record]

    style P fill:#3498db,color:#fff
    style T fill:#9b59b6,color:#fff
    style Q1 fill:#e67e22,color:#fff
    style Q2 fill:#1abc9c,color:#fff
    style Q3 fill:#95a5a6,color:#fff
```

## 10. Resilience requirements

| Requirement | Behavior |
|-------------|----------|
| Consumer crash | Messages redelivered from queue, no data loss |
| Duplicate delivery | WMS deduplicates on transferId |
| Poison message | After 3 redelivery attempts, move to dead-letter queue |
| Timeout | Transfer requests expire after 10 minutes (stale proposals are dangerous) |
| Agent schema validation failure | Agent retries up to 2 times with LLM feedback on schema mismatch |
| Agent transient failure (timeout, rate limit) | Workflow retries agent node up to 3 times with exponential backoff |
| Workflow failure | on_exit handler logs the failure with shipmentId/storeId for manual review |
| Workflow timeout | 5-minute workflow timeout, 2-minute per-node timeout |
| Tool node failure | No retry (by design) — tool errors fail the workflow; entrypoint nacks for redelivery |

## 11. Success criteria

### Functional

| # | Criterion | How to verify | Harness (local) | External |
|---|-----------|---------------|-----------------|----------|
| F1 | Delay detected within seconds | Timestamp delta: event publish → agent start < 5s | `sam` logs | — |
| F2 | Correct at-risk SKUs identified | Compare agent output to manual calculation against seed data | `sam eval` (response match) | — |
| F3 | Severity classified correctly | Test all 3 levels: low, medium, high | `sam eval` (tool match) | — |
| F4 | Transfer proposal is feasible | Source store has enough stock; cost correct | `sam eval` (response match + LLM judge) | — |
| F5 | Approval enforced by role | Store mgr blocked above EUR 500; regional approves. HITL approve → TransferRequested. HITL deny → TransferDenied. | `sam task send --hil-auto-approve` / `--hil-deny <file>` | AM desktop (approval card) |
| F6 | Transfer executed exactly once | Replay same event → no duplicate in WMS | Script: publish twice, check WMS logs | — |
| F7 | Fan-out works | Same event in all 3 queues | Script: publish + check queue depths | Broker console |
| F8 | Ordering maintained | Two transfers for same store processed in order | Script: publish 2 events, check WMS log order | — |
| F9 | Resilience proven | Kill consumer → restart → redelivered | Script: kill + restart + check | Broker console (queue depth) |
| F10 | Every decision audited | Audit queue has records for each step | Script: drain audit queue, check completeness | — |

### Agent-level

| # | Criterion | How to verify | Harness (local) | External |
|---|-----------|---------------|-----------------|----------|
| A1 | ImpactAgent low severity (short delay, no SKU at risk) | `sam task send` with 30-min delay → severity=low | `sam eval` | — |
| A2 | ImpactAgent medium severity (non-perishable only) | `sam task send` with non-perishable SKUs only → severity=medium | `sam eval` | — |
| A3 | ImpactAgent high severity (perishable at risk) | `sam task send` with demo scenario → severity=high | `sam eval` | — |
| A4 | ReplenishmentAgent no surplus available | `sam task send` with SKUs no store has → empty proposal with reason | `sam eval` | — |
| A5 | ApprovalAgent cost ≤ EUR 500 (store mgr can approve) | `sam task send` with totalCost=400 → can_approve=true | `sam eval` | — |
| A6 | ApprovalAgent cost > EUR 500 (escalate) | `sam task send` with totalCost=600 → escalate_to=regional_manager | `sam eval` | — |
| A7 | ApprovalAgent denial path | `sam task send --hil-deny` → TransferDenied | `sam eval` | AM desktop |

### Integration

| # | Criterion | How to verify | Harness (local) | External |
|---|-----------|---------------|-----------------|----------|
| I1 | Full workflow high severity (event-driven) | Simulator → broker → entrypoint → workflow completes | `sam` logs + Activities | AM desktop |
| I2 | Full workflow medium severity (auto-approve) | Event with non-perishable only → skips ApprovalAgent → publishes | `sam` logs | — |
| I3 | Full workflow low severity (log only) | Event with short delay → no transfer | `sam` logs | — |
| I4 | WMS receives TransferRequested | Workflow publishes → WMS consumer logs it | WMS consumer logs | — |
| I5 | Duplicate event handling | Publish same shipmentId twice → second run doesn't create duplicate transfer | WMS dedup check | — |
| I6 | Multiple stores delayed | Two events for different stores → both processed, correct partitioning | Queue depth + WMS logs | — |

### Infrastructure

| # | Criterion | How to verify | Harness (local) | External |
|---|-----------|---------------|-----------------|----------|
| Q1 | DMQ receives poison messages | Publish invalid message → 3 redeliveries → lands in q.wms.transfers.dmq | SEMP: check DMQ depth | Broker console |
| Q2 | TTL expires stale messages | Publish to q.wms.transfers → wait 10 min → message gone | SEMP: check queue depth | — |
| Q3 | Partitioned queue ordering | Two messages same storeId → same partition → processed in order | WMS consumer log order | — |

### Governance

| # | Criterion | How to verify | Harness (local) | External |
|---|-----------|---------------|-----------------|----------|
| G1 | Token usage tracked per agent | Each agent call logged with token count | `sam` logs / Activities | AM dashboard |
| G2 | Token budget enforced | Agent exceeding budget is warned/blocked | Config + test with low budget | AM dashboard |
| G3 | RBAC limits tool access | Restricted role cannot call unauthorized tools | `sam eval` or manual test | AM desktop (Enterprise) |
| G4 | Audit trail is complete | Every agent decision, approval, and denial logged | Script: drain audit queue | — |
| G5 | A2A agent governed at edge *(deferred — T44)* | External agent calls tracked with token usage | `sam` logs | AM dashboard |

### Observability

| # | Criterion | How to verify | Harness (local) | External |
|---|-----------|---------------|-----------------|----------|
| O1 | Token count per agent per run visible | Activities view shows token breakdown | Activities API | AM dashboard |
| O2 | Workflow execution time < 60s | Activities view shows duration | Activities API | AM dashboard |
| O3 | Tool call success/failure rate visible | Activities view shows tool call outcomes | Activities API | AM dashboard |

### Evaluation

| # | Criterion | How to verify | Harness (local) | External |
|---|-----------|---------------|-----------------|----------|
| E1 | Eval dataset covers all paths | ~10 cases: all severities, boundaries, errors | Review dataset YAML | — |
| E2 | Tool match evaluator passes | Agents call correct tools with correct args | `sam eval` | — |
| E3 | Response match evaluator passes | Agent outputs match expected values | `sam eval` | — |
| E4 | LLM judge passes (factuality) | Agent reasoning matches data | `sam eval` | — |
| E5 | Regression detected | Breaking a prompt → eval fails | `sam eval` (break + verify failure) | — |
| E6 | CI gate blocks bad changes | PR with broken prompt fails CI | Push branch → check GH Actions | GitHub Actions |
| E7 | Model comparison captured | Frontier vs cheaper model scored side-by-side | — | AM Experiment Lab |

### Harness testing tools

What the harness (Claude Code / CLI) needs to validate each criterion:

| # | Criterion | Test tool | Harness-testable? |
|---|-----------|-----------|-------------------|
| F1 | Delay detected within seconds | `sam` logs — check timestamp delta | Yes |
| F2 | Correct at-risk SKUs | `sam eval` — response match | Yes |
| F3 | Severity classified correctly | `sam eval` — tool match | Yes |
| F4 | Transfer proposal feasible | `sam eval` — response match + LLM judge | Yes |
| F5 | Approval enforced by role | `sam task send --hil-approve` / `--hil-deny` — script both roles | Yes |
| F6 | Executed exactly once | Script: publish twice, check WMS logs for dedupe | Yes |
| F7 | Fan-out works | Broker MCP: check queue depths after publish | Yes |
| F8 | Ordering maintained | Script: publish 2 events, check WMS log order | Yes |
| F9 | Resilience proven | Script: kill consumer, restart, check redelivery + Broker MCP queue depth | Yes |
| F10 | Every decision audited | Script: drain audit queue, check completeness | Yes |
| G1 | Token usage tracked | `sam` logs / API | Yes |
| G2 | Token budget enforced | Config low budget + run agent + check warning in `sam` logs | Yes |
| G3 | RBAC limits access | `sam eval` with restricted role | Yes (Enterprise) |
| G4 | Audit trail complete | Script: drain audit queue | Yes |
| G5 | A2A governed at edge *(deferred — T44)* | `sam` logs — check external agent call logged | Deferred |
| E1 | Dataset covers all paths | Review dataset YAML | Yes |
| E2 | Tool match passes | `sam eval` | Yes |
| E3 | Response match passes | `sam eval` | Yes |
| E4 | LLM judge passes | `sam eval` | Yes |
| E5 | Regression detected | `sam eval` — break prompt, verify failure | Yes |
| E6 | CI gate blocks bad changes | `sam eval` locally (GitHub Actions is a deployment choice) | Yes |
| E7 | Model comparison | `sam eval` against both models, compare scores | Yes (scores) |

```mermaid
pie title Harness coverage (38 criteria)
    "Fully harness-testable" : 35
    "Harness-testable but UI tells better story" : 3
```

**38 of 38 criteria are testable from the harness** using `sam eval`, `sam task send`,
Broker MCP, and scripts. No criterion strictly requires a console or desktop UI.

The 2 where the UI adds value (not required, but better for the demo):
- **F5 (HITL approval)** — `sam task send --hil-approve` works for testing; the AM desktop
  approval card is better for the live demo audience
- **E7 (model comparison)** — `sam eval` produces scores for both models; the Experiment Lab
  UI shows them side-by-side visually

**Implication for the SDD proposal (T62):** all criteria are testable via CLI (`sam` +
Broker MCP + scripts). Claude Code can also create agent/workflow YAML (they're files) and
shell out to `sam` to load, run, and eval them. Nothing is blocked.

The DX gaps are about **quality, not capability:**
- **No skill** (T61 fills this) — Claude Code can write YAML but guesses at config structure
  without grounding. A skill means correct config on the first try, fewer iterations.
- **No MCP** — Claude Code shells out to `sam` and parses text output. An MCP server would
  give structured JSON responses, proper error handling, and tool integration. Ergonomics,
  not a blocker.