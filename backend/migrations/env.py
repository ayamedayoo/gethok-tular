from alembic import context
from sqlalchemy import engine_from_config, pool

from app.core import models  # noqa: F401  (mendaftarkan semua tabel)
from app.core.config import get_settings
from app.core.db import Base

config = context.config
config.set_main_option("sqlalchemy.url", get_settings().database_url)
target_metadata = Base.metadata

# tabel bawaan PostGIS/tiger tidak dikelola Alembic
_IGNORE = {"spatial_ref_sys"}


def include_object(obj, name, type_, reflected, compare_to):
    return not (type_ == "table" and (name in _IGNORE or (reflected and compare_to is None)))


def run_migrations_online() -> None:
    engine = engine_from_config(config.get_section(config.config_ini_section) or {}, prefix="sqlalchemy.",
                                poolclass=pool.NullPool)
    with engine.connect() as conn:
        context.configure(connection=conn, target_metadata=target_metadata, include_object=include_object)
        with context.begin_transaction():
            context.run_migrations()


run_migrations_online()
