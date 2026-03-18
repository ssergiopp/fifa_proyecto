"""
api.py — FastAPI para el proyecto FIFA.
Endpoints:
  GET  /            → health check
  GET  /procesar    → limpia el CSV fijo en disco
  POST /upload      → recibe cualquier CSV, devuelve estadísticas
  POST /clean       → recibe CSV, aplica pipeline, devuelve CSV limpio + stats
  POST /validar     → valida lista de jugadores con Pydantic
  POST /correlacion → matriz de correlación de columnas numéricas
  POST /outliers    → detección de outliers por IQR
  POST /datos       → valores crudos para gráficas interactivas
"""

from __future__ import annotations

import base64
import io
from pathlib import Path
from typing import List

import pandas as pd
from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from cleaning import run_pipeline
from file_io import read_csv, write_csv
from schemas import InputPlayerSchema, OutputPlayerSchema

app = FastAPI(
    title="FIFA Data Pipeline API",
    description="API de limpieza y análisis del dataset FIFA",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─────────────────────────────────────────────
# Rutas del proyecto
# ─────────────────────────────────────────────
BASE_PATH   = Path(__file__).resolve().parent
DATA_PATH   = BASE_PATH / "data"
INPUT_FILE  = DATA_PATH / "fifa_players.csv"
OUTPUT_FILE = DATA_PATH / "fifa_players_clean.csv"


# ─────────────────────────────────────────────
# Helper interno: limpiar df genérico (rápido)
# ─────────────────────────────────────────────
def _quick_clean(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = (
        df.columns
        .str.strip().str.lower()
        .str.replace(r"\s+", "_", regex=True)
        .str.replace(r"[^\w]", "", regex=True)
    )
    for col in df.select_dtypes(include="object").columns:
        df[col] = df[col].str.strip()
    return df.dropna().drop_duplicates().reset_index(drop=True)


# ═════════════════════════════════════════════
# GET /
# ═════════════════════════════════════════════
@app.get("/", tags=["Status"])
def home() -> dict:
    return {"mensaje": "FIFA Pipeline API funcionando correctamente ⚽"}


# ═════════════════════════════════════════════
# GET /procesar
# Limpia el CSV fijo en disco
# ═════════════════════════════════════════════
@app.get("/procesar", tags=["Pipeline"])
def procesar_csv() -> dict:
    df = read_csv(INPUT_FILE)
    df = run_pipeline(df)
    write_csv(df, OUTPUT_FILE)
    return {
        "mensaje": "Archivo procesado correctamente",
        "filas_resultado": len(df),
        "archivo_salida": str(OUTPUT_FILE),
    }


# ═════════════════════════════════════════════
# POST /upload
# Recibe cualquier CSV → estadísticas
# ═════════════════════════════════════════════
@app.post("/upload", tags=["Exploración"])
async def upload_csv(file: UploadFile = File(...)) -> dict:
    contents = await file.read()
    df = pd.read_csv(io.BytesIO(contents))

    nulos      = {k: int(v) for k, v in df.isnull().sum().items()}
    duplicados = int(df.duplicated().sum())
    tipos      = {col: str(dtype) for col, dtype in df.dtypes.items()}

    desc_raw    = df.describe(include="all").fillna("").to_dict()
    descripcion = {
        col: {k: str(v) for k, v in stats.items()}
        for col, stats in desc_raw.items()
    }

    return {
        "nombre_archivo":   file.filename,
        "filas":            len(df),
        "columnas":         len(df.columns),
        "nombres_columnas": list(df.columns),
        "tipos":            tipos,
        "nulos":            nulos,
        "duplicados":       duplicados,
        "descripcion":      descripcion,
    }


# ═════════════════════════════════════════════
# POST /clean
# Recibe CSV → pipeline completo → CSV limpio
# ═════════════════════════════════════════════
@app.post("/clean", tags=["Pipeline"])
async def clean_generic(file: UploadFile = File(...)) -> dict:
    contents = await file.read()
    df = pd.read_csv(io.BytesIO(contents))

    filas_antes = len(df)
    nulos_antes = int(df.isnull().sum().sum())
    dupes_antes = int(df.duplicated().sum())
    tipos_antes = {col: str(dtype) for col, dtype in df.dtypes.items()}

    df = run_pipeline(df)

    filas_despues = len(df)
    tipos_despues = {col: str(dtype) for col, dtype in df.dtypes.items()}
    nulos_despues = {k: int(v) for k, v in df.isnull().sum().items()}

    desc_raw    = df.describe(include="all").fillna("").to_dict()
    descripcion = {
        col: {k: str(v) for k, v in stats.items()}
        for col, stats in desc_raw.items()
    }

    preview   = df.head(100).fillna("").to_dict(orient="records")
    csv_bytes = df.to_csv(index=False).encode("utf-8")
    csv_b64   = base64.b64encode(csv_bytes).decode("utf-8")
    nombre_out = (file.filename or "output").replace(".csv", "_clean.csv")

    return {
        "mensaje":         "Pipeline ejecutado correctamente",
        "archivo_entrada": file.filename,
        "archivo_salida":  nombre_out,
        "antes": {
            "filas":    filas_antes,
            "nulos":    nulos_antes,
            "dupes":    dupes_antes,
            "tipos":    tipos_antes,
        },
        "despues": {
            "filas":       filas_despues,
            "nulos":       nulos_despues,
            "tipos":       tipos_despues,
            "descripcion": descripcion,
        },
        "preview":  preview,
        "csv_b64":  csv_b64,
    }


# ═════════════════════════════════════════════
# POST /validar
# Valida lista de jugadores con Pydantic
# ═════════════════════════════════════════════
@app.post("/validar", tags=["Validación"])
def validar_jugadores(jugadores: List[InputPlayerSchema]) -> dict:
    resultados = []
    for j in jugadores:
        out = OutputPlayerSchema(
            **j.model_dump(),
            performance_tier=None,
        )
        resultados.append(out.model_dump())
    return {
        "total_recibidos": len(jugadores),
        "total_validados": len(resultados),
        "datos": resultados,
    }


# ═════════════════════════════════════════════
# POST /correlacion
# ═════════════════════════════════════════════
@app.post("/correlacion", tags=["Análisis"])
async def correlacion_csv(file: UploadFile = File(...)) -> dict:
    contents = await file.read()
    df = _quick_clean(pd.read_csv(io.BytesIO(contents)))
    num_df = df.select_dtypes(include=["int64", "float64"])

    if num_df.empty or len(num_df.columns) < 2:
        return {"error": "No hay suficientes columnas numéricas"}

    corr    = num_df.corr().round(4)
    columnas = list(corr.columns)
    matriz   = corr.values.tolist()
    return {"columnas": columnas, "matriz": matriz}


# ═════════════════════════════════════════════
# POST /outliers
# ═════════════════════════════════════════════
@app.post("/outliers", tags=["Análisis"])
async def outliers_csv(file: UploadFile = File(...)) -> dict:
    contents = await file.read()
    df = _quick_clean(pd.read_csv(io.BytesIO(contents)))
    num_df = df.select_dtypes(include=["int64", "float64"])

    if num_df.empty:
        return {"error": "No hay columnas numéricas"}

    resultado: dict = {}
    for col in num_df.columns:
        serie = num_df[col].dropna()
        q1  = float(serie.quantile(0.25))
        q3  = float(serie.quantile(0.75))
        iqr = q3 - q1
        lim_inf = q1 - 1.5 * iqr
        lim_sup = q3 + 1.5 * iqr
        mask = (serie < lim_inf) | (serie > lim_sup)
        vals = serie[mask]
        resultado[col] = {
            "q1":             round(q1, 4),
            "q3":             round(q3, 4),
            "iqr":            round(iqr, 4),
            "limite_inf":     round(lim_inf, 4),
            "limite_sup":     round(lim_sup, 4),
            "total_outliers": int(mask.sum()),
            "pct_outliers":   round(mask.sum() / len(serie) * 100, 2),
            "min_outlier":    round(float(vals.min()), 4) if len(vals) else None,
            "max_outlier":    round(float(vals.max()), 4) if len(vals) else None,
        }
    return {"columnas": resultado}


# ═════════════════════════════════════════════
# POST /datos
# Valores para gráficas interactivas
# ═════════════════════════════════════════════
@app.post("/datos", tags=["Análisis"])
async def datos_csv(file: UploadFile = File(...)) -> dict:
    contents = await file.read()
    df = _quick_clean(pd.read_csv(io.BytesIO(contents)))

    MAX_ROWS = 5000
    df_sample = df.sample(MAX_ROWS, random_state=42) if len(df) > MAX_ROWS else df

    num_cols = df.select_dtypes(include=["int64", "float64"]).columns.tolist()
    cat_cols = df.select_dtypes(include="object").columns.tolist()

    numericos: dict = {col: df_sample[col].dropna().tolist() for col in num_cols}
    categoricos: dict = {}
    for col in cat_cols:
        vc = df[col].value_counts().head(15)
        categoricos[col] = {"labels": vc.index.tolist(), "values": vc.values.tolist()}

    return {
        "filas_totales":    len(df),
        "filas_muestra":    len(df_sample),
        "muestreado":       len(df) > MAX_ROWS,
        "cols_numericas":   num_cols,
        "cols_categoricas": cat_cols,
        "numericos":        numericos,
        "categoricos":      categoricos,
    }
