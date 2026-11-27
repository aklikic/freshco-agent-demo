# Event Portal IDs (for reference during development)

## Application domain
- FreshCo Store Ops: `mi64gwaf9lf`

## Events → Event versions → Schema versions

| Event | Event ID | Event Version ID | Schema Version ID | Topic |
|-------|----------|-----------------|-------------------|-------|
| ShipmentDelayed | ktb7xteijnr | 2yvhw8cabj4 | zp8bc3sa3zh | `logistics/shipment/delayed/{country}/{storeId}/{shipmentId}` |
| ImpactAssessed | fsd8lzxomxo | geddazr1oxy | g03fia8ysl2 | (workflow-internal) |
| TransferProposed | ds3ryydh7gv | 2x6rnu7hd9i | iii7mxgkapw | (workflow-internal) |
| TransferApproved | vyg5u45chkb | 4y6lqlmeor2 | b9uo577umyn | `store/transfer/approved/{country}/{storeId}/{transferId}` |
| TransferDenied | rq36qbtpi80 | 7tl2r8ji9da | l45ewp3fz9t | `store/transfer/denied/{country}/{storeId}/{transferId}` |
| TransferRequested | d8bme3jk7kh | q7f9medh15d | n9hqxrgc23j | `store/transfer/requested/{country}/{storeId}/{transferId}` |
| TransferCompleted | unsgv5dsh9e | 36gq7onjaqw | 1c01ik0rzrf | `store/transfer/completed/{country}/{storeId}/{transferId}` |

## Applications (T12)
_(to be filled)_
