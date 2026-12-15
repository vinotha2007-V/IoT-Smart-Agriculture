from simulator.config import SensorSettings
from simulator.sensors import SensorSimulator


def test_sensor_simulator_is_repeatable_with_the_same_seed() -> None:
    first = SensorSimulator(SensorSettings())
    second = SensorSimulator(SensorSettings())

    first_reading = first.read()
    second_reading = second.read()

    assert first_reading == second_reading


def test_sensor_readings_remain_within_configured_ranges() -> None:
    settings = SensorSettings()
    simulator = SensorSimulator(settings)

    for _ in range(100):
        reading = simulator.read(pump_is_on=True)
        assert settings.soil_moisture.minimum <= reading.soil_moisture_percent
        assert reading.soil_moisture_percent <= settings.soil_moisture.maximum
        assert settings.temperature.minimum <= reading.temperature_celsius
        assert reading.temperature_celsius <= settings.temperature.maximum
        assert settings.humidity.minimum <= reading.humidity_percent
        assert reading.humidity_percent <= settings.humidity.maximum
        assert settings.light.minimum <= reading.light_lux
        assert reading.light_lux <= settings.light.maximum


def test_running_pump_increases_soil_moisture() -> None:
    settings = SensorSettings()
    pump_off = SensorSimulator(settings)
    pump_on = SensorSimulator(settings)

    off_reading = pump_off.read(pump_is_on=False)
    on_reading = pump_on.read(pump_is_on=True)

    assert on_reading.soil_moisture_percent > off_reading.soil_moisture_percent
