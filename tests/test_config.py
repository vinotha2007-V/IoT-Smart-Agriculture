from pathlib import Path

import pytest

from simulator.config import Settings


def test_example_configuration_loads() -> None:
    settings = Settings.from_file(
        Path(__file__).parents[1] / "config" / "settings.example.json"
    )

    assert settings.mqtt.port == 1883
    assert settings.sensor.update_interval_seconds == 5
    assert settings.irrigation.start_threshold_percent == 35


def test_invalid_mqtt_port_is_rejected(tmp_path: Path) -> None:
    config_path = tmp_path / "settings.json"
    config_path.write_text(
        '{"mqtt": {"port": 70000}, "sensor": {}, "irrigation": {}}',
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="MQTT port"):
        Settings.from_file(config_path)
