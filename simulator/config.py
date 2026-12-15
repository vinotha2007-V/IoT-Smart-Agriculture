from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any
import json
import os


@dataclass(frozen=True)
class MqttSettings:
    host: str = "localhost"
    port: int = 1883
    username: str | None = None
    password: str | None = None
    client_id: str = "smart-agriculture-simulator"
    topic_prefix: str = "agriculture/smart-farm"


@dataclass(frozen=True)
class SensorRange:
    initial: float
    minimum: float
    maximum: float
    change_limit: float


@dataclass(frozen=True)
class SensorSettings:
    update_interval_seconds: float = 5.0
    seed: int = 42
    soil_moisture: SensorRange = SensorRange(48.0, 20.0, 80.0, 2.5)
    temperature: SensorRange = SensorRange(27.0, 15.0, 40.0, 0.8)
    humidity: SensorRange = SensorRange(62.0, 30.0, 95.0, 1.5)
    light: SensorRange = SensorRange(650.0, 0.0, 1200.0, 80.0)


@dataclass(frozen=True)
class IrrigationSettings:
    start_threshold_percent: float = 35.0
    stop_threshold_percent: float = 55.0
    maximum_pump_seconds: float = 600.0
    cooldown_seconds: float = 300.0

    def __post_init__(self) -> None:
        if self.start_threshold_percent >= self.stop_threshold_percent:
            raise ValueError("Irrigation start threshold must be below its stop threshold")
        if self.maximum_pump_seconds <= 0:
            raise ValueError("Maximum pump duration must be greater than zero")
        if self.cooldown_seconds < 0:
            raise ValueError("Pump cooldown cannot be negative")


@dataclass(frozen=True)
class Settings:
    mqtt: MqttSettings
    sensor: SensorSettings
    irrigation: IrrigationSettings

    @classmethod
    def from_file(cls, path: Path | None = None) -> "Settings":
        data: dict[str, Any] = {}
        if path is not None:
            with path.open(encoding="utf-8") as config_file:
                data = json.load(config_file)

        mqtt_data = data.get("mqtt", {})
        sensor_data = data.get("sensor", {})
        irrigation_data = data.get("irrigation", {})

        mqtt = MqttSettings(
            host=os.getenv("MQTT_HOST", mqtt_data.get("host", "localhost")),
            port=int(os.getenv("MQTT_PORT", mqtt_data.get("port", 1883))),
            username=os.getenv("MQTT_USERNAME", mqtt_data.get("username")),
            password=os.getenv("MQTT_PASSWORD", mqtt_data.get("password")),
            client_id=os.getenv(
                "MQTT_CLIENT_ID",
                mqtt_data.get("client_id", "smart-agriculture-simulator"),
            ),
            topic_prefix=os.getenv(
                "MQTT_TOPIC_PREFIX",
                mqtt_data.get("topic_prefix", "agriculture/smart-farm"),
            ),
        )

        sensor = SensorSettings(
            update_interval_seconds=float(
                os.getenv(
                    "SENSOR_UPDATE_INTERVAL_SECONDS",
                    sensor_data.get("update_interval_seconds", 5.0),
                )
            ),
            seed=int(os.getenv("SENSOR_SEED", sensor_data.get("seed", 42))),
            soil_moisture=_sensor_range(sensor_data, "soil_moisture"),
            temperature=_sensor_range(sensor_data, "temperature"),
            humidity=_sensor_range(sensor_data, "humidity"),
            light=_sensor_range(sensor_data, "light"),
        )

        irrigation = IrrigationSettings(
            start_threshold_percent=float(
                os.getenv(
                    "IRRIGATION_START_THRESHOLD_PERCENT",
                    irrigation_data.get("start_threshold_percent", 35.0),
                )
            ),
            stop_threshold_percent=float(
                os.getenv(
                    "IRRIGATION_STOP_THRESHOLD_PERCENT",
                    irrigation_data.get("stop_threshold_percent", 55.0),
                )
            ),
            maximum_pump_seconds=float(
                os.getenv(
                    "IRRIGATION_MAXIMUM_PUMP_SECONDS",
                    irrigation_data.get("maximum_pump_seconds", 600.0),
                )
            ),
            cooldown_seconds=float(
                os.getenv(
                    "IRRIGATION_COOLDOWN_SECONDS",
                    irrigation_data.get("cooldown_seconds", 300.0),
                )
            ),
        )

        cls.validate(mqtt, sensor, irrigation)
        return cls(mqtt=mqtt, sensor=sensor, irrigation=irrigation)

    @staticmethod
    def validate(
        mqtt: MqttSettings,
        sensor: SensorSettings,
        irrigation: IrrigationSettings,
    ) -> None:
        if mqtt.port < 1 or mqtt.port > 65535:
            raise ValueError("MQTT port must be between 1 and 65535")
        if sensor.update_interval_seconds <= 0:
            raise ValueError("Sensor update interval must be greater than zero")
        for name, sensor_range in (
            ("soil moisture", sensor.soil_moisture),
            ("temperature", sensor.temperature),
            ("humidity", sensor.humidity),
            ("light", sensor.light),
        ):
            if sensor_range.minimum > sensor_range.maximum:
                raise ValueError(f"{name} minimum cannot exceed its maximum")
            if not sensor_range.minimum <= sensor_range.initial <= sensor_range.maximum:
                raise ValueError(f"{name} initial value must be within its range")
            if sensor_range.change_limit < 0:
                raise ValueError(f"{name} change limit cannot be negative")
        if irrigation.start_threshold_percent >= irrigation.stop_threshold_percent:
            raise ValueError("Irrigation start threshold must be below its stop threshold")
        if irrigation.maximum_pump_seconds <= 0:
            raise ValueError("Maximum pump duration must be greater than zero")
        if irrigation.cooldown_seconds < 0:
            raise ValueError("Pump cooldown cannot be negative")


def _sensor_range(data: dict[str, Any], name: str) -> SensorRange:
    values = data.get(name, {})
    defaults = SensorSettings.__dataclass_fields__[name].default
    return SensorRange(
        initial=float(values.get("initial", defaults.initial)),
        minimum=float(values.get("minimum", defaults.minimum)),
        maximum=float(values.get("maximum", defaults.maximum)),
        change_limit=float(values.get("change_limit", defaults.change_limit)),
    )
