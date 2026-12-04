import unittest

from bscore.collected_data import OpTuple
from bscore.condition import Condition, InterpolationType
from bscore.simulation_payload import SimulationPayload
from bscore.transition import Transition
from tests.toy_model import ToyModel


def toy_transition_fn(unit: ToyModel, time_step: int) -> OpTuple[ToyModel]:
    unit.value += 2 * time_step
    unit.time += time_step

    return unit, []


class InterpolationTest(unittest.TestCase):

    def test_transition_mode(self):

        unit = ToyModel("test", 1)
        payload = SimulationPayload(unit)
        transition = Transition[ToyModel](toy_transition_fn,
                                          20,
                                          name="Toy Transition",
                                          db_output_state=False,
                                          db_output_cd=False)
        condition = Condition[ToyModel](lambda x: x.unit.value > 5,
                                        name="Toy Condition",
                                        interpolation_type=InterpolationType.TRANSITION)

        (unit, _), transition_count = transition(payload, None, 10, condition=condition)

        self.assertEqual(unit.value, 7)
        self.assertEqual(unit.time, 3)
        self.assertEqual(transition_count, 3)

    def test_linear_mode(self):

        unit = ToyModel("test", 1)
        payload = SimulationPayload(unit)
        transition = Transition[ToyModel](toy_transition_fn,
                                          20,
                                          name="Toy Transition",
                                          db_output_state=False,
                                          db_output_cd=False)
        condition = Condition[ToyModel](lambda x: x.unit.value > 5,
                                        name="Toy Condition",
                                        interpolation_type=InterpolationType.LINEAR,
                                        interpolated_attributes={"value"})

        (unit, _), transition_count = transition(payload, None, 10, condition=condition)

        self.assertEqual(unit.value, 7)
        self.assertEqual(unit.time, 3)
        self.assertEqual(transition_count, 1)
