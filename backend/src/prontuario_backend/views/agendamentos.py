from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, model_validator

from prontuario_backend.views.pagination import PaginationParams


class AgendamentoCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    paciente_id: UUID
    unidade_id: UUID
    inicio_previsto_em: AwareDatetime
    fim_previsto_em: AwareDatetime | None = None

    @model_validator(mode="after")
    def validate_interval(self):
        if (
            self.fim_previsto_em is not None
            and self.fim_previsto_em <= self.inicio_previsto_em
        ):
            raise ValueError("fim_previsto_em deve ser posterior a inicio_previsto_em")
        return self


class AgendamentoPatch(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    inicio_previsto_em: AwareDatetime | None = None
    fim_previsto_em: AwareDatetime | None = None

    @model_validator(mode="after")
    def require_changes(self):
        if not self.model_fields_set:
            raise ValueError("Informe inicio_previsto_em ou fim_previsto_em")
        if (
            "inicio_previsto_em" in self.model_fields_set
            and self.inicio_previsto_em is None
        ):
            raise ValueError("inicio_previsto_em não pode ser nulo")
        return self


class AgendamentoFilters(PaginationParams):
    paciente_id: UUID | None = None
    unidade_id: UUID | None = None
    status: Literal["agendado", "cancelado"] | None = None
    inicio_previsto_de: AwareDatetime | None = None
    inicio_previsto_ate: AwareDatetime | None = None
    fim_previsto_de: AwareDatetime | None = None
    fim_previsto_ate: AwareDatetime | None = None

    @model_validator(mode="after")
    def validate_ranges(self):
        if (
            self.inicio_previsto_de is not None
            and self.inicio_previsto_ate is not None
            and self.inicio_previsto_ate < self.inicio_previsto_de
        ):
            raise ValueError(
                "inicio_previsto_ate deve ser posterior ou igual a inicio_previsto_de"
            )
        if (
            self.fim_previsto_de is not None
            and self.fim_previsto_ate is not None
            and self.fim_previsto_ate < self.fim_previsto_de
        ):
            raise ValueError(
                "fim_previsto_ate deve ser posterior ou igual a fim_previsto_de"
            )
        return self


class AgendamentoResponse(BaseModel):
    id: UUID
    paciente_id: UUID
    professor_responsavel_id: UUID | None
    unidade_id: UUID
    inicio_previsto_em: datetime
    fim_previsto_em: datetime | None
    status: str
    atendimento_id: UUID | None
    criado_em: datetime
