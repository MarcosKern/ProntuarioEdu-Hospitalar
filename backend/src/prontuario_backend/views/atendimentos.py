from datetime import datetime
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from prontuario_backend.views.pagination import PaginationParams


class AtendimentoCreate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        hide_input_in_errors=True,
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
    tipo_atendimento: str = Field(max_length=30)
    admissao_em: AwareDatetime


class AtendimentoPatch(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        hide_input_in_errors=True,
        json_schema_extra={
            "examples": [{"diagnostico_resumo": "Resumo atualizado"}]
        },
    )

    diagnostico_resumo: str | None = None

    @model_validator(mode="after")
    def require_summary(self):
        if not self.model_fields_set:
            raise ValueError("Informe diagnostico_resumo")
        return self


class AtendimentoFilters(PaginationParams):
    tipo_atendimento: str | None = Field(default=None, max_length=30)
    status: str | None = Field(default=None, max_length=30)


class AtendimentoResponse(BaseModel):
    id: UUID
    paciente_id: UUID
    unidade_id: UUID
    tipo_atendimento: str
    admissao_em: datetime
    status: str
    diagnostico_resumo: str | None
