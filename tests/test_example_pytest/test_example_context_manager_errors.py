import sys

import pytest

from strict_mock import Events, Expected, MockContextManagerError, strict_mock
from tests.fakes.fake_connection import Connection, Cursor


def test_context_manager_no_expected_raises_error():
    # when you first create the mock, if you don't have the expected_calls
    # filled out, then you will get errors
    # the lack of proper expected values will cause the mock to
    # raise an error as soon as the context manager is called
    expected = (
        'StrictMock: NoExpected Discrepancies\n'
        'Data Length\n'
        '    expected: 0\n'
        '    actual  : 1\n'
        'Extra          0: Actual("__enter__")\n'
        '                      fix: Expected("__enter__")\n\n'
    )

    expected_calls = Events([])
    mock = strict_mock(Connection, "NoExpected", expected_calls)
    with pytest.raises(MockContextManagerError) as ex:
        with mock:
            pass
    actual = ex.value.args[0]

    assert actual == expected, f"\nexpected: {expected}\nactual  : {actual}"
    assert mock.assert_all_calls()


@pytest.mark.skipif(sys.implementation.name != "cpython", reason="with ... as detection inspects CPython bytecode")
def test_context_manager_as_without_return_raises_error():
    # when the with statement uses "as", __enter__ must return a value
    # use .returns_mock() to return the mock itself, or .returns_value() for anything else
    # without it, "cursor" would be None and the test would fail later on an unrelated line
    expected = (
        'StrictMock: CursorMock Discrepancies\n'
        'Data Length\n'
        '    expected: 3\n'
        '    actual  : 1\n'
        '               0: Expected("__enter__")\n'
        '                      __enter__: "with ... as" uses the return value; '
        'add .returns_mock() or .returns_value()\n'
        '                      fix: Expected("__enter__").returns_mock("CursorMock")\n'
        'Extra          1: Expected("execute", "SELECT * FROM eg.example").returns_mock("CursorMock")\n'
        'Extra          2: Expected("__exit__", None, None, None)\n'
        '               0: Actual("__enter__")\n\n'
    )

    expected_calls = Events([
        Expected("__enter__"),  # missing .returns_mock("CursorMock")
        Expected("execute", "SELECT * FROM eg.example").returns_mock("CursorMock"),
        Expected("__exit__", None, None, None),
    ])
    mock = strict_mock(Cursor, "CursorMock", expected_calls)
    with pytest.raises(MockContextManagerError) as ex:
        with mock as cursor:
            cursor.execute("SELECT * FROM eg.example")
    actual = ex.value.args[0]

    assert actual == expected, f"\nexpected: {expected}\nactual  : {actual}"
    assert mock.assert_all_calls()
