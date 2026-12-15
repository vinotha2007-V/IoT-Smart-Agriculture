from __future__ import annotations

import json

import paho.mqtt.client as mqtt

from simulator.config import Settings
from simulator.irrigation import PumpState
from simulator.mqtt_app import SmartAgricultureMqttApp


class PublishResult:
    rc = mqtt.MQTT_ERR_SUCCESS


class FakeMqttClient:
    def __init__(self) -> None:
        self.published: list[tuple[str, dict[str, object], bool]] = []

    def publish(
        self,
        topic: str,
        payload: str,
        qos: int,
        retain: bool,
    ) -> PublishResult:
        assert qos == 1
        self.published.append((topic, json.loads(payload), retain))
        return PublishResult()


def test_sensor_payloads_use_the_documented_topics() -> None:
    app = SmartAgricultureMqttApp(Settings.from_file())
    fake_client = FakeMqttClient()
    app._client = fake_client  # type: ignore[assignment]
    reading = {
        "soil_moisture_percent": 45.0,
        "temperature_celsius": 26.0,
        "humidity_percent": 60.0,
        "light_lux": 700.0,
        "timestamp": "2026-01-01T00:00:00.000+00:00",
    }

    app._publish_readings(reading)

    topics = [topic for topic, _payload, _retain in fake_client.published]
    assert topics == [
        "agriculture/smart-farm/sensors/soil-moisture",
        "agriculture/smart-farm/sensors/temperature",
        "agriculture/smart-farm/sensors/humidity",
        "agriculture/smart-farm/sensors/light",
        "agriculture/smart-farm/sensors/all",
    ]
    assert fake_client.published[-1][1] == reading


def test_manual_control_command_changes_pump_state() -> None:
    app = SmartAgricultureMqttApp(Settings.from_file())

    decision = app._apply_control_command(
        {"mode": "manual", "pump": "ON"}
    )

    assert decision.state == PumpState.ON
    assert decision.mode.value == "manual"
