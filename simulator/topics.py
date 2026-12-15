from dataclasses import dataclass


@dataclass(frozen=True)
class TopicSet:
    prefix: str

    @property
    def sensors_all(self) -> str:
        return f"{self.prefix}/sensors/all"

    @property
    def soil_moisture(self) -> str:
        return f"{self.prefix}/sensors/soil-moisture"

    @property
    def temperature(self) -> str:
        return f"{self.prefix}/sensors/temperature"

    @property
    def humidity(self) -> str:
        return f"{self.prefix}/sensors/humidity"

    @property
    def light(self) -> str:
        return f"{self.prefix}/sensors/light"

    @property
    def pump_status(self) -> str:
        return f"{self.prefix}/pump/status"

    @property
    def pump_control(self) -> str:
        return f"{self.prefix}/pump/control"

