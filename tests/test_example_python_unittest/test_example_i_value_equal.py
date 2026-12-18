import unittest
from uuid import uuid4

from strict_mock import Events, Expected, IValueEqual, strict_mock


class PoorlyImplemented:
    def __init__(self, a: int):
        self.a = a
        self.not_predictable = uuid4()

    def __eq__(self, other) -> bool:
        if not isinstance(other, PoorlyImplemented):
            return False
        if self.a != other.a or self.not_predictable != other.not_predictable:
            return False
        return True

    def __repr__(self):
        return f"PoorlyImplemented({self.a})"


class PIEqual(IValueEqual):
    def __init__(self, a: int):
        self.a = a

    def __eq__(self, other) -> bool:
        if not isinstance(other, PoorlyImplemented):
            return False
        if self.a != other.a:
            return False
        return True

    def __repr__(self):
        return f"{type(self).__name__}({self.a})"


class TestExampleIValueEqual(unittest.TestCase):
    def test_i_value_equal_returns_expected_value(self):
        def function(a: int, pi: PoorlyImplemented) -> bool:
            raise NotImplementedError()

        expected = True
        expected_calls = Events([
            Expected("__call__", 7, PIEqual(12)).returns_value(True),
        ])
        mock = strict_mock(function, events=expected_calls)
        actual = mock(7, PoorlyImplemented(12))

        self.assertEqual(actual, expected, f"\nexpected: {expected}\nactual  : {actual}")
        mock.assert_all_calls()
