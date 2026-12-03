from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class LeitoCreate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        hide_input_in_errors=True,
        json_schema_extra={
            "examples": [
                {"codigo": "LEITO-01"},
            ]
        },
    )

    codigo: str = Field(max_length=30)


class LeitoPatch(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    codigo: str = Field(default=None, max_length=30)

    @model_validator(mode="after")
    def require_changes(self):
        if "codigo" not in self.model_fields_set:
            raise ValueError("Informe o codigo para atualizar")
        return self


class LeitoResponse(BaseModel):
    id: UUID
    unidade_id: UUID
    codigo: str
    situacao: str
    criado_em: datetime
