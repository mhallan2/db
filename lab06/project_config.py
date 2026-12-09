from pathlib import Path

import yaml


class ProjectConfig:
    def __init__(self):
        path = Path(__file__).with_name("config.yaml")

        with path.open(encoding="utf-8") as source:
            data = yaml.safe_load(source) or {}

        required = ("dbname", "user", "password", "host")
        missing = [key for key in required if key not in data]

        if missing:
            raise ValueError(
                f"В config.yaml отсутствуют параметры: {', '.join(missing)}"
            )

        self.dbname = data["dbname"]
        self.user = data["user"]
        self.password = data["password"]
        self.host = data["host"]
        self.port = int(data.get("port", 5432))
        self.dbtableprefix = data.get("dbtableprefix", "")

        if self.dbtableprefix:
            raise ValueError(
                "Для точного соответствия с variant_07.sql - dbtableprefix должен быть пустым"
            )
