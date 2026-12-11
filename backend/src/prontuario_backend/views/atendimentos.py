from datetime import UTC, datetime
from uuid import UUID

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from prontuario_backend.views.pagination import PaginationParams


class AtendimentoCreate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        hide_input_in_errors=True,
        str_strip_whitespace=True,
        json_schema_extra={
            "examples": [
                {
                    "unidade_id": "fcf58226-0d94-4ba3-9b82-074890cc648e",
                    "tipo_atendimento": "consulta",
                    "admissao_em": "2026-11-18T09:00:00-03:00",
                }
            ]
        },
    )

    unidade_id: UUID
    tipo_atendimento: str = Field(min_length=1, max_length=30)
    admissao_em: AwareDatetime


class AtendimentoPatch(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        hide_input_in_errors=True,
        json_schema_extra={"minProperties": 1},
    )

    diagnostico_resumo: str | None = None

    @model_validator(mode="after")
    def require_changes(self):
        if not self.model_fields_set:
            raise ValueError("Informe o resumo para atualizar")
        return self


class AtendimentoListQuery(PaginationParams):
    tipo_atendimento: str | None = Field(default=None, min_length=1, max_length=30)
    status: str | None = Field(default=None, min_length=1, max_length=30)


class AtendimentoResponse(BaseModel):
    id: UUID
    paciente_id: UUID
    unidade_id: UUID
    tipo_atendimento: str = Field(max_length=30)
    admissao_em: AwareDatetime
    status: str = Field(max_length=30)
    diagnostico_resumo: str | None

    @field_validator("admissao_em", mode="before")
    @classmethod
    def normalize_admission_to_utc(cls, value):
        if isinstance(value, datetime):
            if value.tzinfo is None:
                return value.replace(tzinfo=UTC)
            return value.astimezone(UTC)
        return value
