import os

from alembic import context

from cronwitness.store.database import METADATA, database_engine, database_url

dsn = os.environ["CRONWITNESS_STORE_DSN"]

if context.is_offline_mode():
    context.configure(url=database_url(dsn), target_metadata=METADATA, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = database_engine(dsn)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=METADATA)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()
