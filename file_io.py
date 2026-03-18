"""
file_io.py — Utilidades de lectura/escritura de archivos.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd


def read_csv(path: Path, **kwargs: object) -> pd.DataFrame:
    """Lee un CSV desde disco y devuelve un DataFrame."""
    return pd.read_csv(path, **kwargs)


def write_csv(df: pd.DataFrame, path: Path, index: bool = False) -> None:
    """Guarda un DataFrame como CSV en disco."""
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=index)
