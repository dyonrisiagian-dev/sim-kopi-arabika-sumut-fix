"""Koneksi dan pembacaan data PostgreSQL/Neon untuk SIPABAMA-SUMUT."""
from __future__ import annotations

import os
from typing import Optional

import pandas as pd
import streamlit as st
from sqlalchemy import MetaData, Table, create_engine, inspect, select
from sqlalchemy.engine import Engine, make_url


@st.cache_resource(show_spinner=False)
def get_engine(database_url: str) -> Engine:
    """Buat engine SQLAlchemy. URL tidak disimpan ke source code."""
    url = make_url(database_url)
    if url.drivername == "postgres":
        url = url.set(drivername="postgresql+psycopg2")
    elif url.drivername == "postgresql":
        url = url.set(drivername="postgresql+psycopg2")

    # Neon mewajibkan koneksi SSL. Jangan menimpa pengaturan sslmode yang sudah ada.
    query = dict(url.query)
    query.setdefault("sslmode", "require")
    url = url.set(query=query)
    return create_engine(url, pool_pre_ping=True, pool_recycle=300)


def get_database_url() -> Optional[str]:
    """Membaca URL dari Streamlit Secrets atau environment variable."""
    for key in ("NEON_DATABASE_URL", "DATABASE_URL"):
        value = os.getenv(key)
        if value:
            return value.strip()
        try:
            value = st.secrets.get(key)
            if value:
                return str(value).strip()
        except Exception:
            pass

    # Bentuk alternatif: [neon] connection_string = "..."
    try:
        neon = st.secrets.get("neon", {})
        if isinstance(neon, dict):
            value = neon.get("connection_string") or neon.get("url")
            if value:
                return str(value).strip()
    except Exception:
        pass
    return None


def list_public_tables(engine: Engine) -> list[str]:
    """Daftar tabel dan view pada schema public."""
    inspector = inspect(engine)
    tables = inspector.get_table_names(schema="public")
    views = inspector.get_view_names(schema="public")
    return sorted(set(tables + views))


def get_table_columns(engine: Engine, table_name: str) -> list[str]:
    inspector = inspect(engine)
    return [col["name"] for col in inspector.get_columns(table_name, schema="public")]


def load_public_table(engine: Engine, table_name: str, limit: int = 250_000) -> pd.DataFrame:
    """Baca satu tabel public menggunakan identifier yang di-quote SQLAlchemy."""
    metadata = MetaData()
    table = Table(table_name, metadata, schema="public", autoload_with=engine)
    statement = select(table).limit(limit)
    with engine.connect() as connection:
        return pd.read_sql(statement, connection)


def run_readonly_query(engine: Engine, query: str, limit: int = 250_000) -> pd.DataFrame:
    """Jalankan query baca-saja. Query harus diawali SELECT atau WITH."""
    from sqlalchemy import text

    cleaned = query.strip().rstrip(";").strip()
    lowered = cleaned.lower()
    if not (lowered.startswith("select") or lowered.startswith("with")):
        raise ValueError("Query khusus hanya boleh diawali SELECT atau WITH.")
    if ";" in cleaned:
        raise ValueError("Masukkan satu query saja; beberapa perintah SQL tidak diizinkan.")
    if not __import__("re").search(r"\blimit\s+\d+\b", cleaned, flags=__import__("re").IGNORECASE):
        cleaned = f"{cleaned} LIMIT {int(limit)}"
    with engine.connect() as connection:
        # PostgreSQL menolak perubahan data pada transaksi read-only.
        connection.exec_driver_sql("SET TRANSACTION READ ONLY")
        return pd.read_sql_query(text(cleaned), connection).head(limit)
