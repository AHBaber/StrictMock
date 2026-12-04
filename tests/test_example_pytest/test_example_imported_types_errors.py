import pytest

from strict_mock import (Events, Expected, ImportedTypes, MockCreationError,
                         strict_mock)
from tests.fakes.fake_connection import Connection, Cursor, SimpleDao


def test_imported_types_not_specified_raises_error():
    expected = """All chained mocks must be named when returning self;
    index  : 1
    current: Expected("cursor").returns_mock()
    fixed  : Expected("cursor").returns_mock("ConnectionMock")"""

    it = ImportedTypes(Cursor)
    expected_calls = Events([
        Expected("__enter__").returns_mock("ConnectionMock"),
        Expected("cursor").returns_mock(),
    ])

    cursor_mock = strict_mock(Cursor, "CursorMock", expected_calls, imported=it)
    connection = strict_mock(Connection, "ConnectionMock", expected_calls, None, it)

    dao = SimpleDao(connection)
    with pytest.raises(MockCreationError) as ex:
        with connection:
            dao.select_with_args(5, "something")
    actual = str(ex.value)

    assert actual == expected, f"\nexpected: {expected}\nactual  : {actual}"
    assert cursor_mock.assert_all_calls()
    assert connection.assert_all_calls()
