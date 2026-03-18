from __future__ import annotations
from pathlib import Path
import pandas as pd
from pydantic import ValidationError
from cleaning import run_pipeline
from file_io import read_csv, write_csv
from schemas import InputPlayerSchema, OutputPlayerSchema

REQUIRED_COLS = [
    "name", "full_name", "age", "nationality",
    "overall_rating", "potential", "preferred_foot",
    "positions", "value_euro", "wage_euro",
    "release_clause_euro", "height_cm", "weight_kgs",
]

def main() -> None:
    base_path   = Path(__file__).resolve().parent
    input_path  = base_path / "data" / "fifa_players.csv"
    output_path = base_path / "data" / "fifa_players_clean.csv"

    print("=" * 45)
    print("  FIFA PIPELINE - inicio")
    print("=" * 45)

    df = read_csv(input_path)
    print(f"\nDataset cargado: {df.shape[0]:,} filas x {df.shape[1]} columnas")
    print(f"Duplicados   : {df.duplicated().sum():,}")
    print(f"Nulos totales: {df.isnull().sum().sum():,}")

    cols_present = [c for c in REQUIRED_COLS if c in df.columns]
    df = df[cols_present].copy()

    print("\n-- Pipeline de limpieza --")
    df = run_pipeline(df)

    print(f"\n   Columnas tras pipeline: {list(df.columns)}")

    print("\n-- Validacion Pydantic --")
    clean_records = []
    errors = 0

    for i, record in enumerate(df.to_dict(orient="records")):
        clean_record = {k: (None if (v != v) else v) for k, v in record.items()}
        tier = clean_record.pop("performance_tier", None)
        try:
            player_in  = InputPlayerSchema(**clean_record)
            player_out = OutputPlayerSchema(
                **player_in.model_dump(),
                performance_tier=tier,
            )
            clean_records.append(player_out.model_dump())
        except ValidationError as exc:
            errors += 1
            if errors <= 5:
                print(f"   ERROR fila {i}: {exc.errors()[0]['msg']}")

    if errors > 5:
        print(f"   ... y {errors - 5} errores mas omitidos.")

    df_clean = pd.DataFrame(clean_records)
    write_csv(df_clean, output_path)

    print("\n-- Resumen --")
    print(f"   Filas originales : {len(df):,}")
    print(f"   Filas limpias    : {len(df_clean):,}")
    print(f"   Errores Pydantic : {errors:,}")
    print(f"   CSV guardado en  : {output_path}")

    if not df_clean.empty and "performance_tier" in df_clean.columns:
        counts = df_clean["performance_tier"].value_counts()
        print("\n   Distribucion por tier:")
        print(counts.to_string(header=False))

    print("\nPipeline finalizado correctamente.")

if __name__ == "__main__":
    main()
