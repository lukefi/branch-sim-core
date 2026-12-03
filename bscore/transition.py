
import sqlite3
from typing import Any, Callable, Optional

from bscore.collected_data import CollectableDataTypes, OpTuple
from bscore.db_utils import NodeType, output_node_to_db
from bscore.model import ComputationalUnit
from bscore.simulation_payload import SimulationPayload


type TransitionFn[T: ComputationalUnit] = Callable[[T, int], OpTuple[T]]


class Transition[T: ComputationalUnit]:
    """ Represents a fundamental process that evolves the state of every simulation unit. """

    __slots__ = ("transition_fn",
                 "parameters",
                 "name",
                 "collected_data",
                 "db_output_state",
                 "db_output_cd",
                 "max_step")

    transition_fn: TransitionFn[T]
    """ Actual evolution function definition. """
    max_step: int
    """ Upper bound of evolution for a single transition step to take. """
    collected_data: CollectableDataTypes
    """ Optional collected data definitions that the transition function collects. """
    name: str
    """ Optional name presentation for transition instance. """
    db_output_state: bool
    """ Flag for outputting the resulted unit state evolved by transition.  """
    db_output_cd: bool
    """ Flag for outputting the collected data instances of transition function. """
    parameters: dict[str, Any]
    """ Mapping of additional parameters for transition function. """

    def __init__(
        self,
        transition_fn: TransitionFn[T],
        max_step: int = 5,
        collected_data: Optional[CollectableDataTypes] = None,
        name: Optional[str] = None,
        db_output_state: bool = False,
        db_output_cd: bool = True,
        **parameters,
    ):
        self.transition_fn = transition_fn
        self.max_step = max_step
        self.parameters = parameters
        self.db_output_state = db_output_state
        self.db_output_cd = db_output_cd
        self.parameters = parameters

        if name is not None:
            self.name = name
        else:
            self.name = transition_fn.__name__

        if collected_data is not None:
            self.collected_data = collected_data
        else:
            self.collected_data = set()

    def __call__(self,
                 payload: SimulationPayload[T],
                 db: Optional[sqlite3.Connection],
                 time_step: int,
                 transition_count: int = 1) -> OpTuple[T]:
        if self.max_step is not None:
            time_step = min(time_step, self.max_step)
        new_state, collected_data = self.transition_fn(payload.unit, time_step, **self.parameters)
        new_state.update_aggregates()

        if db is not None and (self.db_output_state or self.db_output_cd):
            output_node_to_db(db,
                              payload.node_id,
                              self.name,
                              self.parameters,
                              new_state,
                              collected_data,
                              output_state=self.db_output_state,
                              output_cd=self.db_output_cd,
                              transition_count=transition_count,
                              node_type=NodeType.TRANSITION)

        return new_state, collected_data

    def __str__(self) -> str:
        return f"{{transition_fn: {self.transition_fn.__name__}, " \
            f"max_step: {self.max_step}, parameters: {self.parameters}}}"

    def __repr__(self) -> str:
        return f"{{transition_fn: {self.transition_fn.__name__}, " \
            f"max_step: {self.max_step}, parameters: {self.parameters}}}"
