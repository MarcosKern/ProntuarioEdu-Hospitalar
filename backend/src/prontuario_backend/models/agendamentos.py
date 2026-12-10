from uuid import uuid4

from sqlalchemy import text

from prontuario_backend.config.database import engine

SELECT_AGENDAMENTO = """
SELECT id, paciente_id, professor_responsavel_id, unidade_id,
       inicio_previsto_em, fim_previsto_em, status, atendimento_id, criado_em
FROM assistencial__agendamentos
"""


def _buscar_por_id(connection, agendamento_id):
    row = (
        connection.execute(
            text(SELECT_AGENDAMENTO + " WHERE id = :id"),
            {"id": agendamento_id},
        )
        .mappings()
        .one_or_none()
    )
    return dict(row) if row else None


def buscar_por_id(agendamento_id):
    with engine().connect() as connection:
        return _buscar_por_id(connection, agendamento_id)


def paciente_existe(paciente_id):
    with engine().connect() as connection:
        row = connection.execute(
            text(
                "SELECT 1 FROM cadastro__pacientes WHERE id = :id AND ficticio = 1 AND ativo = 1"
            ),
            {"id": paciente_id},
        ).first()
    return row is not None


def unidade_existe(unidade_id):
    with engine().connect() as connection:
        row = connection.execute(
            text("SELECT 1 FROM cadastro__unidades WHERE id = :id AND ativo = 1"),
            {"id": unidade_id},
        ).first()
    return row is not None


def listar_paginados(
    limite,
    deslocamento,
    paciente_id=None,
    unidade_id=None,
    status=None,
    inicio_previsto_de=None,
    inicio_previsto_ate=None,
    fim_previsto_de=None,
    fim_previsto_ate=None,
):
    _validar_paginacao(limite, deslocamento)
    where = []
    parameters = {"limite": limite, "deslocamento": deslocamento}
    if paciente_id:
        where.append("paciente_id = :paciente_id")
        parameters["paciente_id"] = paciente_id
    if unidade_id:
        where.append("unidade_id = :unidade_id")
        parameters["unidade_id"] = unidade_id
    if status:
        where.append("status = :status")
        parameters["status"] = status
    if inicio_previsto_de:
        where.append("inicio_previsto_em >= :inicio_previsto_de")
        parameters["inicio_previsto_de"] = inicio_previsto_de
    if inicio_previsto_ate:
        where.append("inicio_previsto_em <= :inicio_previsto_ate")
        parameters["inicio_previsto_ate"] = inicio_previsto_ate
    if fim_previsto_de:
        where.append("fim_previsto_em >= :fim_previsto_de")
        parameters["fim_previsto_de"] = fim_previsto_de
    if fim_previsto_ate:
        where.append("fim_previsto_em <= :fim_previsto_ate")
        parameters["fim_previsto_ate"] = fim_previsto_ate
    where_sql = (" WHERE " + " AND ".join(where)) if where else ""

    with engine().connect() as connection, connection.begin():
        total = connection.execute(
            text("SELECT COUNT(*) FROM assistencial__agendamentos" + where_sql),
            parameters,
        ).scalar_one()
        rows = (
            connection.execute(
                text(
                    SELECT_AGENDAMENTO
                    + where_sql
                    + " ORDER BY inicio_previsto_em, id LIMIT :limite OFFSET :deslocamento"
                ),
                parameters,
            )
            .mappings()
            .all()
        )
    return [dict(row) for row in rows], total


def criar(dados):
    agendamento_id = str(uuid4())
    with engine().begin() as connection:
        connection.execute(
            text("""
                INSERT INTO assistencial__agendamentos
                    (id, paciente_id, unidade_id, inicio_previsto_em, fim_previsto_em, status)
                VALUES
                    (:id, :paciente_id, :unidade_id, :inicio_previsto_em, :fim_previsto_em, 'agendado')
            """),
            {
                "id": agendamento_id,
                "paciente_id": dados["paciente_id"],
                "unidade_id": dados["unidade_id"],
                "inicio_previsto_em": dados["inicio_previsto_em"],
                "fim_previsto_em": dados.get("fim_previsto_em"),
            },
        )
        return _buscar_por_id(connection, agendamento_id)


def reagendar(agendamento_id, dados):
    with engine().begin() as connection:
        atual = _buscar_por_id(connection, agendamento_id)
        if atual is None:
            return None
        if atual["status"] == "cancelado":
            raise ValueError("Agendamento cancelado não pode ser reagendado")

        inicio = dados.get("inicio_previsto_em", atual["inicio_previsto_em"])
        fim = dados.get("fim_previsto_em", atual["fim_previsto_em"])
        if fim is not None and fim <= inicio:
            raise ValueError("fim_previsto_em deve ser posterior a inicio_previsto_em")

        assignments = ", ".join(f"{campo} = :{campo}" for campo in dados)
        parameters = dict(dados)
        parameters["id"] = agendamento_id
        connection.execute(
            text(
                "UPDATE assistencial__agendamentos SET "
                + assignments
                + " WHERE id = :id"
            ),
            parameters,
        )
        return _buscar_por_id(connection, agendamento_id)


def cancelar(agendamento_id):
    with engine().begin() as connection:
        atual = _buscar_por_id(connection, agendamento_id)
        if atual is None:
            return None
        if atual["status"] == "cancelado":
            return atual
        connection.execute(
            text(
                "UPDATE assistencial__agendamentos SET status = 'cancelado' WHERE id = :id"
            ),
            {"id": agendamento_id},
        )
        return _buscar_por_id(connection, agendamento_id)


def _validar_paginacao(limite, deslocamento):
    if isinstance(limite, bool) or not isinstance(limite, int) or limite < 0:
        raise ValueError("Limite da listagem deve ser um inteiro não negativo")
    if (
        isinstance(deslocamento, bool)
        or not isinstance(deslocamento, int)
        or deslocamento < 0
    ):
        raise ValueError("Deslocamento da listagem deve ser um inteiro não negativo")
