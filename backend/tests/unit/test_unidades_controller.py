import pytest
from sqlalchemy.exc import IntegrityError

from prontuario_backend.controllers import unidades


@pytest.mark.parametrize(
    "database_error",
    [
        (1062, "Duplicate entry 'id' for key 'PRIMARY'"),
        (1452, "Cannot add or update a child row"),
    ],
)
def test_criar_propagates_unexpected_integrity_errors(monkeypatch, database_error):
    error = IntegrityError("INSERT", {}, Exception(*database_error))

    def fail(_dados):
        raise error

    monkeypatch.setattr(unidades.unidades, "criar", fail)

    with pytest.raises(IntegrityError) as raised:
        unidades.criar({"codigo": "UN-TESTE-01"})

    assert raised.value is error
