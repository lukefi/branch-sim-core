import unittest

from bscore.collected_data import OpTuple
from bscore.condition import Condition, PostCondition
from bscore.generators import Alternatives, Sequence, Event
from bscore.simulation_payload import SimulationPayload
from bscore.treatment import Treatment
from tests.toy_model import ToyModel


class ConditionTest(unittest.TestCase):
    def test_condition_combinations(self):

        @Condition[ToyModel]
        def c2(x: SimulationPayload[ToyModel]) -> bool:
            return x.unit.value < 5

        c1 = Condition[ToyModel](lambda x: x.unit.time >= 2)

        c_and = c1 & c2
        c_or = c1 | c2
        not_c = ~c1

        self.assertTrue(c_and(SimulationPayload(ToyModel("", 4, 2))))
        self.assertFalse(c_and(SimulationPayload(ToyModel("", 4, 1))))
        self.assertFalse(c_and(SimulationPayload(ToyModel("", 5, 2))))
        self.assertFalse(c_and(SimulationPayload(ToyModel("", 6, 1))))

        self.assertTrue(c_or(SimulationPayload(ToyModel("", 4, 3))))
        self.assertTrue(c_or(SimulationPayload(ToyModel("", 3, 1))))
        self.assertTrue(c_or(SimulationPayload(ToyModel("", 6, 5))))
        self.assertFalse(c_or(SimulationPayload(ToyModel("", 6, 1))))

        self.assertTrue(not_c(SimulationPayload(ToyModel("", 4, 1))))
        self.assertFalse(not_c(SimulationPayload(ToyModel("", 4, 2))))
        self.assertFalse(not_c(SimulationPayload(ToyModel("", 4, 3))))

    def test_condition_checking(self):
        def _step(x: ToyModel) -> OpTuple[ToyModel]:
            computational_unit = x
            computational_unit.value += 1
            return computational_unit, []

        step = Treatment(_step, "step")

        generator = Alternatives[ToyModel]([
            Sequence([
                Event(step, preconditions=[Condition[ToyModel](lambda x: x.unit.value <= 2)]),
                Event(step, preconditions=[Condition[ToyModel](lambda x: x.unit.value >= 2)]),
                Event(step, postconditions=[PostCondition[ToyModel](lambda x, _: x.unit.value == 4)]),
            ]),
            Sequence([
                Event(step, preconditions=[Condition[ToyModel](lambda x: x.unit.value < 2)]),
                Event(step, preconditions=[Condition[ToyModel](lambda x: x.unit.value >= 2)]),
                Event(step, postconditions=[PostCondition[ToyModel](lambda x, _: x.unit.value == 3)]),
            ]),
            Sequence([
                Event(step, postconditions=[PostCondition[ToyModel](lambda x, _: x.unit.value == 2)]),
                Event(step, postconditions=[PostCondition[ToyModel](lambda x, _: x.unit.value < 5)]),
            ]),
            Event(step, preconditions=[Condition[ToyModel](lambda _: True)]),
            Event(step, preconditions=[Condition[ToyModel](lambda _: False)]),
            Event(step, postconditions=[PostCondition[ToyModel](lambda _1, _2: True)]),
            Event(step, postconditions=[PostCondition[ToyModel](lambda _1, _2: False)]),
        ])

        result: list[SimulationPayload[ToyModel]] = []
        result.extend(generator.evaluate(SimulationPayload(
            computational_unit=ToyModel("", 1),
            operation_history=[])))

        self.assertEqual(len(list(result)), 4)
        self.assertEqual(result[0].unit.value, 4)
        self.assertEqual(result[1].unit.value, 3)
        self.assertEqual(result[2].unit.value, 2)
        self.assertEqual(result[3].unit.value, 2)
