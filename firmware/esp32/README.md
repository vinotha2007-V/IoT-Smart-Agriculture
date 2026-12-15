# ESP32 integration boundary

The ESP32 firmware is intentionally separate from the Python simulator. Future
firmware should implement the same MQTT topics and payload fields documented in
`mqtt_contract.json`, but should not import or depend on Python simulation code.

## Recommended hardware phases

1. Add one soil moisture sensor and publish its reading.
2. Add temperature, humidity, and light sensors.
3. Subscribe to the pump control topic and drive a relay through an isolated
   circuit.
4. Move irrigation decisions into firmware or keep them in a trusted backend,
   depending on the final reliability requirements.
5. Add Wi-Fi reconnect handling, MQTT retained status, watchdog behavior, and
   sensor calibration.

## Firmware responsibilities

- Connect to Wi-Fi and Mosquitto.
- Publish sensor readings with timestamps from a real-time clock or broker time.
- Subscribe to `agriculture/smart-farm/pump/control`.
- Publish pump status after every accepted control change.
- Enforce a maximum pump runtime and safe relay-off behavior on startup.
- Validate sensor ranges before publishing.

The software simulator should remain available for dashboard and logic testing
after hardware is added.
