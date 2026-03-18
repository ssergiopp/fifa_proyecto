"""
cleaning.py — Funciones puras de limpieza para el dataset FIFA.
Cada función recibe un DataFrame y devuelve uno nuevo (sin mutar el original).
El decorador @log_step registra entrada/salida de cada paso.
"""

from __future__ import annotations

import re
from functools import wraps
from typing import Callable

import pandas as pd


# ─────────────────────────────────────────────
# Decorador personalizado: log_step
# ─────────────────────────────────────────────
def log_step(func: Callable[..., pd.DataFrame]) -> Callable[..., pd.DataFrame]:
    """Registra filas antes/después de cada paso del pipeline."""

    @wraps(func)
    def wrapper(df: pd.DataFrame, *args: object, **kwargs: object) -> pd.DataFrame:
        rows_before = len(df)
        print(f"[pipeline] ▶ {func.__name__} — filas entrada: {rows_before}")
        result = func(df, *args, **kwargs)
        rows_after = len(result)
        diff = rows_before - rows_after
        suffix = f"  ({diff} eliminadas)" if diff else ""
        print(f"[pipeline] ✔ {func.__name__} — filas salida: {rows_after}{suffix}")
        return result

    return wrapper


# ─────────────────────────────────────────────
# 1. Normalizar nombres de columnas
# ─────────────────────────────────────────────
@log_step
def normalize_column_names(df: pd.DataFrame) -> pd.DataFrame:
    """snake_case, sin espacios ni caracteres especiales."""
    df = df.copy()
    df.columns = (
        df.columns
        .str.strip()
        .str.lower()
        .str.replace(r"\s+", "_", regex=True)
        .str.replace(r"[^\w]", "", regex=True)
    )
    return df


# ─────────────────────────────────────────────
# 2. Strip strings
# ─────────────────────────────────────────────
@log_step
def strip_strings(df: pd.DataFrame) -> pd.DataFrame:
    """Elimina espacios al inicio/fin en columnas de texto."""
    df = df.copy()
    for col in df.select_dtypes(include="object").columns:
        df[col] = df[col].apply(lambda x: x.strip() if isinstance(x, str) else x)
    return df


# ─────────────────────────────────────────────
# 3. Eliminar duplicados
# ─────────────────────────────────────────────
@log_step
def remove_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    """Elimina filas duplicadas. Usa 'name' como clave si existe."""
    if "name" in df.columns:
        return df.drop_duplicates(subset="name").reset_index(drop=True)
    return df.drop_duplicates().reset_index(drop=True)


# ─────────────────────────────────────────────
# 4. Eliminar filas completamente vacías
# ─────────────────────────────────────────────
@log_step
def drop_empty_rows(df: pd.DataFrame) -> pd.DataFrame:
    """Elimina filas donde TODOS los valores son NaN."""
    return df.dropna(how="all").reset_index(drop=True)


# ─────────────────────────────────────────────
# 5. Convertir columnas monetarias FIFA
#    Ej: "€100M" → 100_000_000  |  "€750K" → 750_000
# ─────────────────────────────────────────────
def _parse_money(value: object) -> float | None:
    if pd.isna(value):
        return None
    text = str(value).replace("€", "").replace(",", "").strip()
    try:
        if text.endswith("M"):
            return float(text[:-1]) * 1_000_000
        if text.endswith("K"):
            return float(text[:-1]) * 1_000
        return float(text)
    except ValueError:
        return None


@log_step
def parse_monetary_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Convierte value, wage y release_clause de texto a float (euros)."""
    df = df.copy()
    for col in ("value", "wage", "release_clause"):
        if col in df.columns:
            df[col] = df[col].apply(_parse_money)
    return df


# ─────────────────────────────────────────────
# 6. Filtrar rangos lógicos FIFA
# ─────────────────────────────────────────────
@log_step
def filter_logical_ranges(df: pd.DataFrame) -> pd.DataFrame:
    """
    Elimina filas con valores fuera de rango lógico:
      - age: 15–50
      - overall / potential: 1–99
      - value / wage: ≥ 0
    """
    df = df.copy()

    if "age" in df.columns:
        df = df[df["age"].between(15, 50) | df["age"].isna()]

    for col in ("overall", "potential"):
        if col in df.columns:
            df = df[df[col].between(1, 99) | df[col].isna()]

    for col in ("value", "wage"):
        if col in df.columns:
            df = df[(df[col] >= 0) | df[col].isna()]

    return df.reset_index(drop=True)


# ─────────────────────────────────────────────
# 7. Limpiar columna de posición preferida
# ─────────────────────────────────────────────
@log_step
def clean_preferred_foot(df: pd.DataFrame) -> pd.DataFrame:
    """Estandariza 'preferred_foot' a 'Left' / 'Right' / NaN."""
    if "preferred_foot" not in df.columns:
        return df
    df = df.copy()
    df["preferred_foot"] = (
        df["preferred_foot"]
        .str.strip()
        .str.capitalize()
        .where(df["preferred_foot"].str.strip().str.capitalize().isin(["Left", "Right"]))
    )
    return df


# ─────────────────────────────────────────────
# 8. Crear columna categoría de rendimiento
# ─────────────────────────────────────────────
@log_step
def create_performance_tier(df: pd.DataFrame) -> pd.DataFrame:
    col = "overall_rating" if "overall_rating" in df.columns else "overall"
    if col not in df.columns:
        return df
    df = df.copy()

    def _tier(overall: object) -> str | None:
        if pd.isna(overall):
            return None
        val = int(overall)
        if val >= 85:
            return "World Class"
        if val >= 75:
            return "Elite"
        if val >= 65:
            return "Professional"
        return "Amateur"

    df["performance_tier"] = df[col].apply(_tier)
    return df

# ─────────────────────────────────────────────
# 9. Pipeline completo
# ─────────────────────────────────────────────
def run_pipeline(df: pd.DataFrame) -> pd.DataFrame:
    """Ejecuta todos los pasos de limpieza en orden."""
    df = normalize_column_names(df)
    df = strip_strings(df)
    df = remove_duplicates(df)
    df = drop_empty_rows(df)
    df = parse_monetary_columns(df)
    df = filter_logical_ranges(df)
    df = clean_preferred_foot(df)
    df = create_performance_tier(df)
    return df
