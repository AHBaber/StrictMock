import dis
import sys
from abc import ABC, abstractmethod
from functools import lru_cache
from types import CodeType, FrameType
from typing import Any, Callable, Dict, Optional, Tuple

from ..analysis import (MockContextManagerError, MockError, Param, ParamIgnore,
                        ParamList, TypeData)

_Instruction = Optional[dis.Instruction]


@lru_cache(maxsize=1024)
def _call_site(code: CodeType, lasti: int) -> Tuple[_Instruction, _Instruction, _Instruction]:
    """Return the instructions before, at, and after ``lasti`` in ``code``.

    ``lasti`` may point into the inline cache entries that follow an instruction,
    so the last instruction at or before it is used. The result is cached per call
    site, so the bytecode is only read once for each ``with`` statement.
    """
    prev = current = following = None
    for ins in dis.get_instructions(code):
        if ins.offset <= lasti:
            prev, current = current, ins
        else:
            following = ins
            break
    return prev, current, following


class ICheckWithAs(ABC):
    """Detects whether the caller of ``__enter__`` binds the result with ``with ... as``.

    ``check`` never raises: a missing frame or any error during detection returns
    ``False``, so the check is skipped rather than reporting a false error.
    """

    def check(self, frame: Optional[FrameType]) -> bool:
        if frame is None:
            return False
        try:
            return self._check(frame.f_code, frame.f_lasti)
        except Exception:  # never let detection break a test
            return False

    @abstractmethod
    def _check(self, code: CodeType, lasti: int) -> bool:
        pass  # pragma: no cover


class DefaultCheckWithAs(ICheckWithAs):
    """Used for interpreters and versions whose bytecode is not recognized; the check is skipped."""

    def _check(self, code: CodeType, lasti: int) -> bool:
        return False


class CPythonCheckWithAs311To313(ICheckWithAs):
    """CPython 3.11 - 3.13: a with block is entered via ``BEFORE_WITH``."""

    def _check(self, code: CodeType, lasti: int) -> bool:
        # the instruction after the __enter__ call is POP_TOP when there is no "as" target,
        # and anything else (STORE_FAST, STORE_GLOBAL, LOAD_FAST for "as obj.attr", ...) when there is
        # direct __enter__() calls and ExitStack.enter_context() do not match _opname_logic, so they are skipped
        prev, current, following = _call_site(code, lasti)
        if current is None or following is None:
            return False  # pragma: no cover
        return self._opname_logic(current, prev) and following.opname != "POP_TOP"

    def _opname_logic(self, current: dis.Instruction, prev: Optional[dis.Instruction]) -> bool:
        return current.opname == "BEFORE_WITH"  # pragma: no cover


class CPythonCheckWithAs314To315(CPythonCheckWithAs311To313):
    """CPython 3.14 - 3.15: ``BEFORE_WITH`` was removed; ``LOAD_SPECIAL`` loads ``__enter__``, then ``CALL`` runs it."""

    def _opname_logic(self, current: dis.Instruction, prev: Optional[dis.Instruction]) -> bool:
        # requiring LOAD_SPECIAL keeps a direct mock.__enter__() call (LOAD_ATTR, CALL) from matching
        return current.opname == "CALL" and prev is not None and prev.opname == "LOAD_SPECIAL"


@lru_cache(1)
def _select_with_as_checker(implementation_name: str, version_info) -> ICheckWithAs:
    """Return the checker for this interpreter; detection reads CPython bytecode, so others skip the check."""
    if implementation_name == "cpython":
        if (3, 11) <= version_info < (3, 14):
            return CPythonCheckWithAs311To313()
        elif (3, 14) <= version_info < (3, 16):
            return CPythonCheckWithAs314To315()
    return DefaultCheckWithAs()


def cm_enter(mock) -> Any:
    """Record a ``__enter__`` call and return its configured value.

    Wired in as the mock's ``__enter__`` when the spec is a context manager.
    When the caller binds the result with ``with mock as ctx:``, the matching
    ``Expected`` must use ``returns_value()`` or ``returns_mock()``; otherwise
    ``ctx`` would silently be ``None`` and the failure would surface later.
    """
    pl = ParamList([Param("self")])
    td = TypeData("__enter__", mock._check_type, pl)
    mock._events._set_error_type(MockContextManagerError)

    checker = _select_with_as_checker(sys.implementation.name, sys.version_info)
    if checker.check(sys._getframe(1)):
        td.require_return(
            '"with ... as" uses the return value; add .returns_mock() or .returns_value()',
            f'Expected("__enter__").returns_mock("{mock._name}")',
        )
    return mock._events.add_actual(mock, "__enter__", td)


def cm_exit(mock, exc_type, exc_val, exc_tb) -> Optional[bool]:
    """Record a ``__exit__`` call and return whether the exception is suppressed.

    ``exc_val`` is converted to its string form before matching. If the context is
    exiting because of a StrictMock error, the call is not recorded (returning
    False) to avoid cascading error reports in nested context managers.

    Returns:
        The configured return value: True suppresses the exception, False (the
        default) lets it propagate.
    """
    # this check prevents us from recursively adding errors lines
    # in the event we have nested context managers
    if isinstance(exc_val, MockError):
        return False
    # in the event an error has been raised, it is converted to a string for simplicity in testing
    # trivia: Error types do not support __eq__
    val = str(exc_val) if exc_val is not None else None
    pl = ParamList([
        Param("exc_type", Optional[Any]),
        Param("exc_val", Optional[str]),
        ParamIgnore("exc_tb"),
    ])
    pl.add_return_type(Optional[bool])
    td = TypeData("__exit__", mock._check_type, pl)
    mock._events._set_error_type(MockContextManagerError)

    return mock._events.add_actual(mock, "__exit__", td, exc_type, val, exc_tb)


cm_dunders: Dict[str, Callable] = {
    "__enter__": cm_enter,
    "__exit__": cm_exit,
}
