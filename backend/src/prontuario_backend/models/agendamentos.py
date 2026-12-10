 main

from sqlalchemy import text

from prontuario_backend.config.database import engine

 main
"""


def _buscar_por_id(connection, agendamento_id):
 main
            {"id": agendamento_id},
        )
        .mappings()
        .one_or_none()
    )
 main
    with engine().connect() as connection:
        return _buscar_por_id(connection, agendamento_id)


 main
