import sys
from types import CodeType
from typing import Any, Callable, Dict, List, Type

import pytest

from strict_mock import (Events, Expected, MockContextManagerError, MockError,
                         ValueIgnore)
from strict_mock.implementations import (BaseMock, cm_dunders, context_manager,
                                         get_spec_dict)
from strict_mock.implementations.context_manager import (
    CPythonCheckWithAs311To313, CPythonCheckWithAs314To315, DefaultCheckWithAs,
    ICheckWithAs, _select_with_as_checker)

from .fake_mock import FakeMock


class CMMock:
    def __enter__(self):
        raise NotImplementedError()

    def __exit__(self, exc_type, exc_val, exc_tb):
        raise NotImplementedError()


class CTXMock(CMMock):
    # this works since only __entr__ and __exit__ are being mocked in this test file
    def get_value(self) -> int:
        return 23


CPYTHON_ONLY = pytest.mark.skipif(
    sys.implementation.name != "cpython",
    reason="with ... as detection inspects CPython bytecode",
)


def _create_mock(spec: Type[Any], name: str, expected: List[Expected]):
    events = Events(expected)
    spec_dict = get_spec_dict(spec)
    spec_mocked: Dict[str, Callable] = {}
    for d in cm_dunders.keys():
        if d in spec_dict:
            spec_mocked[d] = cm_dunders[d]
    mock_type = type(f'StrictMockTesting:{name}', (BaseMock, spec), spec_mocked)
    return mock_type(spec, name, events)


def test_context_manager_spec_not_cm_raises_error():
    expected = "unsupported python version"
    if (3, 11) <= sys.version_info < (3, 14):
        expected = "'StrictMockTesting:NotCM' object does not support the context manager protocol"
    elif (3, 14) <= sys.version_info < (3, 16):
        expected = ("'tests.test_implementations.test_context_manager.StrictMockTesting:NotCM' object does "
                    "not support the context manager protocol (missed __exit__ method)")

    mock = _create_mock(FakeMock, "NotCM", [])

    with pytest.raises(TypeError) as ex:
        with mock:
            pass
    actual = str(ex.value)

    assert expected in actual, f"\nexpected: {expected}\nactual  : {actual}"


def test_context_manager_returns_expected_value():
    expected_calls: List[Expected] = [
        Expected("__enter__"),
        Expected("__exit__", None, None, None),
    ]
    mock = _create_mock(CMMock, "IteratorPasses", expected_calls)
    with mock:
        pass

    assert mock.assert_all_calls()


def test_context_manager_returns_ctx():
    expected = 23

    expected_calls: List[Expected] = [
        Expected("__enter__").returns_mock(),
        Expected("__exit__", None, None, None),
    ]
    mock = _create_mock(CTXMock, "IteratorPasses", expected_calls)
    with mock as ctx:
        actual = ctx.get_value()

    assert mock.assert_all_calls()
    assert actual == expected, f"\nexpected: {expected}\nactual  : {actual}"


@CPYTHON_ONLY
def test_context_manager_as_without_return_raises_error():
    # without a return, "as ctx" would silently bind None and fail later on an unrelated line
    expected = (
        'StrictMock: CMNoReturn Discrepancies\n'
        'Data Length\n'
        '    expected: 2\n'
        '    actual  : 1\n'
        '               0: Expected("__enter__")\n'
        '                      __enter__: "with ... as" uses the return value; '
        'add .returns_mock() or .returns_value()\n'
        '                      fix: Expected("__enter__").returns_mock("CMNoReturn")\n'
        'Extra          1: Expected("__exit__", None, None, None)\n'
        '               0: Actual("__enter__")\n\n'
    )

    expected_calls: List[Expected] = [
        Expected("__enter__"),
        Expected("__exit__", None, None, None),
    ]
    mock = _create_mock(CTXMock, "CMNoReturn", expected_calls)
    with pytest.raises(MockContextManagerError) as ex:
        with mock as ctx:
            ctx.get_value()
    actual = str(ex.value)

    assert actual == expected, f"\nexpected: {expected}\nactual  : {actual}"


@CPYTHON_ONLY
def test_context_manager_as_attribute_without_return_raises_error():
    # "as obj.attr" compiles differently from "as name", so it is checked separately
    class Holder:
        value: Any = None

    expected = '                      fix: Expected("__enter__").returns_mock("CMAttr")\n'

    expected_calls: List[Expected] = [
        Expected("__enter__"),
        Expected("__exit__", None, None, None),
    ]
    mock = _create_mock(CTXMock, "CMAttr", expected_calls)
    holder = Holder()
    with pytest.raises(MockContextManagerError) as ex:
        with mock as holder.value:
            pass
    actual = str(ex.value)

    assert expected in actual, f"\nexpected: {expected}\nactual  : {actual}"


def test_context_manager_as_without_return_not_cpython_returns_none(monkeypatch):
    # simulates another interpreter: the bytecode check is skipped and "as ctx" binds None
    expected = None

    monkeypatch.setattr(context_manager, "_select_with_as_checker",
                        lambda implementation_name, version_info: context_manager.DefaultCheckWithAs())
    expected_calls: List[Expected] = [
        Expected("__enter__"),
        Expected("__exit__", None, None, None),
    ]
    mock = _create_mock(CMMock, "CMNotCPython", expected_calls)
    with mock as ctx:
        actual = ctx

    assert mock.assert_all_calls()
    assert actual is expected, f"\nexpected: {expected}\nactual  : {actual}"


def test_context_manager_as_explicit_none_returns_none():
    expected = None

    expected_calls: List[Expected] = [
        Expected("__enter__").returns_value(None),
        Expected("__exit__", None, None, None),
    ]
    mock = _create_mock(CMMock, "CMExplicitNone", expected_calls)
    with mock as ctx:
        actual = ctx

    assert mock.assert_all_calls()
    assert actual is expected, f"\nexpected: {expected}\nactual  : {actual}"


def test_context_manager_as_raises_error_raises_configured_error():
    # raises_error() never binds a value, so no return is required
    expected = "cannot connect"

    expected_calls: List[Expected] = [
        Expected("__enter__").raises_error(ConnectionError("cannot connect")),
    ]
    mock = _create_mock(CMMock, "CMRaises", expected_calls)
    with pytest.raises(ConnectionError) as ex:
        with mock as _:
            pass
    actual = str(ex.value)

    assert actual == expected, f"\nexpected: {expected}\nactual  : {actual}"
    assert mock.assert_all_calls()


def test_context_manager_direct_enter_without_return_returns_none():
    # only a with statement is checked; a direct __enter__() call keeps the old behaviour
    expected = None

    expected_calls: List[Expected] = [
        Expected("__enter__"),
    ]
    mock = _create_mock(CMMock, "CMDirect", expected_calls)
    actual = mock.__enter__()

    assert mock.assert_all_calls()
    assert actual is expected, f"\nexpected: {expected}\nactual  : {actual}"


def test_context_manager_error_in_context_error_suppressed():
    expected_calls: List[Expected] = [
        Expected("__enter__"),
        Expected("__exit__", TypeError, "whoops", ValueIgnore).returns_value(True),
    ]
    mock = _create_mock(CMMock, "IteratorPasses", expected_calls)
    try:
        with mock:
            raise TypeError("whoops")
    except Exception as e:
        # since True is returned in __exit__, the error will
        # not be raised out of the context manager
        assert str(e) == "this will never be reached"

    assert mock.assert_all_calls()


def test_context_manager_error_in_context_error_raised():
    expected = "error escaped context"
    expected_calls: List[Expected] = [
        Expected("__enter__"),
        Expected("__exit__", TypeError, "error escaped context", ValueIgnore),
    ]
    mock = _create_mock(CMMock, "CMErrorEscapes", expected_calls)
    actual = ""
    try:
        with mock:
            raise TypeError("error escaped context")
    except Exception as ex:
        actual = str(ex)

    assert actual == expected, f"\nexpected: {expected}\nactual  : {actual}"


def test_context_manager_multi_cm_with_error():
    expected = "error escaped context"
    expected_calls1: List[Expected] = [
        Expected("__enter__").returns_mock(),
        # __exit__ not called since MockError was raised
    ]
    expected_calls2: List[Expected] = [
        Expected("__enter__").returns_mock(),
        # __exit__ not called since MockError was raised
    ]
    mock1 = _create_mock(CMMock, "CMMock1", expected_calls1)
    mock2 = _create_mock(CMMock, "CMMock2", expected_calls2)

    with pytest.raises(Exception) as ex:
        with mock1:
            with mock2:
                raise MockError("error escaped context")
    actual = str(ex.value)

    assert actual == expected, f"\nexpected: {expected}\nactual  : {actual}"
    assert mock1.assert_all_calls()
    assert mock2.assert_all_calls()


@pytest.mark.parametrize("implementation_name, version_info, expected", [
    ("unknown", (), DefaultCheckWithAs),
    ("cpython", (3, 11, 15, "final", 0), CPythonCheckWithAs311To313),
    ("cpython", (3, 12, 13, "final", 0), CPythonCheckWithAs311To313),
    ("cpython", (3, 13, 5, "final", 0), CPythonCheckWithAs311To313),
    ("cpython", (3, 14, 7, "final", 0), CPythonCheckWithAs314To315),
    ("cpython", (3, 15, 2, "final", 0), CPythonCheckWithAs314To315),
])
def test_select_with_as_checker_returns_expected_instances(implementation_name, version_info, expected):
    actual = _select_with_as_checker(implementation_name, version_info)

    assert type(actual) is expected, f"\nexpected: {expected}\nactual  : {type(actual)}"


def test_check_with_as_checker_none_frame_returns_false():
    expected = False

    actual = DefaultCheckWithAs().check(None)

    assert actual == expected, f"\nexpected: {expected}\nactual  : {actual}"


class RaisingCheckWithAs(ICheckWithAs):
    def _check(self, code: CodeType, lasti: int) -> bool:
        raise RuntimeError("detection exploded")


def test_check_with_as_checker_error_swallowed():
    # check() must never let a detection error break the test that is using the mock
    expected = False

    frame = sys._getframe()
    actual = RaisingCheckWithAs().check(frame)

    assert actual == expected, f"\nexpected: {expected}\nactual  : {actual}"


def _sample_code():
    pass


@pytest.mark.parametrize("lasti", [
    -1,  # before the first instruction: no current
    len(_sample_code.__code__.co_code),  # after the last instruction: no following
])
def test_check_with_as_checker_lasti_out_of_range_returns_false(lasti: int):
    expected = False

    actual = CPythonCheckWithAs311To313()._check(_sample_code.__code__, lasti)

    assert actual == expected, f"\nexpected: {expected}\nactual  : {actual}"
