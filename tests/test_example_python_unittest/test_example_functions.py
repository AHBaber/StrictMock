import unittest
from typing import Any

from strict_mock import Events, Expected, strict_mock


class TestExampleFunctions(unittest.TestCase):
    def test_strict_mock_functions_successful_call(self):
        # once the expected_calls is set, then the tests will pass
        def function1():
            pass

        def function2(a: int, b: str):
            pass

        expected_calls1 = Events([
            Expected("__call__"),
        ])
        expected_calls2 = Events([
            Expected("__call__", 5, "abc"),
        ])

        mock1 = strict_mock(function1, "Successful", expected_calls1)
        mock2 = strict_mock(function2, "Successful", expected_calls2)
        mock1()
        mock2(5, "abc")

        mock1.assert_all_calls()
        mock2.assert_all_calls()

    def test_strict_mock_functions_method_raises_error(self):
        # you can choose to have a method raise an error instead.
        def method_raises(self):
            pass

        expected = "boom"
        expected_calls = Events([
            Expected("__call__").raises_error(ValueError("boom")),
        ])

        mock = strict_mock(method_raises, "MethodRaises", expected_calls)
        with self.assertRaises(ValueError) as ex:
            mock()
        actual = str(ex.exception)

        self.assertEqual(actual, expected, f"\nexpected: {expected}\nactual  : {actual}")
        mock.assert_all_calls()

    def test_strict_mock_functions_with_defaults_successful_call(self):
        # if defaults are used in the called methods, then they do not appear in the
        # Expected list either
        # if the value appears in the called method, it needs to be in the Expected
        # list as well, even if the value is same as the default

        def method1(a: int = 5):
            pass

        def method2(a: int, b: str = "abc"):
            pass

        expected_calls1 = Events([
            Expected("__call__"),
            Expected("__call__", 8),
            Expected("__call__", 5),
        ])

        expected_calls2 = Events([
            Expected("__call__", 5),
            Expected("__call__", 6, "abc"),
            Expected("__call__", 7, "def"),
        ])

        mock1 = strict_mock(method1, "Successful1", expected_calls1)
        mock1()
        mock1(8)
        mock1(5)

        mock2 = strict_mock(method2, "Successful2", expected_calls2)
        mock2(5)
        mock2(6, "abc")
        mock2(7, "def")

        mock1.assert_all_calls()
        mock2.assert_all_calls()

    def test_strict_mock_functions_with_pos_and_kwargs(self):
        def function_pk(a: int, *args: Any, b: int, **kwargs: Any):
            pass

        expected_calls = Events([
            Expected("__call__", 1, 2, 3, 4, b=5, c=6, d=7),
        ])
        mock = strict_mock(function_pk, "Mock_function_pk", expected_calls)

        mock(1, 2, 3, 4, b=5, c=6, d=7)

        mock.assert_all_calls()
