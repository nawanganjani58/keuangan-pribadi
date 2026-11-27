import certifi
import mysql.connector
import streamlit as st


def koneksi():
    """Koneksi ke TiDB Cloud. Data koneksi dibaca dari secrets.toml."""
    config = st.secrets["tidb"]

    db = mysql.connector.connect(
        host=config["host"],
        port=int(config["port"]),
        user=config["user"],
        password=config["password"],
        database=config["database"],
        ssl_ca=certifi.where(),
        ssl_verify_cert=True,
        ssl_verify_identity=True,
    )
    return db