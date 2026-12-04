import unittest

from strict_mock import Events, Expected, strict_mock


class TestExampleMethods(unittest.TestCase):
    def test_strict_mock_methods_successful_call(self):
        # once the expected_calls is set, then the tests will pass
        class Successful:
            def method1(self):
                pass

            def method2(self, a: int, b: str):
                pass

        expected_calls = Events([
            Expected("method1"),
            Expected("method2", 5, "abc"),
        ])

        mock = strict_mock(Successful, "Successful", expected_calls)
        mock.method1()
        mock.method2(5, "abc")

        mock.assert_all_calls()

    def test_strict_mock_methods_method_raises_error(self):
        # you can choose to have a method raise an error instead.
        class MethodRaises:
            def method_raises(self):
                pass

        expected = "boom"
        expected_calls = Events([
            Expected("method_raises").raises_error(ValueError("boom")),
        ])

        mock = strict_mock(MethodRaises, "MethodRaises", expected_calls)
        with self.assertRaises(ValueError) as ex:
            mock.method_raises()
        actual = str(ex.exception)

        self.assertEqual(actual, expected, f"\nexpected: {expected}\nactual  : {actual}")
        mock.assert_all_calls()

    def test_strict_mock_methods_method_with_return_raises_error(self):
        # you can choose to have a method raise an error instead.
        class MethodRaises:
            def method_returns_raises(self):
                pass

        expected = "boom"
        expected_calls = Events([
            Expected("method_returns_raises").raises_error(ValueError("boom")),
        ])

        mock = strict_mock(MethodRaises, "MethodRaises", expected_calls)
        with self.assertRaises(ValueError) as ex:
            mock.method_returns_raises()
        actual = str(ex.exception)

        self.assertEqual(actual, expected, f"\nexpected: {expected}\nactual  : {actual}")
        mock.assert_all_calls()

    def test_strict_mock_methods_with_defaults_successful_call(self):
        # if defaults are used in the called methods, then they do not appear in the
        # Expected list either
        # if the value appears in the called method, it needs to be in the Expected
        # list as well, even if the value is same as the default

        class Successful:
            def method1(self, a: int = 5):
                pass

            def method2(self, a: int, b: str = "abc"):
                pass

        expected_calls = Events([
            Expected("method1"),
            Expected("method1", 8),
            Expected("method1", 5),
            Expected("method2", 5),
            Expected("method2", 6, "abc"),
            Expected("method2", 7, "def"),
        ])

        mock = strict_mock(Successful, "Successful", expected_calls)
        mock.method1()
        mock.method1(8)
        mock.method1(5)
        mock.method2(5)
        mock.method2(6, "abc")
        mock.method2(7, "def")

        mock.assert_all_calls()
