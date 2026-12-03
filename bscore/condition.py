from collections.abc import Callable
from enum import Enum
from typing import Optional, Sequence

from bscore.collected_data import CollectedData
from bscore.model import ComputationalUnit
from bscore.simulation_payload import SimulationPayload


type Predicate[T] = Callable[[T], bool]
type PostPredicate[T] = Callable[[T, Sequence[CollectedData]], bool]


class InterpolationType(Enum):
    NO_INTERPOLATION = 0
    LINEAR = 1
    TRANSITION = 2


class Condition[T: ComputationalUnit]:
    __slots__ = (
        "predicate",
        "name",
        "time_points",
        "relative_time_points",
        "interpolation_type",
        "interpolated_attributes",
        "interpolation_resolution"
    )

    predicate: Predicate[SimulationPayload[T]]
    name: str
    time_points: set[int]
    relative_time_points: set[int]
    interpolation_type: InterpolationType
    interpolated_attributes: set[str]
    interpolation_resolution: int

    def __init__(self,
                 predicate: Predicate[SimulationPayload[T]],
                 name: Optional[str] = None,
                 time_points: Optional[set[int]] = None,
                 relative_time_points: Optional[set[int]] = None,
                 interpolation_type: InterpolationType = InterpolationType.NO_INTERPOLATION,
                 interpolated_attributes: set[str] | None = None,
                 interpolation_resolution: int = 1) -> None:

        self.predicate = predicate
        self.interpolation_type = interpolation_type
        self.interpolation_resolution = interpolation_resolution

        if name is None:
            self.name = predicate.__name__
        else:
            self.name = name

        if time_points is not None:
            self.time_points = time_points
        else:
            self.time_points = set()

        if relative_time_points is not None:
            self.relative_time_points = relative_time_points
        else:
            self.relative_time_points = set()

        if interpolated_attributes is not None:
            self.interpolated_attributes = interpolated_attributes
        else:
            self.interpolated_attributes = set()

    def __repr__(self) -> str:
        return self.name

    def __str__(self) -> str:
        return self.name

    def __call__(self, subject: SimulationPayload[T]) -> bool:
        return self.predicate(subject)

    def __and__(self, other: "Condition[T]") -> "Condition[T]":
        return Condition(lambda x: self.predicate(x) and other.predicate(x),
                         time_points=self.time_points | other.time_points)

    def __or__(self, other: "Condition[T]") -> "Condition[T]":
        return Condition(lambda x: self.predicate(x) or other.predicate(x),
                         time_points=self.time_points | other.time_points)

    def __invert__(self) -> "Condition[T]":
        return Condition(lambda x: not self.predicate(x), time_points=self.time_points)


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
