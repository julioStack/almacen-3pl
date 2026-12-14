from contextlib import contextmanager, nullcontext
from threading import RLock

from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from .models import Base


class Database:
    def __init__(self, url: str):
        parsed = make_url(url)
        self.is_sqlite = parsed.get_backend_name() == "sqlite"
        self.shared_memory_lock = None
        options = {"pool_pre_ping": True}
        if self.is_sqlite:
            options["connect_args"] = {"check_same_thread": False, "timeout": 15}
            if not parsed.database or parsed.database == ":memory:":
                options["poolclass"] = StaticPool
                self.shared_memory_lock = RLock()
        self.engine = create_engine(url, **options)
        if self.is_sqlite:
            event.listen(self.engine, "connect", self._configure_sqlite)

    @staticmethod
    def _configure_sqlite(connection, _):
        cursor = connection.cursor()
        try:
            cursor.execute("PRAGMA foreign_keys = ON")
            cursor.execute("PRAGMA journal_mode = WAL")
        finally:
            cursor.close()

    def initialize(self):
        Base.metadata.create_all(self.engine)

    @contextmanager
    def read(self):
        with (self.shared_memory_lock or nullcontext()), Session(self.engine) as session:
            if self.is_sqlite:
                session.execute(text("BEGIN"))
            else:
                session.connection(execution_options={"isolation_level": "REPEATABLE READ"})
            yield session

    @contextmanager
    def write(self):
        with (self.shared_memory_lock or nullcontext()), Session(self.engine) as session, session.begin():
            # Una bodega piloto serializa las operaciones que modifican existencias,
            # citas o cargos. El bloqueo se libera con el commit o el rollback.
            if self.is_sqlite:
                session.execute(text("BEGIN IMMEDIATE"))
            else:
                session.execute(text("SELECT pg_advisory_xact_lock(324376522)"))
            yield session
