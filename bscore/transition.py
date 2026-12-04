
from copy import copy
import functools
import sqlite3
from typing import Any, Callable, Optional

from bscore.collected_data import CollectableDataTypes, OpTuple
from bscore.condition import Condition, InterpolationType
from bscore.db_utils import NodeType, output_node_to_db
from bscore.model import ComputationalUnit
from bscore.simulation_payload import SimulationPayload


type TransitionFn[T: ComputationalUnit] = Callable[[T, int], OpTuple[T]]


class Transition[T: ComputationalUnit]:

    __slots__ = ("transition_fn",
                 "parameters",
                 "name",
                 "collected_data",
                 "db_output_state",
                 "db_output_cd",
                 "max_step")

    transition_fn: TransitionFn[T]
    parameters: dict[str, Any]
    name: str
    collected_data: CollectableDataTypes
    db_output_state: bool
    db_output_cd: bool
    max_step: int

    def __init__(self,
                 transition_fn: TransitionFn[T],
                 max_step: int = 5,
                 collected_data: Optional[CollectableDataTypes] = None,
                 name: Optional[str] = None,
                 db_output_state: bool = False,
                 db_output_cd: bool = True,
                 **parameters):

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
                 transition_count: int = 1,
                 condition: Condition[T] | None = None) -> tuple[OpTuple[T], int]:

        if self.max_step is not None:
            time_step = min(time_step, self.max_step)

        if (condition is not None and condition.interpolation_type !=
                InterpolationType.NO_INTERPOLATION and condition.interpolation_resolution < time_step):
            before = copy(payload)

            new_state, collected_data = self.transition_fn(payload.unit, time_step, **self.parameters)
            new_state.update_aggregates()

            # TRANSITION
            if condition.interpolation_type == InterpolationType.TRANSITION:
                if condition(SimulationPayload(new_state, before.operation_history, before.node_id)):
                    new_state, collected_data = self.transition_fn(before.unit,
                                                                   condition.interpolation_resolution,
                                                                   **self.parameters)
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
                    transition_count += 1

                    while not condition(SimulationPayload(new_state, before.operation_history, before.node_id)):
                        new_state, collected_data = self.transition_fn(new_state,
                                                                       condition.interpolation_resolution,
                                                                       **self.parameters)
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
                        transition_count += 1

                else:  # Condition not met, don't interpolate

                    # TODO: Should there be some additional heuristic to check if the condition
                    # *would* have been true at some point during the transition?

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
                    transition_count += 1

            # LINEAR
            elif condition.interpolation_type == InterpolationType.LINEAR:
                # Always interpolate, check conditions on approximation

                def continuous_int(time: int, slope: float, intercept: float) -> int:
                    return int(slope * time + intercept)

                def continuous_float(time: int, slope: float, intercept: float) -> float:
                    return slope * time + intercept

                def step[V](time: int, step_time: float, before_value: V, after_value: V) -> V:
                    return before_value if time < step_time else after_value

                after = copy(SimulationPayload(new_state, payload.operation_history, payload.node_id))

                attrs: dict[str, Callable[[int], Any]] = {}
                for attribute_name in condition.interpolated_attributes:
                    attr_before = getattr(before.unit, attribute_name)
                    attr_after = getattr(after.unit, attribute_name)

                    if isinstance(attr_before, int):
                        attrs[attribute_name] = functools.partial(continuous_int,
                                                                  slope=(attr_after - attr_before) / time_step,
                                                                  intercept=attr_before)
                    elif isinstance(attr_before, float):
                        attrs[attribute_name] = functools.partial(continuous_float,
                                                                  slope=(attr_after - attr_before) / time_step,
                                                                  intercept=attr_before)

                    else:
                        attrs[attribute_name] = functools.partial(step,
                                                                  step_time=time_step / 2,
                                                                  before_value=attr_before,
                                                                  after_value=attr_after)

                t = condition.interpolation_resolution
                new_payload = copy(before)
                for name, interpolation in attrs.items():
                    setattr(new_payload.unit, name, interpolation(t))
                new_payload.unit.time += t
                new_payload.unit.update_aggregates()

                while t < time_step:
                    if condition(new_payload):
                        # Actual transition to interpolated time point
                        new_state, new_collected_data = self.transition_fn(before.unit,
                                                                           t,
                                                                           **self.parameters)
                        new_state.update_aggregates()

                        if db is not None and (self.db_output_state or self.db_output_cd):
                            output_node_to_db(db,
                                              payload.node_id,
                                              self.name,
                                              self.parameters,
                                              new_state,
                                              new_collected_data,
                                              output_state=self.db_output_state,
                                              output_cd=self.db_output_cd,
                                              transition_count=transition_count,
                                              node_type=NodeType.TRANSITION)

                        return (new_state, new_collected_data), transition_count

                    t = min(t + condition.interpolation_resolution, time_step)

                    for name, interpolation in attrs.items():
                        setattr(new_payload.unit, name, interpolation(t))
                    new_payload.unit.time = before.unit.time + t
                    new_payload.unit.update_aggregates()

                # Condition was not met or would be met at the last interpolation interval
                # -> return original `after` state

                return (after.unit, collected_data), transition_count

        else:  # No interpolation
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
            transition_count += 1

        return (new_state, collected_data), transition_count - 1

    def __str__(self) -> str:
        return f"{{transition_fn: {self.transition_fn.__name__}, " \
            f"max_step: {self.max_step}, parameters: {self.parameters}}}"

    def __repr__(self) -> str:
        return f"{{transition_fn: {self.transition_fn.__name__}, " \
            f"max_step: {self.max_step}, parameters: {self.parameters}}}"
