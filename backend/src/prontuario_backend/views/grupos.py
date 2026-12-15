from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, StringConstraints


class GrupoNome(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    nome: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)
    ]


class GrupoMembroCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    aluno_id: UUID


class GrupoResponse(BaseModel):
    id: UUID
    turma_id: UUID
    nome: str
    criado_por: UUID
    status: str
    criado_em: datetime


class GrupoMembroResponse(BaseModel):
    id: UUID
    grupo_id: UUID
    aluno_id: UUID
    entrou_em: datetime
    saiu_em: datetime | None
    status: str
    criado_em: datetime
