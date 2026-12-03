from collections.abc import Callable
from functools import lru_cache
from typing import Optional, Sequence

from bscore.collected_data import CollectedData
from bscore.model import ComputationalUnit
from bscore.simulation_payload import SimulationPayload


type Predicate[T] = Callable[[T], bool]
type PostPredicate[T] = Callable[[T, Sequence[CollectedData]], bool]


class Condition[T: ComputationalUnit]:
    __slots__ = ("predicate", "name", "_time_points", "_relative_time_points")

    predicate: Predicate[SimulationPayload[T]]
    name: str
    _time_points: set[int]
    _relative_time_points: set[int]

    def __init__(self,
                 predicate: Predicate[SimulationPayload[T]],
                 name: Optional[str] = None,
                 time_points: Optional[set[int]] = None,
                 relative_time_points: Optional[set[int]] = None) -> None:
        self.predicate = predicate

        if name is None:
            self.name = predicate.__name__
        else:
            self.name = name

        if time_points is not None:
            self._time_points = time_points
        else:
            self._time_points = set()

        if relative_time_points is not None:
            self._relative_time_points = relative_time_points
        else:
            self._relative_time_points = set()

    def __repr__(self) -> str:
        return self.name

    def __str__(self) -> str:
        return self.name

    def __call__(self, subject: SimulationPayload[T]) -> bool:
        return self.predicate(subject)

    def __and__(self, other: "Condition[T]") -> "Condition[T]":
        return Condition(lambda x: self.predicate(x) and other.predicate(x),
                         time_points=self._time_points | other._time_points)

    def __or__(self, other: "Condition[T]") -> "Condition[T]":
        return Condition(lambda x: self.predicate(x) or other.predicate(x),
                         time_points=self._time_points | other._time_points)

    def __invert__(self) -> "Condition[T]":
        return Condition(lambda x: not self.predicate(x), time_points=self._time_points)

    @lru_cache()
    def time_points(self, start_time: int) -> set[int]:
        return self._time_points | set(map(lambda t: t + start_time, self._relative_time_points))


class PostCondition[T:ComputationalUnit]:
    __slots__ = ("predicate", "name")

    predicate: PostPredicate[SimulationPayload[T]]
    name: str

    def __init__(self,
                 predicate: PostPredicate[SimulationPayload[T]],
                 name: str | None = None):
        self.predicate = predicate
        if name is None:
            self.name = predicate.__name__
        else:
            self.name = name

    def __repr__(self) -> str:
        return self.name

    def __str__(self) -> str:
        return self.name

    def __call__(self, unit: SimulationPayload[T], cd: Sequence[CollectedData]) -> bool:
        return self.predicate(unit, cd)

    def __and__(self, other: "PostCondition[T]") -> "PostCondition[T]":
        return PostCondition(lambda unit, cd: self.predicate(unit, cd) and other.predicate(unit, cd))

    def __or__(self, other: "PostCondition[T]") -> "PostCondition[T]":
        return PostCondition(lambda unit, cd: self.predicate(unit, cd) or other.predicate(unit, cd))
