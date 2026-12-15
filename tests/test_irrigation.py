from datetime import datetime, timedelta, timezone

import pytest

from simulator.config import IrrigationSettings
from simulator.irrigation import IrrigationController, PumpState


START = datetime(2026, 1, 1, tzinfo=timezone.utc)


def test_pump_starts_below_start_threshold() -> None:
    controller = IrrigationController(IrrigationSettings())

    decision = controller.evaluate(34.0, START)

    assert decision.state == PumpState.ON
    assert decision.reason == "soil moisture below start threshold"


def test_pump_stops_at_stop_threshold() -> None:
    controller = IrrigationController(IrrigationSettings())
    controller.evaluate(34.0, START)

    decision = controller.evaluate(55.0, START + timedelta(seconds=30))

    assert decision.state == PumpState.OFF
    assert decision.reason == "soil moisture target reached"


def test_pump_cannot_restart_during_cooldown() -> None:
    settings = IrrigationSettings(cooldown_seconds=300)
    controller = IrrigationController(settings)
    controller.evaluate(34.0, START)
    controller.evaluate(55.0, START + timedelta(seconds=30))

    decision = controller.evaluate(34.0, START + timedelta(seconds=60))

    assert decision.state == PumpState.OFF
    assert decision.reason == "pump cooldown active"


def test_pump_restarts_after_cooldown() -> None:
    settings = IrrigationSettings(cooldown_seconds=300)
    controller = IrrigationController(settings)
    controller.evaluate(34.0, START)
    controller.evaluate(55.0, START + timedelta(seconds=30))

    decision = controller.evaluate(34.0, START + timedelta(seconds=330))

    assert decision.state == PumpState.ON


def test_pump_forces_off_at_maximum_duration() -> None:
    settings = IrrigationSettings(maximum_pump_seconds=60)
    controller = IrrigationController(settings)
    controller.evaluate(34.0, START)

    decision = controller.evaluate(40.0, START + timedelta(seconds=60))

    assert decision.state == PumpState.OFF
    assert decision.reason == "maximum pump duration reached"


def test_manual_mode_ignores_automatic_thresholds() -> None:
    controller = IrrigationController(IrrigationSettings())

    controller.set_manual(PumpState.ON, START)
    decision = controller.evaluate(90.0, START + timedelta(seconds=30))

    assert decision.state == PumpState.ON
    assert decision.mode.value == "manual"
    assert decision.reason == "manual mode active"


def test_manual_pump_still_obeys_maximum_runtime() -> None:
    settings = IrrigationSettings(maximum_pump_seconds=60)
    controller = IrrigationController(settings)
    controller.set_manual(PumpState.ON, START)

    decision = controller.evaluate(90.0, START + timedelta(seconds=60))

    assert decision.state == PumpState.OFF
    assert decision.reason == "maximum pump duration reached"


def test_automatic_mode_restores_threshold_control() -> None:
    controller = IrrigationController(IrrigationSettings())
    controller.set_manual(PumpState.ON, START)

    controller.set_automatic(START + timedelta(seconds=30))
    decision = controller.evaluate(90.0, START + timedelta(seconds=31))

    assert decision.state == PumpState.OFF
    assert decision.mode.value == "automatic"


def test_invalid_threshold_configuration_is_rejected() -> None:
    with pytest.raises(ValueError):
        IrrigationSettings(
            start_threshold_percent=60,
            stop_threshold_percent=50,
        )
