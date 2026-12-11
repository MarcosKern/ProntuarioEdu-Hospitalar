from datetime import UTC, datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    PlainSerializer,
    WithJsonSchema,
    field_validator,
    model_validator,
)

from prontuario_backend.views.pagination import PaginationParams


def decimal_type(precisao: int, escala: int):
    return Annotated[
        Decimal,
        Field(max_digits=precisao, decimal_places=escala),
        PlainSerializer(
            lambda value: format(value, ".2f"),
            return_type=str,
            when_used="json",
        ),
        WithJsonSchema(
            {
                "type": "string",
                "format": "decimal",
                "maxDigits": precisao,
                "decimalPlaces": escala,
            }
        ),
    ]


class SinaisVitaisCreate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        hide_input_in_errors=True,
        json_schema_extra={
            "examples": [
                {
                    "medido_em": "2026-11-18T09:30:00-03:00",
                    "observacoes": "Aferição de simulação",
                }
            ]
        },
    )

    medido_em: AwareDatetime
    pas: decimal_type(7, 2) | None = None
    pad: decimal_type(7, 2) | None = None
    fc: decimal_type(7, 2) | None = None
    fr: decimal_type(7, 2) | None = None
    temperatura: decimal_type(5, 2) | None = None
    spo2: decimal_type(5, 2) | None = None
    glicemia: decimal_type(8, 2) | None = None
    diurese: decimal_type(12, 2) | None = None
    peso: decimal_type(8, 2) | None = None
    altura: decimal_type(8, 2) | None = None
    dor_num: int | None = Field(default=None, ge=0, le=10)
    observacoes: str | None = None


class SinaisVitaisListQuery(PaginationParams):
    medido_desde: AwareDatetime | None = None
    medido_ate: AwareDatetime | None = None

    @model_validator(mode="after")
    def validate_period(self):
        if (
            self.medido_desde is not None
            and self.medido_ate is not None
            and self.medido_desde > self.medido_ate
        ):
            raise ValueError("medido_desde deve ser anterior ou igual a medido_ate")
        return self


class SinaisVitaisResponse(BaseModel):
    id: UUID
    atendimento_id: UUID
    medido_em: AwareDatetime
    pas: decimal_type(7, 2) | None
    pad: decimal_type(7, 2) | None
    fc: decimal_type(7, 2) | None
    fr: decimal_type(7, 2) | None
    temperatura: decimal_type(5, 2) | None
    spo2: decimal_type(5, 2) | None
    glicemia: decimal_type(8, 2) | None
    diurese: decimal_type(12, 2) | None
    peso: decimal_type(8, 2) | None
    altura: decimal_type(8, 2) | None
    dor_num: int | None
    observacoes: str | None
    criado_em: AwareDatetime

    @field_validator("medido_em", "criado_em", mode="before")
    @classmethod
    def normalize_to_utc(cls, value):
        if isinstance(value, datetime):
            if value.tzinfo is None:
                return value.replace(tzinfo=UTC)
            return value.astimezone(UTC)
        return value
