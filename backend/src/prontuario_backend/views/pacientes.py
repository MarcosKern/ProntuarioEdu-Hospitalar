from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class PacienteCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    identificador: str = Field(min_length=1, max_length=60)
    nome: str = Field(min_length=1, max_length=160)
    nascimento: date | None = None
    sexo: str | None = Field(default=None, max_length=30)


class PacientePatch(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    nome: str = Field(default_factory=lambda: None, min_length=1, max_length=160)
    nascimento: date | None = None
    sexo: str | None = Field(default=None, max_length=30)

    @model_validator(mode="after")
    def require_changes(self):
        if not self.model_fields_set:
            raise ValueError("Informe ao menos um campo para atualizar")
        return self


class PacienteResponse(BaseModel):
    id: UUID
    identificador: str
    nome: str
    nascimento: date | None
    sexo: str | None
    ativo: int
    ficticio: int
    criado_em: datetime
