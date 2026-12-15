# IoT-Enabled Smart Agriculture Monitoring System

This project simulates agricultural sensors, publishes readings over MQTT,
automatically controls a simulated irrigation pump, and displays live and
historical data in Node-RED.

## Development stack

- Python: sensor simulation and irrigation controller
- Mosquitto: MQTT broker
- Node-RED: dashboard and historical charts
- MQTT: communication boundary between software components
- ESP32-ready interfaces: the same topics and payloads can later be used by firmware

## Local setup

1. Create an isolated Python environment:

   ```powershell
   py -3.13 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements-dev.txt
   ```

2. Install the Node-RED dashboard dependencies:

   ```powershell
   npm install --prefix node-red
   ```

3. Start the local MQTT broker. For the no-administrator development setup:

   ```powershell
   npm --prefix node-red run broker
   ```

   For Docker-enabled systems, Mosquitto can instead be started with:

   ```powershell
   docker compose up -d mosquitto
   ```

4. In a second terminal, start the simulator:

   ```powershell
   python -m simulator.app --config config/settings.example.json
   ```

5. In a third terminal, start Node-RED:

   ```powershell
   npm --prefix node-red start
   ```

6. Open `http://localhost:1880/dashboard`.

The Node-RED broker node uses `localhost:1883` for local development. To use
Docker Mosquitto, change the broker host in the Node-RED broker configuration to
`mosquitto`. The existing Mosquitto configuration remains available for Docker.

## MQTT topics

The complete contract is documented in [docs/architecture.md](docs/architecture.md).
Sensor data uses `agriculture/smart-farm/sensors/#`; pump state uses
`agriculture/smart-farm/pump/status`; and dashboard control commands use
`agriculture/smart-farm/pump/control`.

## Tests

```powershell
python -m pytest
```
