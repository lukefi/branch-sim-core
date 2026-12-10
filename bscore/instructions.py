import sqlite3
from typing import Generator, Optional
from typing import Sequence as Sequence_

from bscore.condition import Condition
from bscore.generators import Alternatives, EventGenerator, EventGeneratorBase, Sequence
from bscore.model import ComputationalUnit
from bscore.simulation_payload import SimulationPayload



class SimulationInstruction[T: ComputationalUnit]:
    """ Class for hold a collection of varying simulation events. """
    __slots__ = ("conditions", "events")

    conditions: Sequence_[Condition[T]]
    """ Sequence of conditions for the events in a instruction. """
    events: EventGenerator[T]
    """ Collection of varying events or event generators. """

    def __init__(self, events: EventGenerator[T] | list[EventGeneratorBase] | set[EventGeneratorBase],
                 conditions: Optional[Sequence_[Condition[T]]] = None) -> None:
        if isinstance(events, EventGenerator):
            self.events = events
        elif isinstance(events, list):
            self.events = Sequence(events)
        elif isinstance(events, set):
            self.events = Alternatives(list(events))
        if conditions is not None:
            self.conditions = conditions
        else:
            self.conditions = []

    def time_points(self, start_time: int) -> set[int]:
        """ Resolves the union set of condition absolute and relative time points
        
        :params start_time: Absolute starting time of simulation

        Returns a unique set of absolute time points
        """
        return set().union(*[condition.time_points |
                             set(map(lambda t: t + start_time,
                                     condition.relative_time_points)) for condition in self.conditions])

    def evaluate(self,
                 payload: SimulationPayload[T],
                 db: sqlite3.Connection | None = None,
                 node: int = 0) -> Generator[SimulationPayload[T]]:
        """ Evaluation of instruction events
        
        :param payload: Simulation execution time state.
        :param db: Database connection.
        :param node: Current node branch identifier.
        """
        yield from self.events.evaluate(payload, db, node)
