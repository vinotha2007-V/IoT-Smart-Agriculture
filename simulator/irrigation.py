from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum

from .config import IrrigationSettings


class PumpMode(str, Enum):
    AUTOMATIC = "automatic"
    MANUAL = "manual"


class PumpState(str, Enum):
    ON = "ON"
    OFF = "OFF"


@dataclass(frozen=True)
class PumpDecision:
    state: PumpState
    mode: PumpMode
    reason: str
    timestamp: str

    def to_dict(self) -> dict[str, str]:
        return {
            "pump": self.state.value,
            "mode": self.mode.value,
            "reason": self.reason,
            "timestamp": self.timestamp,
        }


class IrrigationController:
    """Applies threshold, duration, and cooldown rules to a simulated pump."""

    def __init__(self, settings: IrrigationSettings) -> None:
        self._settings = settings
        self._mode = PumpMode.AUTOMATIC
        self._state = PumpState.OFF
        self._pump_started_at: datetime | None = None
        self._pump_stopped_at: datetime | None = None

    @property
    def state(self) -> PumpState:
        return self._state

    @property
    def mode(self) -> PumpMode:
        return self._mode

    def set_manual(self, state: PumpState, now: datetime) -> PumpDecision:
        self._mode = PumpMode.MANUAL
        self._set_state(state, now)
        return self._decision("manual command applied", now)

    def set_automatic(self, now: datetime) -> PumpDecision:
        self._mode = PumpMode.AUTOMATIC
        return self._decision("automatic mode enabled", now)

    def evaluate(self, soil_moisture_percent: float, now: datetime) -> PumpDecision:
        if self._state == PumpState.ON:
            if self._pump_started_at is None:
                raise RuntimeError("Pump is ON without a recorded start time")
            if (
                now - self._pump_started_at
            ).total_seconds() >= self._settings.maximum_pump_seconds:
                self._set_state(PumpState.OFF, now)
                return self._decision("maximum pump duration reached", now)

        if self._mode == PumpMode.MANUAL:
            return self._decision("manual mode active", now)

        if self._state == PumpState.ON:
            if soil_moisture_percent >= self._settings.stop_threshold_percent:
                self._set_state(PumpState.OFF, now)
                return self._decision("soil moisture target reached", now)
            return self._decision("soil moisture remains below target", now)

        if soil_moisture_percent >= self._settings.start_threshold_percent:
            return self._decision("soil moisture above start threshold", now)
        if (
            self._pump_stopped_at is not None
            and (now - self._pump_stopped_at).total_seconds()
            < self._settings.cooldown_seconds
        ):
            return self._decision("pump cooldown active", now)

        self._set_state(PumpState.ON, now)
        return self._decision("soil moisture below start threshold", now)

    def status(self, now: datetime) -> PumpDecision:
        return self._decision("current pump status", now)

    def _set_state(self, state: PumpState, now: datetime) -> None:
        if state == self._state:
            return
        if state == PumpState.ON:
            self._pump_started_at = now
        else:
            self._pump_stopped_at = now
            self._pump_started_at = None
        self._state = state

    def _decision(self, reason: str, now: datetime) -> PumpDecision:
        return PumpDecision(
            state=self._state,
            mode=self._mode,
            reason=reason,
            timestamp=_utc_timestamp(now),
        )


def _utc_timestamp(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat(timespec="milliseconds")
