from __future__ import annotations

from typing import Mapping

import pandas as pd


def load_frames(frames: Mapping[str, pd.DataFrame], database_url: str, schema: str = "public") -> None:
    try:
        from sqlalchemy import create_engine
    except ImportError as exc:
        raise RuntimeError("SQLAlchemy is required for database loading. Install requirements.txt.") from exc
    engine = create_engine(database_url)
    with engine.begin() as connection:
        for name, frame in frames.items():
            frame.to_sql(name, connection, schema=schema, if_exists="replace", index=False, chunksize=10_000, method="multi")

