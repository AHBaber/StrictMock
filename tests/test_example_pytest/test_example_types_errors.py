import pytest

from strict_mock import (Events, Expected, ImportedTypes, MockCallableError,
                         strict_mock)
from tests.test_analysis import dummy_module_v1, dummy_module_v2


def test_imported_mismatched_types_raises_error():
    # here we see that v2.Dummy was used as a parameter, but the error message only shows "Dummy" as the types.
    # importing both types into does not help resolve the issue since both classes have the same name
    expected = (
        'StrictMock: StrictMocknew_dummy Discrepancies\n'
        'Data Length\n'
        '    expected: 1\n'
        '    actual  : 1\n'
        'Mismatched     0: Expected("__call__", Dummy(5)).returns_value(None)\n'
        '                      positional: d; required type: Dummy; actual value: Dummy(5); index: 0;\n'
        '                      fix: Expected("__call__", d: Dummy).returns_value("Dummy | None")\n'
        'Mismatched     0: Actual("__call__", Dummy(5))\n\n'
    )
    it = ImportedTypes(dummy_module_v1.Dummy, dummy_module_v2.Dummy)
    expected_calls = Events([
        Expected("__call__", dummy_module_v1.Dummy(5)).returns_value(None),
    ])
    mock = strict_mock(dummy_module_v1.new_dummy, events=expected_calls, imported=it)

    with pytest.raises(MockCallableError) as ex:
        _ = mock(dummy_module_v2.Dummy(5))
    actual = str(ex.value)

    assert actual == expected, f"\nexpected: {expected}\nactual  : {actual}"
    assert mock.assert_all_calls()
