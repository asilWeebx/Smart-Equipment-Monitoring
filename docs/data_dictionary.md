# MQTT data dictionary, Group 1

Status: the keys, types and units were read from the live messages of the
teacher's broker on 2026-12-24. The official MQTT Project Data Dictionary is
still needed for the valid ranges.

Broker: port 8883, TLS, anonymous access. The address is only in `.env`.
Subscription: `group01/#`
Topics: `group01/industrial/machine01`, `machine02` and `machine03`
Each machine sends one flat JSON object per second.

## Metadata

| Meaning | JSON key | Type | Field in `Reading` |
| --- | --- | --- | --- |
| Device ID, same as the end of the topic | `device_id` | string | `device_id` |
| Timestamp, ISO 8601 with time zone | `timestamp` | string | `timestamp` |
| Run ID | `run_id` | string | `run_id` |
| Sequence number | `sequence` | integer | `sequence` |
| Synthetic-data flag | `synthetic` | boolean | `synthetic` |

## Telemetry (12 fields)

`mqtt_client.py` gives every JSON key a short name in `Reading.telemetry`.
The observed values come from 40 seconds of messages, they are not limits.

| Meaning | JSON key | Type | Unit | Name in `telemetry` | Observed |
| --- | --- | --- | --- | --- | --- |
| Machine temperature | `temperature_c` | number | °C | `temperature` | 58.19 to 97.98 |
| Vibration | `vibration_mm_s` | number | mm/s | `vibration` | 1.61 to 11.29 |
| Pressure | `pressure_bar` | number | bar | `pressure` | 4.71 to 9.3 |
| Rotational speed | `rotational_speed_rpm` | number | rpm | `rotational_speed` | 0 to 1479 |
| Electrical load of the motor | `motor_load_percent` | number | % | `electrical_load` | 0 to 98.55 |
| Oil level | `oil_level_percent` | number | % | `oil_level` | 20.06 to 84.0 |
| Supply voltage | `supply_voltage_v` | number | V | `voltage` | 209.42 to 231.95 |
| Current | `current_a` | number | A | `current` | 0 to 16.94 |
| Humidity | `humidity_percent` | number | % | `humidity` | 40.14 to 67.78 |
| Noise level | `noise_db` | number | dB | `noise_level` | 37.31 to 93.7 |
| Operating hours | `operating_hours` | number | h | `operating_hours` | 130.74 to 179.22 |
| Operating status | `running` | boolean | | `status`, "running" or "stopped" | true, false |

## Validation rules

A message is rejected and logged, without stopping the application, when:

- the topic is not one of the three machine topics
- the payload is not a JSON object or a field is missing
- `device_id` is not the machine of the topic
- `timestamp` is not ISO 8601 or has no time zone. Valid times are changed to UTC
- `sequence` is not an integer
- `synthetic` or `running` is not a boolean
- another telemetry value is not a normal number (text, null, NaN, Infinity)
