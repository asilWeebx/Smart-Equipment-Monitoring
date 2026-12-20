# MQTT data dictionary, Group 1

Status: waiting for the official MQTT Project Data Dictionary.
Replace every TBD with the exact value from that document. Do not guess keys.

Subscription: `group01/#`
Example topic: `group01/industrial/machine01`
Three machines, each sends about one JSON message per second.

## Metadata

| Meaning | JSON key | Type | Field in `Reading` |
| --- | --- | --- | --- |
| Device ID | TBD | TBD | `device_id` |
| Timestamp | TBD | TBD | `timestamp` |
| Run ID | TBD | TBD | `run_id` |
| Sequence number | TBD | TBD | `sequence` |
| Synthetic-data flag | TBD | TBD | `synthetic` |

## Telemetry (12 fields)

| Meaning | JSON key | Type | Unit | Valid range |
| --- | --- | --- | --- | --- |
| Machine temperature | TBD | TBD | TBD | TBD |
| Vibration | TBD | TBD | TBD | TBD |
| Pressure | TBD | TBD | TBD | TBD |
| Rotational speed | TBD | TBD | TBD | TBD |
| Electrical load | TBD | TBD | TBD | TBD |
| Operating status | TBD | TBD | TBD | TBD |
| Oil level | TBD | TBD | TBD | TBD |
| 5 more fields | TBD | TBD | TBD | TBD |
