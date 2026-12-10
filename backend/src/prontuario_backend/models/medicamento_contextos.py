"""Consultas e versões das orientações de medicamentos por contexto."""

from uuid import uuid4

from sqlalchemy import text

from prontuario_backend.config.database import engine

TABELA = "assistencial__medicamento_contextos"


def listar_por_medicamento(medicamento_id):
    if not isinstance(medicamento_id, str) or not medicamento_id:
        return []

    with engine().connect() as connection:
        rows = (
            connection.execute(
                text(
                    f"""
SELECT mc.id, mc.medicamento_id, m.nome AS medicamento_nome,
       mc.contexto_id, c.codigo AS contexto_codigo,
       c.nome AS contexto_nome, c.tipo_atendimento, c.nivel_cuidado,
       mc.descricao_aplicacao_padrao, mc.orientacao_operacional,
       mc.habilitado, mc.versao, mc.atualizado_em, mc.criado_em
FROM {TABELA} mc
JOIN (
    SELECT medicamento_id, contexto_id, MAX(versao) AS versao
    FROM {TABELA}
    WHERE medicamento_id = :medicamento_id
    GROUP BY medicamento_id, contexto_id
) ultima
  ON ultima.medicamento_id = mc.medicamento_id
 AND ultima.contexto_id = mc.contexto_id
 AND ultima.versao = mc.versao
JOIN assistencial__medicamentos m ON m.id = mc.medicamento_id
JOIN assistencial__contextos_assistenciais c ON c.id = mc.contexto_id
WHERE mc.medicamento_id = :medicamento_id
  AND mc.habilitado = 1
ORDER BY c.nome, c.id
"""
                ),
                {"medicamento_id": medicamento_id},
            )
            .mappings()
            .all()
        )
    return [dict(row) for row in rows]


def associar(
    medicamento_id,
    contexto_id,
    descricao_aplicacao_padrao=None,
    orientacao_operacional=None,
):
    versao_id = str(uuid4())
    with engine().begin() as connection:
        if _bloquear_medicamento(connection, medicamento_id) is None:
            return None
        connection.execute(
            text(
                f"""
INSERT INTO {TABELA} (
    id, medicamento_id, contexto_id, descricao_aplicacao_padrao,
    orientacao_operacional, versao
)
VALUES (
    :id, :medicamento_id, :contexto_id, :descricao_aplicacao_padrao,
    :orientacao_operacional, 1
)
"""
            ),
            {
                "id": versao_id,
                "medicamento_id": medicamento_id,
                "contexto_id": contexto_id,
                "descricao_aplicacao_padrao": descricao_aplicacao_padrao,
                "orientacao_operacional": orientacao_operacional,
            },
        )
        return _buscar_versao(connection, versao_id)


def criar_versao(
    medicamento_id,
    contexto_id,
    descricao_aplicacao_padrao=None,
    orientacao_operacional=None,
):
    versao_id = str(uuid4())
    with engine().begin() as connection:
        if _bloquear_medicamento(connection, medicamento_id) is None:
            return None
        ultima = _buscar_ultima_versao(connection, medicamento_id, contexto_id)
        if ultima is None:
            return None

        connection.execute(
            text(
                f"""
INSERT INTO {TABELA} (
    id, medicamento_id, contexto_id, descricao_aplicacao_padrao,
    orientacao_operacional, versao
)
VALUES (
    :id, :medicamento_id, :contexto_id, :descricao_aplicacao_padrao,
    :orientacao_operacional, :versao
)
"""
            ),
            {
                "id": versao_id,
                "medicamento_id": medicamento_id,
                "contexto_id": contexto_id,
                "descricao_aplicacao_padrao": descricao_aplicacao_padrao,
                "orientacao_operacional": orientacao_operacional,
                "versao": ultima["versao"] + 1,
            },
        )
        return _buscar_versao(connection, versao_id)


def desabilitar_versao(medicamento_id, contexto_id):
    with engine().begin() as connection:
        if _bloquear_medicamento(connection, medicamento_id) is None:
            return None
        ultima = _buscar_ultima_versao(connection, medicamento_id, contexto_id)
        if ultima is None:
            return None

        connection.execute(
            text(
                f"""
UPDATE {TABELA}
SET habilitado = 0, atualizado_em = CURRENT_TIMESTAMP(6)
WHERE id = :id
"""
            ),
            {"id": ultima["id"]},
        )
        return _buscar_versao(connection, ultima["id"])


def _bloquear_medicamento(connection, medicamento_id):
    return (
        connection.execute(
            text(
                """
SELECT id
FROM assistencial__medicamentos
WHERE id = :medicamento_id
FOR UPDATE
"""
            ),
            {"medicamento_id": medicamento_id},
        )
        .mappings()
        .one_or_none()
    )


def _buscar_ultima_versao(connection, medicamento_id, contexto_id):
    row = (
        connection.execute(
            text(
                f"""
SELECT id, medicamento_id, contexto_id, descricao_aplicacao_padrao,
       orientacao_operacional, habilitado, versao, atualizado_em, criado_em
FROM {TABELA}
WHERE medicamento_id = :medicamento_id
  AND contexto_id = :contexto_id
ORDER BY versao DESC
LIMIT 1
FOR UPDATE
"""
            ),
            {"medicamento_id": medicamento_id, "contexto_id": contexto_id},
        )
        .mappings()
        .one_or_none()
    )
    return dict(row) if row else None


def _buscar_versao(connection, versao_id):
    row = (
        connection.execute(
            text(
                f"""
SELECT id, medicamento_id, contexto_id, descricao_aplicacao_padrao,
       orientacao_operacional, habilitado, versao, atualizado_em, criado_em
FROM {TABELA}
WHERE id = :id
"""
            ),
            {"id": versao_id},
        )
        .mappings()
        .one_or_none()
    )
    return dict(row) if row else None
