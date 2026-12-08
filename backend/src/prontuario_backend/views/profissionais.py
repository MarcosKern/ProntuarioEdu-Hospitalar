from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from prontuario_backend.views.pagination import PaginationParams

UFS_VALIDAS = {
    "AC",
    "AL",
    "AP",
    "AM",
    "BA",
    "CE",
    "DF",
    "ES",
    "GO",
    "MA",
    "MT",
    "MS",
    "MG",
    "PA",
    "PB",
    "PR",
    "PE",
    "PI",
    "RJ",
    "RN",
    "RS",
    "RO",
    "RR",
    "SC",
    "SP",
    "SE",
    "TO",
}


def validar_uf(valor):
    if valor is None:
        return None

    valor = valor.upper()

    if valor not in UFS_VALIDAS:
        raise ValueError("UF inválida")

    return valor


class ProfissionalCreate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        hide_input_in_errors=True,
        json_schema_extra={
            "examples": [
                {
                    "nome": "Profissional Simulado",
                    "categoria": "enfermagem",
                }
            ]
        },
    )

    nome: str = Field(max_length=160)
    categoria: str = Field(max_length=40)
    conselho: str | None = Field(default=None, max_length=30)
    numero_registro: str | None = Field(default=None, max_length=50)
    uf_registro: str | None = Field(default=None, min_length=2, max_length=2)

    @field_validator("uf_registro")
    @classmethod
    def validar_uf_registro(cls, valor):
        return validar_uf(valor)


class ProfissionalPatch(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        hide_input_in_errors=True,
        json_schema_extra={
            "minProperties": 1,
            "examples": [{"conselho": "COREN"}],
        },
    )

    nome: str | None = Field(default=None, max_length=160)
    categoria: str | None = Field(default=None, max_length=40)
    conselho: str | None = Field(default=None, max_length=30)
    numero_registro: str | None = Field(default=None, max_length=50)
    uf_registro: str | None = Field(default=None, min_length=2, max_length=2)

    @model_validator(mode="after")
    def require_changes(self):
        if not self.model_fields_set:
            raise ValueError("Informe ao menos um campo para atualizar")

        if self.nome is None and "nome" in self.model_fields_set:
            raise ValueError("Nome não pode ser nulo")

        if self.categoria is None and "categoria" in self.model_fields_set:
            raise ValueError("Categoria não pode ser nula")

        return self

    @field_validator("uf_registro")
    @classmethod
    def validar_uf_registro(cls, valor):
        return validar_uf(valor)


class ProfissionalResponse(BaseModel):
    id: UUID
    nome: str
    categoria: str
    conselho: str | None
    numero_registro: str | None
    uf_registro: str | None
    ativo: int
    criado_em: datetime


class ProfissionalFilters(PaginationParams):
    nome: str | None = Field(default=None, max_length=160)
    categoria: str | None = Field(default=None, max_length=40)
