from datetime import UTC, date, datetime
from uuid import uuid4

from sqlalchemy import text

from prontuario_backend.config.database import engine

TABELA = "assistencial__historico_contextos_atendimento"

SELECT_PASSAGEM = """
SELECT h.id, h.atendimento_id, h.contexto_id, h.unidade_id, h.inicio_em,
       h.fim_em, h.motivo, h.responsavel_usuario_id, h.criado_em
FROM assistencial__historico_contextos_atendimento h
JOIN cadastro__atendimentos a ON a.id = h.atendimento_id
JOIN cadastro__pacientes p ON p.id = a.paciente_id
"""


def listar_por_atendimento(atendimento_id):
    if not isinstance(atendimento_id, str) or not atendimento_id:
        return []

    with engine().connect() as connection:
        rows = (
            connection.execute(
                text(
                    SELECT_PASSAGEM
                    + """
WHERE h.atendimento_id = :atendimento_id
  AND p.ficticio = 1
ORDER BY h.inicio_em, h.id
"""
                ),
                {"atendimento_id": atendimento_id},
            )
            .mappings()
            .all()
        )
    return [dict(row) for row in rows]


def registrar_transicao(
    atendimento_id,
    contexto_id,
    responsavel_usuario_id,
    inicio_em,
    motivo=None,
):
    if any(
        not isinstance(valor, str) or not valor
        for valor in (atendimento_id, contexto_id, responsavel_usuario_id)
    ):
        return None
    if motivo is not None and not isinstance(motivo, str):
        raise ValueError("Motivo deve ser texto ou null")

    inicio = _normalizar_inicio(inicio_em)
    passagem_id = str(uuid4())

    with engine().begin() as connection:
        atendimento = _bloquear_atendimento(connection, atendimento_id)
        if atendimento is None:
            return None

        aberta = _buscar_passagem_aberta(connection, atendimento_id)
        if aberta is not None and inicio <= aberta["inicio_em"]:
            raise ValueError(
                "Novo início deve ser posterior ao início da passagem aberta"
            )

        if aberta is not None:
            connection.execute(
                text(
                    f"""
UPDATE {TABELA}
SET fim_em = :fim_em
WHERE id = :id
"""
                ),
                {"id": aberta["id"], "fim_em": inicio},
            )

        connection.execute(
            text(
                f"""
INSERT INTO {TABELA} (
    id, atendimento_id, contexto_id, unidade_id, inicio_em,
    motivo, responsavel_usuario_id
)
VALUES (
    :id, :atendimento_id, :contexto_id, :unidade_id, :inicio_em,
    :motivo, :responsavel_usuario_id
)
"""
            ),
            {
                "id": passagem_id,
                "atendimento_id": atendimento_id,
                "contexto_id": contexto_id,
                "unidade_id": atendimento["unidade_id"],
                "inicio_em": inicio,
                "motivo": motivo,
                "responsavel_usuario_id": responsavel_usuario_id,
            },
        )
        connection.execute(
            text(
                """
UPDATE cadastro__atendimentos
SET contexto_atual_id = :contexto_id
WHERE id = :atendimento_id
"""
            ),
            {
                "atendimento_id": atendimento_id,
                "contexto_id": contexto_id,
            },
        )
        return _buscar_por_id(connection, passagem_id)


def _normalizar_inicio(valor):
    if isinstance(valor, datetime):
        inicio = valor
    elif isinstance(valor, date):
        inicio = datetime.combine(valor, datetime.min.time())
    elif isinstance(valor, str):
        texto = valor.strip()
        if not texto:
            raise ValueError("Início deve ser uma data/hora válida")
        try:
            inicio = datetime.fromisoformat(texto.replace("Z", "+00:00"))
        except ValueError:
            raise ValueError("Início deve estar no formato ISO.") from None
    else:
        raise ValueError("Início deve estar no formato ISO.")

    if inicio.tzinfo is not None:
        inicio = inicio.astimezone(UTC).replace(tzinfo=None)
    return inicio.replace(tzinfo=None)


def _bloquear_atendimento(connection, atendimento_id):
    row = (
        connection.execute(
            text(
                """
SELECT id, unidade_id
FROM cadastro__atendimentos
WHERE id = :atendimento_id
  AND EXISTS (
      SELECT 1
      FROM cadastro__pacientes
      WHERE id = cadastro__atendimentos.paciente_id
        AND ficticio = 1
  )
FOR UPDATE
"""
            ),
            {"atendimento_id": atendimento_id},
        )
        .mappings()
        .one_or_none()
    )
    return dict(row) if row else None


def _buscar_passagem_aberta(connection, atendimento_id):
    row = (
        connection.execute(
            text(
                f"""
SELECT id, inicio_em
FROM {TABELA}
WHERE atendimento_id = :atendimento_id
  AND fim_em IS NULL
FOR UPDATE
"""
            ),
            {"atendimento_id": atendimento_id},
        )
        .mappings()
        .one_or_none()
    )
    return dict(row) if row else None


def _buscar_por_id(connection, passagem_id):
    row = (
        connection.execute(
            text(SELECT_PASSAGEM + " WHERE h.id = :id"),
            {"id": passagem_id},
        )
        .mappings()
        .one_or_none()
    )
    return dict(row) if row else None
