# Architecture

The system uses MQTT as a simple boundary between sensor producers, control logic,
and presentation. This means the simulator and future ESP32 firmware can publish
the same message format without changing the dashboard.

```text
Sensor source                  MQTT broker                 Dashboard
Python simulator ───────────> Mosquitto <─────────────── Node-RED
       │                           │                          │
       │                           └── pump/control <────────┘
       └── irrigation controller ─┘

Future ESP32 firmware replaces only the sensor source and uses the same topics.
```

## MQTT contract

| Topic | Direction | Payload |
|---|---|---|
| `agriculture/smart-farm/sensors/all` | Simulator -> broker | All readings and timestamp |
| `.../sensors/soil-moisture` | Simulator -> broker | Soil moisture percent |
| `.../sensors/temperature` | Simulator -> broker | Temperature in Celsius |
| `.../sensors/humidity` | Simulator -> broker | Relative humidity percent |
| `.../sensors/light` | Simulator -> broker | Light in lux |
| `.../pump/status` | Controller -> broker | Pump state, mode, reason, timestamp |
| `.../pump/control` | Dashboard -> controller | Desired mode and optional pump state |

The broker is intentionally not responsible for irrigation decisions. The Python
controller owns those decisions during simulation; the ESP32 firmware will own
them when hardware is added.

## Safety boundaries

- A pump starts only below the configured start threshold.
- A pump stops at or above the configured stop threshold.
- The pump is forced off after a maximum run duration.
- A cooldown prevents immediate restart after a safety shutdown.
- Manual control is explicit and is reported in the pump status payload.

