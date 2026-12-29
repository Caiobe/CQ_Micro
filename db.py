import os

import pandas as pd
import streamlit as st
from sqlalchemy import (
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    create_engine,
    inspect,
    text,
)
from streamlit.errors import StreamlitSecretNotFoundError

metadata = MetaData()

Table(
    "seed_lots",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("codigo", String, unique=True, nullable=False),
    Column("microrganismo", String, nullable=False),
    Column("cepa_original", String),
    Column("passagens_certificado", Integer, server_default=text("0")),
    Column("data_recebimento", Date),
    Column("validade", Date),
    Column("status", String, server_default=text("'Ativo'")),
    Column("data_descarte", Date),
    Column("motivo_descarte", Text),
)

Table(
    "linhagens_f1",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("seed_lot_id", Integer, ForeignKey("seed_lots.id"), nullable=False),
    Column("data_preparo", Date, nullable=False),
    Column("passagem_calculada", Integer, nullable=False),
    Column("validade", Date, nullable=False),
    Column("status", String, server_default=text("'Ativa'")),
    Column("data_descarte", Date),
    Column("motivo_descarte", Text),
    Column("codigo", String),
)

Table(
    "culturas_trabalho_f2",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("linhagem_f1_id", Integer, ForeignKey("linhagens_f1.id"), nullable=False),
    Column("data_preparo", Date, nullable=False),
    Column("passagem_calculada", Integer, nullable=False),
    Column("validade", Date, nullable=False),
    Column("status", String, server_default=text("'Ativa'")),
    Column("data_descarte", Date),
    Column("motivo_descarte", Text),
    Column("codigo", String),
)

Table(
    "controles",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("cultura_f2_id", Integer, ForeignKey("culturas_trabalho_f2.id"), nullable=False),
    Column("data_hora", DateTime, nullable=False),
    Column("parametro", String, nullable=False),
    Column("resultado", String, nullable=False),
    Column("responsavel", String),
    Column("lote_meio", String),
    Column("observacao", Text),
)

Table(
    "alertas",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("tipo", String, nullable=False),
    Column("referencia_id", Integer, nullable=False),
    Column("mensagem", Text, nullable=False),
    Column("data_geracao", DateTime, server_default=text("CURRENT_TIMESTAMP")),
    Column("status", String, server_default=text("'PENDENTE'")),
    Column("resolvido_por", String),
    Column("data_resolucao", DateTime),
)

_LEGACY_COLUMNS = {
    "seed_lots": {
        "data_descarte": "DATE",
        "motivo_descarte": "TEXT",
    },
    "linhagens_f1": {
        "data_descarte": "DATE",
        "motivo_descarte": "TEXT",
        "codigo": "VARCHAR",
    },
    "culturas_trabalho_f2": {
        "data_descarte": "DATE",
        "motivo_descarte": "TEXT",
        "codigo": "VARCHAR",
    },
}


def _database_url():
    url = os.environ.get("DATABASE_URL")
    if not url:
        try:
            url = st.secrets.get("DATABASE_URL")
        except StreamlitSecretNotFoundError:
            url = None
    if not url:
        return "sqlite:///lab_micro.db"
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+psycopg://", 1)
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


@st.cache_resource
def get_engine():
    url = _database_url()
    connect_args = {"check_same_thread": False} if url.startswith("sqlite:") else {}
    return create_engine(url, connect_args=connect_args, pool_pre_ping=True)


def get_conn():
    return get_engine().connect()


def read_sql(query, conn, params=None):
    return pd.read_sql_query(text(query), conn, params=params)


@st.cache_resource
def initialize_database():
    engine = get_engine()
    metadata.create_all(engine)

    inspector = inspect(engine)
    with engine.begin() as conn:
        for table, columns in _LEGACY_COLUMNS.items():
            existing = {column["name"] for column in inspector.get_columns(table)}
            for column, sql_type in columns.items():
                if column not in existing:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {sql_type}"))
