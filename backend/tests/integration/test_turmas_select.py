from uuid import uuid4

import pytest

from prontuario_backend.models.turmas import (
    buscar_por_codigo,
    buscar_por_id,
    listar,
)


def test_buscar_turma_por_id(turmas):
    turma = turmas["turmas"][1]

    resultado = buscar_por_id(turma["id"])

    assert resultado["id"] == turma["id"]
    assert resultado["codigo"] == turma["codigo"]
    assert resultado["nome"] == turma["nome"]
    assert resultado["professor_id"] == turmas["professor_id"]
    assert resultado["periodo"] == turma["periodo"]
    assert resultado["status"] == turma["status"]
    assert resultado["criado_em"] is not None
    assert buscar_por_id(str(uuid4())) is None


def test_buscar_turma_por_codigo(turmas):
    turma = turmas["turmas"][0]

    resultado = buscar_por_codigo(turma["codigo"])

    assert resultado["id"] == turma["id"]
    assert resultado["codigo"] == turma["codigo"]
    assert buscar_por_codigo("TURMA-INEXISTENTE") is None


def test_listar_turmas_do_professor_sem_turma(turmas):
    resultado = listar(turmas["professor_sem_turma_id"], 10, 0)

    assert resultado == []


def test_listar_turmas_ordena_por_nome_e_id_e_aplica_paginacao(turmas):
    professor_id = turmas["professor_id"]

    primeira_pagina = listar(professor_id, 2, 0)
    segunda_pagina = listar(professor_id, 2, 2)

    assert [row["id"] for row in primeira_pagina] == [
        "00000000-0000-0000-0000-000000000001",
        "00000000-0000-0000-0000-000000000003",
    ]
    assert [row["nome"] for row in segunda_pagina] == ["Bravo"]
    assert listar(professor_id, 2, 20) == []


@pytest.mark.parametrize(
    ("limite", "deslocamento"),
    [(-1, 0), (True, 0), (10, -1), (10, True)],
)
def test_listar_rejeita_paginacao_invalida(turmas, limite, deslocamento):
    with pytest.raises(ValueError):
        listar(turmas["professor_id"], limite, deslocamento)
