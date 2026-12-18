import unittest

from strict_mock import (Events, Expected, ImportedTypes, MockCreationError,
                         strict_mock)

from ..fakes import Connection, Cursor, SimpleDao


class TestExampleImportedTypesErrors(unittest.TestCase):
    def test_imported_types_not_specified_raises_error(self):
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
        with self.assertRaises(MockCreationError) as ex:
            with connection:
                dao.select_with_args(5, "something")
        actual = str(ex.exception)

        self.assertEqual(expected, actual, f"\nexpected: {expected}\nactual  : {actual}")
        cursor_mock.assert_all_calls()
        connection.assert_all_calls()
