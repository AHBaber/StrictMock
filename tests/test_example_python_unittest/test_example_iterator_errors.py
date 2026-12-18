import unittest
from typing import Iterable

from strict_mock import Events, MockIteratorError, strict_mock


class Iterator(Iterable):
    def __init__(self, start: int, stop: int):
        raise Exception("Iterator.__init__() should have been overridden by the mock")

    def __iter__(self):
        raise Exception("Iterator.__iter__() should have been overridden by the mock")

    def __next__(self):
        raise Exception("Iterator.__next__() should have been overridden by the mock")


class TestExampleIteratorErrors(unittest.TestCase):
    def test_iterator_no_expected_raises_error(self):
        expected = (
            'StrictMock: NoExpected Discrepancies\n'
            'Data Length\n'
            '    expected: 0\n'
            '    actual  : 1\n'
            'Extra          0: Actual("__next__")\n'
            '                      fix: Expected("__next__")\n\n'
        )
        expected_calls = Events([])
        mock = strict_mock(Iterator, "NoExpected", expected_calls)
        with self.assertRaises(MockIteratorError) as ex:
            for n in mock:
                pass
        actual = str(ex.exception)
        self.assertEqual(actual, expected, f"\nexpected: {expected}\nactual  : {actual}")
        mock.assert_all_calls()
