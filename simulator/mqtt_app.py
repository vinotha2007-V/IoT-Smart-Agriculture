from __future__ import annotations

from datetime import datetime, timezone
import json
import logging
from threading import Event
import time
from typing import Any

import paho.mqtt.client as mqtt

from .config import Settings
from .irrigation import IrrigationController, PumpState
from .sensors import SensorSimulator
from .topics import TopicSet


LOGGER = logging.getLogger(__name__)


class SmartAgricultureMqttApp:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._topics = TopicSet(settings.mqtt.topic_prefix)
        self._sensor_simulator = SensorSimulator(settings.sensor)
        self._irrigation_controller = IrrigationController(settings.irrigation)
        self._connected = Event()
        self._client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2,
            client_id=settings.mqtt.client_id,
            clean_session=True,
        )
        self._client.on_connect = self._on_connect
        self._client.on_disconnect = self._on_disconnect
        self._client.on_message = self._on_message

        if settings.mqtt.username is not None:
            self._client.username_pw_set(
                settings.mqtt.username,
                settings.mqtt.password,
            )

    def run(self) -> None:
        LOGGER.info(
            "Connecting to MQTT broker %s:%s",
            self._settings.mqtt.host,
            self._settings.mqtt.port,
        )
        self._client.connect(
            self._settings.mqtt.host,
            self._settings.mqtt.port,
            keepalive=60,
        )
        self._client.loop_start()

        if not self._connected.wait(timeout=10):
            self._client.loop_stop()
            raise TimeoutError("MQTT broker connection timed out")

        try:
            while True:
                now = datetime.now(timezone.utc)
                reading = self._sensor_simulator.read(
                    pump_is_on=self._irrigation_controller.state == PumpState.ON
                )
                decision = self._irrigation_controller.evaluate(
                    reading.soil_moisture_percent,
                    now,
                )
                self._publish_readings(reading.to_dict())
                self._publish_json(
                    self._topics.pump_status,
                    decision.to_dict(),
                    retain=True,
                )
                time.sleep(self._settings.sensor.update_interval_seconds)
        except KeyboardInterrupt:
            LOGGER.info("Stopping smart agriculture simulator")
        finally:
            self._client.loop_stop()
            self._client.disconnect()

    def _on_connect(
        self,
        _client: mqtt.Client,
        _userdata: Any,
        _flags: mqtt.ConnectFlags,
        reason_code: mqtt.ReasonCode,
        _properties: mqtt.Properties | None,
    ) -> None:
        if reason_code.is_failure:
            LOGGER.error("MQTT connection failed: %s", reason_code)
            return
        LOGGER.info("MQTT broker connected")
        result, _mid = self._client.subscribe(self._topics.pump_control, qos=1)
        if result != mqtt.MQTT_ERR_SUCCESS:
            raise RuntimeError(f"Could not subscribe to pump control: {result}")
        self._connected.set()
        self._publish_json(
            self._topics.pump_status,
            self._irrigation_controller.status(
                datetime.now(timezone.utc)
            ).to_dict(),
            retain=True,
        )

    def _on_disconnect(
        self,
        _client: mqtt.Client,
        _userdata: Any,
        disconnect_flags: mqtt.DisconnectFlags,
        reason_code: mqtt.ReasonCode,
        _properties: mqtt.Properties | None,
    ) -> None:
        self._connected.clear()
        if reason_code.is_failure:
            LOGGER.warning("MQTT broker disconnected unexpectedly: %s", reason_code)
        else:
            LOGGER.info("MQTT broker disconnected")

    def _on_message(
        self,
        _client: mqtt.Client,
        _userdata: Any,
        message: mqtt.MQTTMessage,
    ) -> None:
        try:
            command = json.loads(message.payload.decode("utf-8"))
            decision = self._apply_control_command(command)
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
            LOGGER.error("Rejected pump control command: %s", error)
            return

        self._publish_json(
            self._topics.pump_status,
            decision.to_dict(),
            retain=True,
        )

    def _apply_control_command(self, command: dict[str, Any]):
        if not isinstance(command, dict):
            raise ValueError("Pump control payload must be a JSON object")

        mode = command.get("mode")
        now = datetime.now(timezone.utc)
        if mode == "automatic":
            return self._irrigation_controller.set_automatic(now)
        if mode != "manual":
            raise ValueError("mode must be 'automatic' or 'manual'")

        requested_state = command.get("pump")
        if requested_state not in ("ON", "OFF"):
            raise ValueError("manual pump state must be 'ON' or 'OFF'")
        return self._irrigation_controller.set_manual(
            PumpState(requested_state),
            now,
        )

    def _publish_readings(self, reading: dict[str, float | str]) -> None:
        timestamp = reading["timestamp"]
        values = (
            (self._topics.soil_moisture, reading["soil_moisture_percent"], "%"),
            (self._topics.temperature, reading["temperature_celsius"], "C"),
            (self._topics.humidity, reading["humidity_percent"], "%"),
            (self._topics.light, reading["light_lux"], "lx"),
        )
        for topic, value, unit in values:
            self._publish_json(
                topic,
                {"value": value, "unit": unit, "timestamp": timestamp},
            )
        self._publish_json(self._topics.sensors_all, reading)

    def _publish_json(
        self,
        topic: str,
        payload: dict[str, Any],
        *,
        retain: bool = False,
    ) -> None:
        result = self._client.publish(
            topic,
            json.dumps(payload, separators=(",", ":")),
            qos=1,
            retain=retain,
        )
        if result.rc != mqtt.MQTT_ERR_SUCCESS:
            raise RuntimeError(f"MQTT publish failed for {topic}: {result.rc}")
