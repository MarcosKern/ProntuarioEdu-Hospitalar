from uuid import uuid4

import pytest
from sqlalchemy import text
from tests.schema import create_domain_tables

from prontuario_backend.config.database import engine


@pytest.fixture
def unidades(application_schema):
    rows = [
        {
            "id": str(uuid4()),
            "codigo": "UN-TESTE-A",
            "nome": "Alfa",
            "tipo": "hospitalar",
            "ativo": 1,
        },
        {
            "id": str(uuid4()),
            "codigo": "UN-TESTE-B",
            "nome": "Bravo",
            "tipo": "ambulatorio",
            "ativo": 1,
        },
        {
            "id": str(uuid4()),
            "codigo": "UN-TESTE-C",
            "nome": "Chralie",
            "tipo": "hospitalar",
            "ativo": 0,
        },
    ]
    with application_schema.begin() as connection:
        connection.execute(
            text(
                """
                INSERT INTO cadastro__unidades
                    (id, codigo, nome, tipo, ativo)
                VALUES
                    (:id, :codigo, :nome, :tipo, :ativo)
                """
            ),
            rows,
        )
    return rows


@pytest.fixture
def profissionais(application_schema):
    rows = [
        {
            "id": "00000000-0000-0000-0000-000000000102",
            "nome": "Ana",
            "categoria": "enfermeiro",
            "conselho": "COREN",
            "numero_registro": "12345",
            "uf_registro": "SP",
            "ativo": 1,
        },
        {
            "id": "00000000-0000-0000-0000-000000000101",
            "nome": "Ana",
            "categoria": "medico",
            "conselho": "CRM",
            "numero_registro": "98765",
            "uf_registro": "RJ",
            "ativo": 1,
        },
        {
            "id": "00000000-0000-0000-0000-000000000103",
            "nome": "Bruno",
            "categoria": "tecnico_enfermagem",
            "conselho": None,
            "numero_registro": None,
            "uf_registro": None,
            "ativo": 1,
        },
        {
            "id": "00000000-0000-0000-0000-000000000104",
            "nome": "Zelda",
            "categoria": "medico",
            "conselho": "CRM",
            "numero_registro": "11111",
            "uf_registro": "MG",
            "ativo": 0,
        },
    ]
    with application_schema.begin() as connection:
        connection.execute(
            text(
                """
                INSERT INTO cadastro__profissionais
                    (id, nome, categoria, conselho, numero_registro, uf_registro, ativo)
                VALUES
                    (:id, :nome, :categoria, :conselho, :numero_registro, :uf_registro, :ativo)
                """
            ),
            rows,
        )
    return rows


@pytest.fixture
def leitos(application_schema, unidades):
    table = "cadastro__leitos"
    rows = [
        {
            "id": str(uuid4()),
            "unidade_id": unidades[0]["id"],
            "codigo": "B-02",
            "situacao": "ocupado",
        },
        {
            "id": str(uuid4()),
            "unidade_id": unidades[0]["id"],
            "codigo": "A-01",
            "situacao": "disponivel",
        },
        {
            "id": str(uuid4()),
            "unidade_id": unidades[1]["id"],
            "codigo": "A-01",
            "situacao": "higienizacao",
        },
    ]
    db = engine()

    try:
        with db.begin() as connection:
            create_domain_tables(connection, table)
            connection.execute(
                text(
                    """
                    INSERT INTO cadastro__leitos
                        (id, unidade_id, codigo, situacao)
                    VALUES
                        (:id, :unidade_id, :codigo, :situacao)
                    """
                ),
                rows,
            )
        yield rows
    finally:
        with db.begin() as connection:
            connection.execute(text("DROP TABLE IF EXISTS cadastro__leitos"))


@pytest.fixture
def contextos_assistenciais(mysql_url):
    table = "assistencial__contextos_assistenciais"

    rows = [
        {
            "id": "00000000-0000-0000-0000-000000000002",
            "codigo": "CTX-TESTE-A2",
            "nome": "Alfa",
            "tipo_atendimento": "ambulatorial",
            "nivel_cuidado": None,
            "ativo": 1,
        },
        {
            "id": "00000000-0000-0000-0000-000000000001",
            "codigo": "CTX-TESTE-A1",
            "nome": "Alfa",
            "tipo_atendimento": "emergencia",
            "nivel_cuidado": "urgencia",
            "ativo": 1,
        },
        {
            "id": "00000000-0000-0000-0000-000000000003",
            "codigo": "CTX-TESTE-B",
            "nome": "Bravo",
            "tipo_atendimento": "internacao",
            "nivel_cuidado": "intensivo",
            "ativo": 1,
        },
        {
            "id": "00000000-0000-0000-0000-000000000004",
            "codigo": "CTX-TESTE-INATIVO",
            "nome": "Zeta",
            "tipo_atendimento": "internacao",
            "nivel_cuidado": "intensivo",
            "ativo": 0,
        },
    ]
    db = engine()

    try:
        with db.begin() as connection:
            connection.execute(text(f"DROP TABLE IF EXISTS `{table}`"))
            create_domain_tables(connection, table)
            connection.execute(
                text(
                    f"""
                    INSERT INTO `{table}`
                        (id, codigo, nome, tipo_atendimento, nivel_cuidado, ativo)
                    VALUES
                        (:id, :codigo, :nome, :tipo_atendimento, :nivel_cuidado, :ativo)
                    """
                ),
                rows,
            )
        yield rows
    finally:
        with db.begin() as connection:
            connection.execute(text(f"DROP TABLE IF EXISTS `{table}`"))


@pytest.fixture
def medicamentos_schema(mysql_url):
    table = "assistencial__medicamentos"

    db = engine()
    try:
        with db.begin() as connection:
            connection.execute(text(f"DROP TABLE IF EXISTS `{table}`"))
            create_domain_tables(connection, table)
        yield db
    finally:
        with db.begin() as connection:
            connection.execute(text(f"DROP TABLE IF EXISTS `{table}`"))


@pytest.fixture
def medicamentos(medicamentos_schema):
    rows = [
        {
            "id": str(uuid4()),
            "nome": "Paracetamol",
            "principio_ativo": "Paracetamol",
            "nome_comercial": "Tylenol",
            "forma_farmaceutica": "Comprimido",
            "descricao": "Analgesico e antitermico",
            "ativo": 1,
        },
        {
            "id": str(uuid4()),
            "nome": "Dipirona",
            "principio_ativo": "Dipirona sodica",
            "nome_comercial": "Novalgina",
            "forma_farmaceutica": "Comprimido",
            "descricao": "Analgesico e antitermico",
            "ativo": 1,
        },
        {
            "id": str(uuid4()),
            "nome": "Amoxicilina",
            "principio_ativo": "Amoxicilina",
            "nome_comercial": None,
            "forma_farmaceutica": "Capsula",
            "descricao": None,
            "ativo": 0,
        },
    ]

    with medicamentos_schema.begin() as connection:
        connection.execute(
            text("""
                INSERT INTO assistencial__medicamentos
                    (id, nome, principio_ativo, nome_comercial,
                    forma_farmaceutica, descricao, ativo)
                VALUES
                    (:id, :nome, :principio_ativo, :nome_comercial,
                    :forma_farmaceutica, :descricao, :ativo)
            """),
            rows,
        )

    return rows


@pytest.fixture
def turmas(application_schema):
    table = "cadastro__turmas"
    professor_id = "00000000-0000-0000-0000-000000000101"
    professor_sem_turma_id = "00000000-0000-0000-0000-000000000102"
    rows = [
        {
            "id": "00000000-0000-0000-0000-000000000003",
            "codigo": "TURMA-ALFA-3",
            "nome": "Alfa",
            "professor_id": professor_id,
            "periodo": "2026.1",
            "status": "ativa",
        },
        {
            "id": "00000000-0000-0000-0000-000000000001",
            "codigo": "TURMA-ALFA-1",
            "nome": "Alfa",
            "professor_id": professor_id,
            "periodo": "2026.1",
            "status": "ativa",
        },
        {
            "id": "00000000-0000-0000-0000-000000000002",
            "codigo": "TURMA-BRAVO",
            "nome": "Bravo",
            "professor_id": professor_id,
            "periodo": "2026.2",
            "status": "ativa",
        },
    ]

    try:
        with application_schema.begin() as connection:
            connection.execute(text(f"DROP TABLE IF EXISTS `{table}`"))
            create_domain_tables(connection, table)
            connection.execute(
                text("""
                    INSERT INTO cadastro__usuarios
                        (id, nome, login, hash_senha, provedor, ativo)
                    VALUES
                        (:id, :nome, :login, :hash_senha, 'local', 1)
                """),
                [
                    {
                        "id": professor_id,
                        "nome": "Professor de Turma",
                        "login": "professor_turma",
                        "hash_senha": "scrypt$fake$for$fixture",
                    },
                    {
                        "id": professor_sem_turma_id,
                        "nome": "Professor sem Turma",
                        "login": "professor_sem_turma",
                        "hash_senha": "scrypt$fake$for$fixture",
                    },
                ],
            )
            connection.execute(
                text("""
                    INSERT INTO cadastro__turmas
                        (id, codigo, nome, professor_id, periodo, status)
                    VALUES
                        (:id, :codigo, :nome, :professor_id, :periodo, :status)
                """),
                rows,
            )

        yield {
            "professor_id": professor_id,
            "professor_sem_turma_id": professor_sem_turma_id,
            "turmas": rows,
        }
    finally:
        with application_schema.begin() as connection:
            connection.execute(text(f"DROP TABLE IF EXISTS `{table}`"))
            connection.execute(
                text("""
                    DELETE FROM cadastro__usuarios
                    WHERE id IN (:professor_id, :professor_sem_turma_id)
                """),
                {
                    "professor_id": professor_id,
                    "professor_sem_turma_id": professor_sem_turma_id,
                },
            )
