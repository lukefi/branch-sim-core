"""
This module contains a collection of util functions and dummy payload functions for test cases
"""
import unittest
from typing import Any
from collections.abc import Callable

from bscore.model import ComputationalUnit
from bscore.simulation_payload import SimulationPayload


class ConverterTestSuite(unittest.TestCase):
    def run_with_test_assertions(self, assertions: list[tuple], fn: Callable):
        for case in assertions:
            result = fn(*case[0])
            self.assertEqual(case[1], result)


def raises(x: Any) -> None:
    raise Exception("Run failure")


def identity(x: Any) -> Any:
    return x


def none(x: Any) -> None:
    return None


def collect_results[T: ComputationalUnit](payloads: list[SimulationPayload[T]]) -> list[T]:
    return list(map(lambda payload: payload.unit, payloads))
