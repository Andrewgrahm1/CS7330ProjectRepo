
import mysql.connector
import configparser
from pathlib import Path


def connect_db():

    config = configparser.ConfigParser()

    config_path = Path(__file__).parent / "config.ini"
    config.read(config_path)

    connection = mysql.connector.connect(
        host=config["mysql"]["host"],
        port=config.getint("mysql", "port"),
        user=config["mysql"]["user"],
        password=config["mysql"]["password"],
        database=config["mysql"]["database"]
    )

    return connection
