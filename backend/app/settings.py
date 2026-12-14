import os
from dataclasses import dataclass
from datetime import time
from secrets import token_urlsafe


def enabled(name: str, default: str = "1") -> bool:
    return os.getenv(name, default).strip().lower() in {"1", "true", "yes"}


@dataclass(frozen=True)
class Settings:
    database_url: str
    seed_demo: bool
    sample_demo: bool
    secret: str
    automation_key: str
    seller_key_andina: str
    seller_key_istmo: str
    cutoff: time

    @classmethod
    def load(cls, database_url=None, seed_demo=None, sample_demo=None):
        demo = enabled("DEMO_SEED") if seed_demo is None else seed_demo
        sample = (seed_demo is None and enabled("DEMO_LOAD_SAMPLE")) if sample_demo is None else sample_demo
        cutoff = time.fromisoformat(os.getenv("WAREHOUSE_CUTOFF", "15:00"))
        if cutoff.tzinfo is not None:
            raise ValueError("WAREHOUSE_CUTOFF debe ser una hora local de Panamá.")
        return cls(
            database_url=database_url or os.getenv("DATABASE_URL", "sqlite:///./almacen-demo.db"),
            seed_demo=demo,
            sample_demo=demo and sample,
            secret=os.getenv("SESSION_SECRET") or token_urlsafe(32),
            automation_key=os.getenv("AUTOMATION_KEY", "demo-automatizacion-local" if demo else ""),
            seller_key_andina=os.getenv("SELLER_KEY_ANDINA", "demo-venta-andina-local"),
            seller_key_istmo=os.getenv("SELLER_KEY_ISTMO", "demo-venta-istmo-local"),
            cutoff=cutoff,
        )
