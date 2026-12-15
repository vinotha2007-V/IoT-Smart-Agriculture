from __future__ import annotations

import argparse
from pathlib import Path
import logging

from .config import Settings
from .mqtt_app import SmartAgricultureMqttApp


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the IoT smart agriculture sensor simulation"
    )
    parser.add_argument(
        "--config",
        type=Path,
        help="Optional JSON configuration file",
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    settings = Settings.from_file(args.config)
    SmartAgricultureMqttApp(settings).run()


if __name__ == "__main__":
    main()
