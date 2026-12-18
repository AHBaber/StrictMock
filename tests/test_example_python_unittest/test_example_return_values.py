import unittest
from typing import Any, Optional, Union

from strict_mock import Events, Expected, strict_mock


class SampleClass:
    def method_no_return_specified(self):
        raise NotImplementedError()

    def method_explicit_none(self) -> None:
        raise NotImplementedError()

    def method_explicit_type(self) -> int:
        raise NotImplementedError()

    def method_optional_type(self) -> Optional[int]:
        raise NotImplementedError()

    def method_union_type(self) -> Union[int, str]:
        raise NotImplementedError()

    def method_returns_any(self) -> Any:
        raise NotImplementedError()


class TestExampleReturnValues(unittest.TestCase):
    def test_no_return_specified_returns_any(self):
        cases = [
            (None, [Expected("method_no_return_specified")]),
            (None, [Expected("method_no_return_specified").returns_value(None)]),
            (123, [Expected("method_no_return_specified").returns_value(123)]),
            ("123", [Expected("method_no_return_specified").returns_value("123")]),
        ]
        for expected, expected_calls in cases:
            with self.subTest(expected=expected, expected_calls=expected_calls):
                mock = strict_mock(SampleClass, events=Events(expected_calls))
                actual = mock.method_no_return_specified()

                self.assertEqual(actual, expected, f"\nexpected: {expected}\nactual  : {actual}")
                mock.assert_all_calls()

    def test_explicit_none_returns_none(self):
        cases = [
            [Expected("method_explicit_none")],
            [Expected("method_explicit_none").returns_value(None)]
        ]
        for expected_calls in cases:
            with self.subTest(expected_calls=expected_calls):
                mock = strict_mock(SampleClass, events=Events(expected_calls))
                actual = mock.method_explicit_none()
                self.assertIsNone(actual)
                mock.assert_all_calls()

    def test_method_explicit_type_returns_type(self):
        expected = 37
        expected_calls = Events([
            Expected("method_explicit_type").returns_value(37),
        ])
        mock = strict_mock(SampleClass, events=expected_calls)
        actual = mock.method_explicit_type()

        self.assertEqual(actual, expected, f"\nexpected: {expected}\nactual:  {actual}")
        mock.assert_all_calls()

    def test_method_optional_type_returns_type(self):
        cases = [
            (None, [Expected("method_optional_type")]),
            (None, [Expected("method_optional_type").returns_value(None)]),
            (83, [Expected("method_optional_type").returns_value(83)]),
        ]
        for expected, expected_calls in cases:
            with self.subTest(expected=expected, expected_calls=expected_calls):
                mock = strict_mock(SampleClass, events=Events(expected_calls))
                actual = mock.method_optional_type()
                self.assertEqual(actual, expected, f"\nexpected: {expected}\nactual:  {actual}")
                mock.assert_all_calls()

    def test_method_union_type_returns_type(self):
        cases = [
            (83, [Expected("method_union_type").returns_value(83)]),
            ("abc", [Expected("method_union_type").returns_value("abc")]),
        ]
        for expected, expected_calls in cases:
            with self.subTest(expected=expected, expected_calls=expected_calls):
                mock = strict_mock(SampleClass, events=Events(expected_calls))
                actual = mock.method_union_type()
                self.assertEqual(actual, expected, f"\nexpected: {expected}\nactual:  {actual}")
                mock.assert_all_calls()

    def test_method_returns_any(self):
        cases = [
            (None, [Expected("method_returns_any")]),
            (None, [Expected("method_returns_any").returns_value(None)]),
            (123, [Expected("method_returns_any").returns_value(123)]),
            ("123", [Expected("method_returns_any").returns_value("123")]),
        ]
        for expected, expected_calls in cases:
            with self.subTest(expected=expected, expected_calls=expected_calls):
                mock = strict_mock(SampleClass, events=Events(expected_calls))
                actual = mock.method_returns_any()
                self.assertEqual(actual, expected, f"\nexpected: {expected}\nactual:  {actual}")
                mock.assert_all_calls()
