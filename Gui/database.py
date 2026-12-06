import configparser
from pathlib import Path
import mysql.connector

def connect_db():
    config = configparser.ConfigParser(interpolation=None)
    config_path = Path(__file__).parent / "config.ini"

    if not config_path.is_file():
        raise FileNotFoundError(
            "Missing config.ini. Copy config.example.ini "
            "to config.ini and enter your database credentials."
        )

    config.read(config_path)

    if "mysql" not in config:
        raise ValueError("Missing [mysql] section in config.ini.")

    return mysql.connector.connect(
        host=config["mysql"]["host"],
        port=config.getint("mysql", "port"),
        user=config["mysql"]["user"],
        password=config["mysql"]["password"],
        database=config["mysql"]["database"],
        connection_timeout=10
    )