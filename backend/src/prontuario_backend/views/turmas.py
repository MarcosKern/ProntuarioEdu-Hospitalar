from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from prontuario_backend.views.pagination import PaginationParams


class TurmaCreate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        hide_input_in_errors=True,
        json_schema_extra={
            "examples": [
                {
                    "codigo": "TURMA-01",
                    "nome": "Turma simulada",
                    "professor_id": "fcf58226-0d94-4ba3-9b82-074890cc648e",
                }
            ]
        },
    )

    codigo: str = Field(max_length=50)
    nome: str = Field(max_length=120)
    professor_id: UUID
    periodo: str | None = Field(default=None, max_length=40)


class TurmaPatch(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        hide_input_in_errors=True,
        json_schema_extra={
            "minProperties": 1,
            "examples": [{"nome": "Turma atualizada", "periodo": None}],
        },
    )

    nome: str = Field(default_factory=lambda: None, max_length=120)
    periodo: str | None = Field(default=None, max_length=40)

    @model_validator(mode="after")
    def require_changes(self):
        if not self.model_fields_set:
            raise ValueError("Informe ao menos nome ou período")
        return self


class TurmaFilters(PaginationParams):
    professor_id: UUID | None = None


class TurmaResponse(BaseModel):
    id: UUID
    codigo: str
    nome: str
    professor_id: UUID
    periodo: str | None
    status: str
    criado_em: datetime
