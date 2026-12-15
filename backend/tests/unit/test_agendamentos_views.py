from datetime import datetime

import pytest
from pydantic import ValidationError

from prontuario_backend.views.agendamentos import (
    AgendamentoCreate,
    AgendamentoFilters,
    AgendamentoPatch,
)


def test_create_rejects_end_before_or_equal_to_start():
    with pytest.raises(ValidationError):
        AgendamentoCreate(
            paciente_id="00000000-0000-0000-0000-000000000101",
            unidade_id="00000000-0000-0000-0000-000000000301",
            inicio_previsto_em="2026-12-11T14:00:00+00:00",
            fim_previsto_em="2026-12-11T14:00:00+00:00",
        )


def test_patch_rejects_extra_fields_and_empty_payload():
    with pytest.raises(ValidationError):
        AgendamentoPatch(atendimento_id="00000000-0000-0000-0000-000000000401")
    with pytest.raises(ValidationError):
        AgendamentoPatch()


def test_patch_accepts_nullable_end_and_different_times():
    payload = AgendamentoPatch(
        inicio_previsto_em=datetime.fromisoformat("2026-12-11T15:00:00+00:00"),
        fim_previsto_em=None,
    )
    assert payload.inicio_previsto_em is not None
    assert payload.fim_previsto_em is None


def test_filter_accepts_status_and_rejects_reversed_range():
    filters = AgendamentoFilters(
        status="cancelado", inicio_previsto_de="2026-12-11T14:00:00+00:00"
    )
    assert filters.status == "cancelado"

    with pytest.raises(ValidationError):
        AgendamentoFilters(
            inicio_previsto_de="2026-12-11T15:00:00+00:00",
            inicio_previsto_ate="2026-12-11T14:00:00+00:00",
        )
