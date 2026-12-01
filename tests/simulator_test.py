import sqlite3
import unittest

from bscore.sim_control import Simulation
from bscore.condition import Condition
from bscore.generators import Alternatives, Event, Sequence
from bscore.instructions import SimulationInstruction
from bscore.simulation_payload import SimulationPayload
from bscore.simulator import _simulate_unit
from tests.toy_model import ToyModel, ToyTransition, toy_inc


class SimulatorTest(unittest.TestCase):
    def test_alternatives_embedding_equivalence(self):
        """
        This test shows that alternatives with multiple single operations nested in alternatives is equivalent to
        sequences with single operations nested in alternatives.
        """
        declaration_one = Simulation[ToyModel](
            instructions=[
                SimulationInstruction(
                    conditions=[Condition(lambda x: x.unit.time == 0)],
                    events=Sequence([
                        Event(toy_inc),
                        Alternatives([
                            Alternatives([
                                Event(toy_inc),
                                Event(toy_inc)
                            ]),
                            Sequence([
                                Event(toy_inc),
                                Event(toy_inc)
                            ]),
                            Alternatives([
                                Event(toy_inc),
                                Event(toy_inc)
                            ])
                        ]),
                        Event(toy_inc)
                    ])
                )
            ],
            transition=ToyTransition(),
            end_condition=Condition[ToyModel](lambda x: x.unit.time > 0)
        )
        declaration_two = Simulation[ToyModel](
            instructions=[
                SimulationInstruction(
                    conditions=[Condition(lambda x: x.unit.time == 0)],
                    events=Sequence([
                        Event(toy_inc),
                        Alternatives([
                            Sequence([Event(toy_inc)]),
                            Sequence([Event(toy_inc)]),
                            Sequence([Event(toy_inc), Event(toy_inc)]),
                            Sequence([Event(toy_inc)]),
                            Sequence([Event(toy_inc)])
                        ]),
                        Event(toy_inc)
                    ])
                )
            ],
            transition=ToyTransition(),
            end_condition=Condition[ToyModel](lambda x: x.unit.time > 0)
        )
        configs = [
            declaration_one, declaration_two
        ]

        db1 = sqlite3.connect(":memory:")
        db2 = sqlite3.connect(":memory:")

        ToyModel.init_db_tables(db1)
        ToyModel.init_db_tables(db2)

        _simulate_unit(
            SimulationPayload(
                computational_unit=ToyModel(
                    "one",
                    0
                ),
                operation_history=[]
            ),
            configs[0],
            db1
        )
        _simulate_unit(
            SimulationPayload(
                computational_unit=ToyModel(
                    "two",
                    0
                ),
                operation_history=[]
            ),
            configs[1],
            db2
        )

        value_query = """--sql
            SELECT node, value FROM toys, nodes
            WHERE
                toys.node = nodes.identifier AND
                toys.identifier = nodes.unit AND
                nodes.node_type = 3;
        """

        cur1 = db1.cursor()
        cur2 = db2.cursor()
        cur1.execute(value_query)
        cur2.execute(value_query)

        results1 = cur1.fetchall()
        results2 = cur2.fetchall()
        nodes1 = [row[0] for row in results1]
        nodes2 = [row[0] for row in results2]
        values1 = [row[1] for row in results1]
        values2 = [row[1] for row in results2]

        self.assertListEqual(values1, values2)
        self.assertListEqual(nodes1, nodes2)
