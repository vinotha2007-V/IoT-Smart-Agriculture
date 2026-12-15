from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import random

from .config import SensorRange, SensorSettings


@dataclass(frozen=True)
class SensorReading:
    soil_moisture_percent: float
    temperature_celsius: float
    humidity_percent: float
    light_lux: float
    timestamp: str

    def to_dict(self) -> dict[str, float | str]:
        return {
            "soil_moisture_percent": self.soil_moisture_percent,
            "temperature_celsius": self.temperature_celsius,
            "humidity_percent": self.humidity_percent,
            "light_lux": self.light_lux,
            "timestamp": self.timestamp,
        }


class SensorSimulator:
    """Produces bounded, repeatable readings that change gradually over time."""

    def __init__(
        self,
        settings: SensorSettings,
        *,
        soil_drain_per_sample: float = 0.25,
        pump_moisture_gain_per_sample: float = 4.0,
    ) -> None:
        self._settings = settings
        self._random = random.Random(settings.seed)
        self._soil_drain_per_sample = soil_drain_per_sample
        self._pump_moisture_gain_per_sample = pump_moisture_gain_per_sample
        self._values = {
            "soil_moisture": settings.soil_moisture.initial,
            "temperature": settings.temperature.initial,
            "humidity": settings.humidity.initial,
            "light": settings.light.initial,
        }

    def read(self, *, pump_is_on: bool = False) -> SensorReading:
        soil_delta = (
            self._pump_moisture_gain_per_sample
            if pump_is_on
            else -self._soil_drain_per_sample
        )
        self._values["soil_moisture"] = self._next_value(
            "soil_moisture",
            self._settings.soil_moisture,
            soil_delta,
        )
        self._values["temperature"] = self._next_value(
            "temperature",
            self._settings.temperature,
        )
        self._values["humidity"] = self._next_value(
            "humidity",
            self._settings.humidity,
        )
        self._values["light"] = self._next_value(
            "light",
            self._settings.light,
        )

        return SensorReading(
            soil_moisture_percent=round(self._values["soil_moisture"], 2),
            temperature_celsius=round(self._values["temperature"], 2),
            humidity_percent=round(self._values["humidity"], 2),
            light_lux=round(self._values["light"], 2),
            timestamp=datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
        )

    def _next_value(
        self,
        name: str,
        sensor_range: SensorRange,
        trend: float = 0.0,
    ) -> float:
        noise = self._random.uniform(
            -sensor_range.change_limit,
            sensor_range.change_limit,
        )
        next_value = self._values[name] + trend + noise
        return min(sensor_range.maximum, max(sensor_range.minimum, next_value))
