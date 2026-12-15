from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import text
from tests.schema import create_domain_tables

from prontuario_backend.config.database import engine
from prontuario_backend.models.alocacoes import (
    buscar_por_id,
    listar_por_atendimento,
    listar_por_usuario,
)


@pytest.fixture
def alocacoes_schema(application_schema):
    tables = (
        "assistencial__contextos_assistenciais",
        "cadastro__atendimentos",
        "cadastro__grupos_trabalho",
        "cadastro__grupo_membros",
        "cadastro__alocacoes_pacientes",
    )
    with application_schema.begin() as connection:
        create_domain_tables(connection, *tables)

    try:
        yield application_schema
    finally:
        with application_schema.begin() as connection:
            for table in reversed(tables):
                connection.execute(text(f"DROP TABLE IF EXISTS `{table}`"))


def criar_usuario(connection):
    usuario_id = str(uuid4())

    connection.execute(
        text("""
            INSERT INTO cadastro__usuarios
                (id, nome, login, provedor)
            VALUES
                (:id, :nome, :login, 'externo')
        """),
        {
            "id": usuario_id,
            "nome": "Usuário de Teste",
            "login": f"teste-{uuid4().hex}",
        },
    )

    return usuario_id


def criar_cenario(connection):
    """
    Cria paciente, professor, aluno, turma,
    atendimento e grupo para os testes.
    """

    professor_id = criar_usuario(connection)
    aluno_direto_id = criar_usuario(connection)
    aluno_grupo_id = criar_usuario(connection)

    paciente_id = str(uuid4())
    unidade_id = str(uuid4())
    turma_id = str(uuid4())
    atendimento_id = str(uuid4())
    grupo_id = str(uuid4())

    connection.execute(
        text("""
            INSERT INTO cadastro__pacientes
                (id, identificador, nome, ficticio)
            VALUES
                (:id, :identificador, :nome, 1)
        """),
        {
            "id": paciente_id,
            "identificador": f"PAC-{uuid4().hex[:12]}",
            "nome": "Paciente de Teste",
        },
    )

    connection.execute(
        text("""
            INSERT INTO cadastro__unidades
                (id, codigo, nome, tipo)
            VALUES
                (:id, :codigo, :nome, :tipo)
        """),
        {
            "id": unidade_id,
            "codigo": f"UNI-{uuid4().hex[:8]}",
            "nome": "Unidade de Teste",
            "tipo": "hospital",
        },
    )

    connection.execute(
        text("""
            INSERT INTO cadastro__turmas
                (id, codigo, nome, professor_id)
            VALUES
                (:id, :codigo, :nome, :professor_id)
        """),
        {
            "id": turma_id,
            "codigo": f"TUR-{uuid4().hex[:8]}",
            "nome": "Turma de Teste",
            "professor_id": professor_id,
        },
    )

    connection.execute(
        text("""
            INSERT INTO cadastro__atendimentos (
                id, paciente_id, turma_id, unidade_id,
                tipo_atendimento, admissao_em,
                criado_por_usuario_id
            )
            VALUES (
                :id, :paciente_id, :turma_id, :unidade_id,
                'consulta', :admissao, :professor_id
            )
        """),
        {
            "id": atendimento_id,
            "paciente_id": paciente_id,
            "turma_id": turma_id,
            "unidade_id": unidade_id,
            "admissao": datetime.now(UTC).replace(tzinfo=None),
            "professor_id": professor_id,
        },
    )

    connection.execute(
        text("""
            INSERT INTO cadastro__grupos_trabalho
                (id, turma_id, nome, criado_por)
            VALUES
                (:id, :turma_id, :nome, :professor_id)
        """),
        {
            "id": grupo_id,
            "turma_id": turma_id,
            "nome": "Grupo de Teste",
            "professor_id": professor_id,
        },
    )

    matricula_id = str(uuid4())

    connection.execute(
        text("""
            INSERT INTO cadastro__turma_alunos
                (id, turma_id, aluno_id)
            VALUES
                (:id, :turma_id, :aluno_id)
        """),
        {
            "id": matricula_id,
            "turma_id": turma_id,
            "aluno_id": aluno_grupo_id,
        },
    )

    membro_id = str(uuid4())

    connection.execute(
        text("""
            INSERT INTO cadastro__grupo_membros
                (id, grupo_id, aluno_id)
            VALUES
                (:id, :grupo_id, :aluno_id)
        """),
        {
            "id": membro_id,
            "grupo_id": grupo_id,
            "aluno_id": aluno_grupo_id,
        },
    )

    return {
        "professor_id": professor_id,
        "aluno_direto_id": aluno_direto_id,
        "aluno_grupo_id": aluno_grupo_id,
        "paciente_id": paciente_id,
        "unidade_id": unidade_id,
        "turma_id": turma_id,
        "atendimento_id": atendimento_id,
        "grupo_id": grupo_id,
        "matricula_id": matricula_id,
        "membro_id": membro_id,
    }


def criar_alocacao(
    connection,
    cenario,
    aluno_id=None,
    grupo_id=None,
    inicio_em=None,
    expira_em=None,
    revogado_em=None,
):
    alocacao_id = str(uuid4())

    connection.execute(
        text("""
            INSERT INTO cadastro__alocacoes_pacientes (
                id, paciente_id, atendimento_id,
                aluno_id, grupo_id, concedido_por,
                inicio_em, expira_em, revogado_em
            )
            VALUES (
                :id, :paciente_id, :atendimento_id,
                :aluno_id, :grupo_id, :concedido_por,
                :inicio_em, :expira_em, :revogado_em
            )
        """),
        {
            "id": alocacao_id,
            "paciente_id": cenario["paciente_id"],
            "atendimento_id": cenario["atendimento_id"],
            "aluno_id": aluno_id,
            "grupo_id": grupo_id,
            "concedido_por": cenario["professor_id"],
            "inicio_em": inicio_em,
            "expira_em": expira_em,
            "revogado_em": revogado_em,
        },
    )

    return alocacao_id


def limpar_cenario(connection, cenario, alocacoes):
    connection.execute(
        text("""
            DELETE FROM cadastro__alocacoes_pacientes
            WHERE id = :id
        """),
        [{"id": item} for item in alocacoes],
    )

    connection.execute(
        text("""
            DELETE FROM cadastro__grupo_membros
            WHERE id = :id
        """),
        {"id": cenario["membro_id"]},
    )

    connection.execute(
        text("""
            DELETE FROM cadastro__turma_alunos
            WHERE id = :id
        """),
        {"id": cenario["matricula_id"]},
    )

    connection.execute(
        text("""
            DELETE FROM cadastro__grupos_trabalho
            WHERE id = :id
        """),
        {"id": cenario["grupo_id"]},
    )

    connection.execute(
        text("""
            DELETE FROM cadastro__atendimentos
            WHERE id = :id
        """),
        {"id": cenario["atendimento_id"]},
    )

    connection.execute(
        text("""
            DELETE FROM cadastro__turmas
            WHERE id = :id
        """),
        {"id": cenario["turma_id"]},
    )

    connection.execute(
        text("""
            DELETE FROM cadastro__pacientes
            WHERE id = :id
        """),
        {"id": cenario["paciente_id"]},
    )

    connection.execute(
        text("""
            DELETE FROM cadastro__unidades
            WHERE id = :id
        """),
        {"id": cenario["unidade_id"]},
    )

    connection.execute(
        text("""
            DELETE FROM cadastro__usuarios
            WHERE id IN (:professor, :direto, :grupo)
        """),
        {
            "professor": cenario["professor_id"],
            "direto": cenario["aluno_direto_id"],
            "grupo": cenario["aluno_grupo_id"],
        },
    )


def test_buscar_por_id(mysql_url, alocacoes_schema):
    with engine().begin() as connection:
        cenario = criar_cenario(connection)

        alocacao_id = criar_alocacao(
            connection,
            cenario,
            aluno_id=cenario["aluno_direto_id"],
            inicio_em=datetime.now(UTC).replace(tzinfo=None),
        )

    try:
        resultado = buscar_por_id(alocacao_id)

        assert resultado is not None
        assert resultado["id"] == alocacao_id
        assert resultado["aluno_id"] == cenario["aluno_direto_id"]

        assert buscar_por_id(str(uuid4())) is None

    finally:
        with engine().begin() as connection:
            limpar_cenario(connection, cenario, [alocacao_id])


def test_listar_por_atendimento_preserva_historico(
    mysql_url,
    alocacoes_schema,
):
    agora = datetime.now(UTC).replace(tzinfo=None)

    with engine().begin() as connection:
        cenario = criar_cenario(connection)

        aluno_futuro = criar_usuario(connection)
        aluno_expirado = criar_usuario(connection)
        aluno_revogado = criar_usuario(connection)

        ids = []

        ids.append(
            criar_alocacao(
                connection,
                cenario,
                aluno_id=cenario["aluno_direto_id"],
                inicio_em=agora - timedelta(days=1),
            )
        )

        ids.append(
            criar_alocacao(
                connection,
                cenario,
                aluno_id=aluno_futuro,
                inicio_em=agora + timedelta(days=1),
            )
        )

        ids.append(
            criar_alocacao(
                connection,
                cenario,
                aluno_id=aluno_expirado,
                inicio_em=agora - timedelta(days=2),
                expira_em=agora - timedelta(days=1),
            )
        )

        ids.append(
            criar_alocacao(
                connection,
                cenario,
                aluno_id=aluno_revogado,
                inicio_em=agora - timedelta(days=2),
                revogado_em=agora - timedelta(days=1),
            )
        )

    try:
        resultados, total = listar_por_atendimento(
            cenario["atendimento_id"],
            limite=100,
        )

        ids_encontrados = {item["id"] for item in resultados}

        assert total == 4
        assert set(ids).issubset(ids_encontrados)

        vigentes, total = listar_por_atendimento(
            cenario["atendimento_id"],
            somente_vigentes=True,
        )
        assert total == 1
        assert [item["id"] for item in vigentes] == [ids[0]]

        pagina_vazia, total = listar_por_atendimento(
            cenario["atendimento_id"],
            deslocamento=1,
            somente_vigentes=True,
        )
        assert pagina_vazia == []
        assert total == 1

    finally:
        with engine().begin() as connection:
            limpar_cenario(connection, cenario, ids)

            connection.execute(
                text("""
                    DELETE FROM cadastro__usuarios
                    WHERE id IN (:futuro, :expirado, :revogado)
                """),
                {
                    "futuro": aluno_futuro,
                    "expirado": aluno_expirado,
                    "revogado": aluno_revogado,
                },
            )


def test_listar_por_usuario_considera_alocacao_direta_e_grupo(
    mysql_url,
    alocacoes_schema,
):
    agora = datetime.now(UTC).replace(tzinfo=None)

    with engine().begin() as connection:
        cenario = criar_cenario(connection)

        direta = criar_alocacao(
            connection,
            cenario,
            aluno_id=cenario["aluno_direto_id"],
            inicio_em=agora - timedelta(days=1),
        )

        grupo = criar_alocacao(
            connection,
            cenario,
            grupo_id=cenario["grupo_id"],
            inicio_em=agora - timedelta(days=1),
        )

    try:
        resultados_direto, total_direto = listar_por_usuario(cenario["aluno_direto_id"])

        resultados_grupo, total_grupo = listar_por_usuario(cenario["aluno_grupo_id"])

        assert total_direto == 1
        assert resultados_direto[0]["id"] == direta

        assert total_grupo == 1
        assert resultados_grupo[0]["id"] == grupo

    finally:
        with engine().begin() as connection:
            limpar_cenario(connection, cenario, [direta, grupo])


def test_listar_por_usuario_remove_participacao_apos_saida_da_matricula(
    mysql_url,
    alocacoes_schema,
):
    agora = datetime.now(UTC).replace(tzinfo=None)

    with engine().begin() as connection:
        cenario = criar_cenario(connection)

        alocacao_id = criar_alocacao(
            connection,
            cenario,
            grupo_id=cenario["grupo_id"],
            inicio_em=agora - timedelta(days=1),
        )

        # Encerra a matrícula.
        connection.execute(
            text("""
                UPDATE cadastro__turma_alunos
                SET status = 'inativo',
                    saiu_em = CURRENT_TIMESTAMP(6)
                WHERE id = :id
            """),
            {"id": cenario["matricula_id"]},
        )

    try:
        resultados, total = listar_por_usuario(cenario["aluno_grupo_id"])

        assert total == 0
        assert not any(item["id"] == alocacao_id for item in resultados)

        # A concessão continua existindo no histórico.
        historico, total_historico = listar_por_atendimento(
            cenario["atendimento_id"],
            limite=100,
        )

        assert total_historico == 1
        assert historico[0]["id"] == alocacao_id

    finally:
        with engine().begin() as connection:
            limpar_cenario(connection, cenario, [alocacao_id])
