from datetime import UTC, date, datetime
from uuid import uuid4

from sqlalchemy import text

from prontuario_backend.config.database import engine

DEFAULT_LIMIT = 20
MAX_LIMIT = 100
MAX_OFFSET = 100000
STATUS_AGENDADO = "agendado"
STATUS_CANCELADO = "cancelado"


SELECT_AGENDAMENTOS = """
SELECT
    a.id,
    a.paciente_id,
    a.professor_responsavel_id,
    a.unidade_id,
    a.inicio_previsto_em,
    a.fim_previsto_em,
    a.status,
    a.atendimento_id,
    a.criado_em
FROM assistencial__agendamentos a
JOIN cadastro__pacientes p
    ON p.id = a.paciente_id
WHERE p.ficticio = 1
"""


def _buscar_por_id(connection, agendamento_id, *, bloquear=False):
    resultado = (
        connection.execute(
            text(
                SELECT_AGENDAMENTOS
                + """
            AND a.id = :id
            """
                + (" FOR UPDATE" if bloquear else "")
            ),
            {"id": agendamento_id},
        )
        .mappings()
        .one_or_none()
    )

    return dict(resultado) if resultado else None


def buscar_por_id(agendamento_id):
    """
    Busca um agendamento pelo UUID.

    Somente retorna agendamentos vinculados
    a pacientes fictícios.
    """

    if not isinstance(agendamento_id, str) or not agendamento_id.strip():
        return None

    with engine().connect() as connection:
        return _buscar_por_id(connection, agendamento_id)


def _normalizar_data_hora(valor, campo):
    """
    Normaliza datas e horários para datetime sem timezone,
    utilizando UTC quando o valor recebido possuir timezone.
    """

    if isinstance(valor, datetime):
        resultado = valor

    elif isinstance(valor, date):
        resultado = datetime.combine(valor, datetime.min.time())

    elif isinstance(valor, str):
        try:
            resultado = datetime.fromisoformat(valor.strip().replace("Z", "+00:00"))
        except ValueError:
            raise ValueError(f"{campo} deve estar em um formato ISO válido") from None

    else:
        raise ValueError(f"{campo} deve ser uma data/hora válida")

    if resultado.tzinfo is not None:
        resultado = resultado.astimezone(UTC).replace(tzinfo=None)

    return resultado


def _validar_paginacao(limite, deslocamento):
    if (
        isinstance(limite, bool)
        or not isinstance(limite, int)
        or not 1 <= limite <= MAX_LIMIT
    ):
        raise ValueError("Limite deve ser um inteiro entre 1 e 100")

    if (
        isinstance(deslocamento, bool)
        or not isinstance(deslocamento, int)
        or not 0 <= deslocamento <= MAX_OFFSET
    ):
        raise ValueError("Deslocamento deve ser um inteiro entre 0 e 100000")


def _montar_filtros(paciente_id, de, ate, status):
    """
    Monta os filtros SQL e seus parâmetros.

    Os filtros são reutilizados tanto na contagem
    quanto na consulta dos registros.
    """

    filtros = []
    parametros = {}

    if paciente_id is not None:
        if not isinstance(paciente_id, str) or not paciente_id.strip():
            raise ValueError("Paciente inválido")

        filtros.append("AND a.paciente_id = :paciente_id")
        parametros["paciente_id"] = paciente_id

    if de is not None:
        inicio = _normalizar_data_hora(de, "Data inicial")

        filtros.append("AND a.inicio_previsto_em >= :de")
        parametros["de"] = inicio

    if ate is not None:
        fim = _normalizar_data_hora(ate, "Data final")

        filtros.append("AND a.inicio_previsto_em < :ate")
        parametros["ate"] = fim

    if de is not None and ate is not None:
        if parametros["de"] > parametros["ate"]:
            raise ValueError("A data inicial não pode ser posterior à data final")

    if status is not None:
        if not isinstance(status, str) or not status.strip():
            raise ValueError("Status inválido")

        filtros.append("AND a.status = :status")
        parametros["status"] = status.strip()

    return "\n".join(filtros), parametros


def listar(
    paciente_id=None,
    de=None,
    ate=None,
    status=None,
    limite=DEFAULT_LIMIT,
    deslocamento=0,
    *,
    unidade_id=None,
    fim_de=None,
    fim_ate=None,
):
    """
    Lista agendamentos com filtros opcionais.

    Retorna:
        (lista_de_agendamentos, total_de_registros)

    O intervalo de datas utiliza [de, ate):
    inclui o limite inicial e exclui o final.
    """

    _validar_paginacao(limite, deslocamento)

    filtros, parametros = _montar_filtros(
        paciente_id,
        de,
        ate,
        status,
    )

    if unidade_id is not None:
        filtros += "\nAND a.unidade_id = :unidade_id"
        parametros["unidade_id"] = unidade_id
    for chave, data, condicao in (
        ("fim_de", fim_de, "AND a.fim_previsto_em >= :fim_de"),
        ("fim_ate", fim_ate, "AND a.fim_previsto_em <= :fim_ate"),
    ):
        if data is not None:
            filtros += "\n" + condicao
            parametros[chave] = _normalizar_data_hora(data, chave)

    parametros_paginacao = parametros | {
        "limite": limite,
        "deslocamento": deslocamento,
    }

    with engine().connect() as connection, connection.begin():
        # Conta todos os registros que correspondem
        # aos filtros, sem considerar a paginação.

        total = connection.execute(
            text(
                """
                SELECT COUNT(*)
                FROM assistencial__agendamentos a
                JOIN cadastro__pacientes p
                    ON p.id = a.paciente_id
                WHERE p.ficticio = 1
                """
                + filtros
            ),
            parametros,
        ).scalar_one()

        # Busca somente os registros da página solicitada.

        resultados = (
            connection.execute(
                text(
                    SELECT_AGENDAMENTOS
                    + filtros
                    + """
                    ORDER BY
                        a.inicio_previsto_em,
                        a.id
                    LIMIT :limite
                    OFFSET :deslocamento
                    """
                ),
                parametros_paginacao,
            )
            .mappings()
            .all()
        )

    agendamentos = [dict(resultado) for resultado in resultados]

    return agendamentos, total


def criar(dados):
    if not isinstance(dados, dict):
        raise ValueError("Dados do agendamento são obrigatórios")

    paciente_id = dados.get("paciente_id")
    unidade_id = dados.get("unidade_id")

    for campo, valor in (
        ("paciente_id", paciente_id),
        ("unidade_id", unidade_id),
    ):
        if not isinstance(valor, str) or not valor.strip():
            raise ValueError(f"{campo} é obrigatório")

    inicio = _normalizar_data_hora(
        dados.get("inicio_previsto_em"),
        "Início previsto",
    )

    fim_valor = dados.get("fim_previsto_em")
    fim = (
        _normalizar_data_hora(fim_valor, "Fim previsto")
        if fim_valor is not None
        else None
    )

    if fim is not None and fim <= inicio:
        raise ValueError("Fim previsto deve ser posterior ao início")

    agendamento_id = str(uuid4())

    with engine().begin() as connection:
        paciente = (
            connection.execute(
                text("SELECT ficticio FROM cadastro__pacientes WHERE id = :id"),
                {"id": paciente_id},
            )
            .mappings()
            .one_or_none()
        )

        if paciente is None:
            raise ValueError("Paciente não encontrado")

        if paciente["ficticio"] != 1:
            raise ValueError("Somente pacientes fictícios podem receber agendamentos")

        connection.execute(
            text(
                """
                INSERT INTO assistencial__agendamentos (
                    id,
                    paciente_id,
                    unidade_id,
                    inicio_previsto_em,
                    fim_previsto_em,
                    status
                )
                VALUES (
                    :id,
                    :paciente_id,
                    :unidade_id,
                    :inicio,
                    :fim,
                    :status
                )
                """
            ),
            {
                "id": agendamento_id,
                "paciente_id": paciente_id,
                "unidade_id": unidade_id,
                "inicio": inicio,
                "fim": fim,
                "status": STATUS_AGENDADO,
            },
        )

        return _buscar_por_id(connection, agendamento_id)


def reagendar(agendamento_id, inicio, fim=None):
    dados = {"inicio_previsto_em": inicio}
    if fim is not None:
        dados["fim_previsto_em"] = fim
    return reagendar_parcial(agendamento_id, dados)


def reagendar_parcial(agendamento_id, dados):
    if not isinstance(agendamento_id, str) or not agendamento_id.strip():
        return None

    with engine().begin() as connection:
        agendamento_atual = _buscar_por_id(connection, agendamento_id, bloquear=True)
        if agendamento_atual is None:
            return None

        inicio_normalizado = _normalizar_data_hora(
            dados.get("inicio_previsto_em", agendamento_atual["inicio_previsto_em"]),
            "Início previsto",
        )
        fim = dados.get("fim_previsto_em", agendamento_atual["fim_previsto_em"])
        fim_efetivo = (
            _normalizar_data_hora(fim, "Fim previsto") if fim is not None else None
        )
        if fim_efetivo is not None and fim_efetivo <= inicio_normalizado:
            raise ValueError("Fim previsto deve ser posterior ao início")

        resultado = connection.execute(
            text(
                """
                UPDATE assistencial__agendamentos a
                JOIN cadastro__pacientes p
                    ON p.id = a.paciente_id AND p.ficticio = 1
                SET
                    a.inicio_previsto_em = :inicio,
                    a.fim_previsto_em = :fim
                WHERE a.id = :id
                  AND a.status = :status
                """
            ),
            {
                "id": agendamento_id,
                "inicio": inicio_normalizado,
                "fim": fim_efetivo,
                "status": STATUS_AGENDADO,
            },
        )

        if resultado.rowcount == 0:
            return None

        return _buscar_por_id(connection, agendamento_id)


def cancelar(agendamento_id):
    if not isinstance(agendamento_id, str) or not agendamento_id.strip():
        return None

    with engine().begin() as connection:
        resultado = connection.execute(
            text(
                """
                UPDATE assistencial__agendamentos a
                JOIN cadastro__pacientes p
                    ON p.id = a.paciente_id AND p.ficticio = 1
                SET a.status = :status
                WHERE a.id = :id
                  AND a.status = :status_agendado
                """
            ),
            {
                "id": agendamento_id,
                "status": STATUS_CANCELADO,
                "status_agendado": STATUS_AGENDADO,
            },
        )

        if resultado.rowcount == 0:
            return None

        return _buscar_por_id(connection, agendamento_id)
