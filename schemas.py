"""
schemas.py — Esquemas Pydantic para el dataset FIFA.
InputPlayerSchema  : valida datos crudos del CSV.
OutputPlayerSchema : estructura del registro limpio/procesado.
"""

from __future__ import annotations
from typing import Optional
from pydantic import BaseModel, Field, field_validator, model_validator


class InputPlayerSchema(BaseModel):

    name: str = Field(..., min_length=1, max_length=100, description="Nombre corto del jugador")
    full_name: Optional[str] = Field(None, max_length=150, description="Nombre completo")
    age: int = Field(..., ge=15, le=50, description="Edad (15–50)")
    nationality: Optional[str] = Field(None, max_length=60, description="Nacionalidad")
    overall_rating: int = Field(..., ge=1, le=99, description="Puntuación general (1–99)")
    potential: int = Field(..., ge=1, le=99, description="Potencial (1–99)")
    preferred_foot: Optional[str] = Field(None, description="Pie preferido: Left o Right")
    positions: Optional[str] = Field(None, description="Posiciones del jugador")
    value_euro: Optional[float] = Field(None, ge=0, description="Valor de mercado en €")
    wage_euro: Optional[float] = Field(None, ge=0, description="Salario semanal en €")
    release_clause_euro: Optional[float] = Field(None, ge=0, description="Cláusula de rescisión en €")
    height_cm: Optional[float] = Field(None, ge=100, le=230, description="Altura en cm")
    weight_kgs: Optional[float] = Field(None, ge=40, le=150, description="Peso en kg")

    @field_validator("preferred_foot")
    @classmethod
    def validate_foot(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        normalized = v.strip().capitalize()
        if normalized not in ("Left", "Right"):
            raise ValueError(f"preferred_foot debe ser 'Left' o 'Right', recibido: '{v}'")
        return normalized

    @model_validator(mode="after")
    def potential_gte_overall(self) -> "InputPlayerSchema":
        if self.potential is not None and self.overall_rating is not None:
            if self.potential < self.overall_rating:
                raise ValueError(
                    f"potential ({self.potential}) no puede ser menor que overall_rating ({self.overall_rating})"
                )
        return self

    model_config = {"str_strip_whitespace": True}


class OutputPlayerSchema(BaseModel):

    name: str = Field(..., description="Nombre del jugador")
    full_name: Optional[str] = Field(None, description="Nombre completo")
    age: int = Field(..., description="Edad")
    nationality: Optional[str] = Field(None, description="Nacionalidad")
    overall_rating: int = Field(..., description="Puntuación general")
    potential: int = Field(..., description="Potencial")
    preferred_foot: Optional[str] = Field(None, description="Pie preferido")
    positions: Optional[str] = Field(None, description="Posiciones")
    value_euro: Optional[float] = Field(None, description="Valor de mercado (€)")
    wage_euro: Optional[float] = Field(None, description="Salario semanal (€)")
    release_clause_euro: Optional[float] = Field(None, description="Cláusula de rescisión (€)")
    height_cm: Optional[float] = Field(None, description="Altura en cm")
    weight_kgs: Optional[float] = Field(None, description="Peso en kg")
    performance_tier: Optional[str] = Field(None, description="Tier: World Class | Elite | Professional | Amateur")