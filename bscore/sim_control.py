from dataclasses import dataclass
from typing import Sequence

from bscore.collected_data import CollectableDataTypes
from bscore.condition import Condition
from bscore.initialization import Initialization
from bscore.instructions import SimulationInstruction
from bscore.model import ComputationalUnit
from bscore.preop import PreprocessingOperation
from bscore.transition import Transition
from bscore.treatment import TreatmentFn


@dataclass(slots=True)
class Preprocessing[T:ComputationalUnit]:
    """ Control configuration class for the presimulation process. """
    operations: Sequence[PreprocessingOperation[T]]
    """ Preprocessing operations defined as sequence of preprocessing operation instances. """


@dataclass(slots=True)
class Updating[T: ComputationalUnit]:
    """ Control configuration class for updating process.
    
        Updating is a process of transitioning the unit state to its target time \ 
        commonly shared between computational units.
    """
    target_time: int
    """ Absolute target time point to transition the unit into. """
    transition: Transition[T]
    """ Common evolution definition for unit states used to perform the update. """
    initialization: Initialization[T] | None
    """ Optional initialization for units before the actual updateing process. """
    output_treatment_state: bool
    """ Flag for outputting the unit state to database. """
    output_treatment_cd: bool
    """ Flag for outputting the collected data to database. """

    def __init__(self,
                 target_time: int,
                 transition: Transition[T],
                 *,
                 output_treatment_state: bool = True,
                 output_treatment_cd: bool = True,
                 initialization: Initialization[T] | None = None) -> None:
        self.target_time = target_time
        self.transition = transition
        self.initialization = initialization
        self.output_treatment_state = output_treatment_state
        self.output_treatment_cd = output_treatment_cd


@dataclass(slots=True)
class Resimulation[T: ComputationalUnit]:
    """ Control configuration class for schedule resimulation process.
    
        The motivation for resimulation is to generate again the same event paths of explicitely selected schedules.
        This is done for storing a greater amount of data after each treatment call \
            from the resulting resimulated unit state.

        The amount of data written is configured with the output data flags in the class.
    """
    transition: Transition[T]
    """ Common evolution definition used in resimulation to transition unit states. """
    schedules_file: str
    """ File path holding the schedule information. """
    initialization: Initialization[T] | None
    """ Optional initialization for a unit before the actual resimulation.  """
    treatment_map: dict[str, TreatmentFn[T]]
    """ Defined mapping of treatment functions used to get the corresponding treatment for schedule node. """
    collected_data: CollectableDataTypes
    """ Collected datas gathered by treatment functions for resimulation output. """
    output_treatment_state: bool
    """ Flag for outputting unit states to database. """
    output_treatment_cd: bool
    """ Flag for outputting collected datas to database. """

    def __init__(self,
                 transition: Transition[T],
                 schedules_file: str,
                 initialization: Initialization[T] | None = None,
                 *,
                 treatment_map: dict[str, TreatmentFn[T]] | None = None,
                 collected_data: CollectableDataTypes | None = None,
                 output_treatment_state: bool = True,
                 output_treatment_cd: bool = True,
                 ) -> None:
        self.transition = transition
        self.schedules_file = schedules_file
        if treatment_map is None:
            self.treatment_map = {}
        else:
            self.treatment_map = treatment_map
        if collected_data is None:
            self.collected_data = set()
        else:
            self.collected_data = collected_data
        self.output_treatment_state = output_treatment_state
        self.output_treatment_cd = output_treatment_cd
        self.initialization = initialization


@dataclass(slots=True)
class Simulation[T: ComputationalUnit]:
    """ Control configuration for the simulation process.
    
    Simulation is a process of generating alternative event paths for each computational unit.
    """
    instructions: Sequence[SimulationInstruction[T]]
    """ Simulation instruction instances that define the alternative simulation recipes. """
    transition: Transition[T]
    """ Common evolution definition of unit state transition. """
    initialization: Initialization[T] | None
    """ Optional initialization for a unit before the actual simulation. """
    end_condition: Condition[T]
    """ Condition for stopping the overall simulation. """
    collected_data: CollectableDataTypes
    """ Definition of all possible data types that are collected amoung the simulation process. """

    def __init__(self,
                 instructions: Sequence[SimulationInstruction[T]],
                 transition: Transition[T],
                 end_condition: Condition[T],
                 initialization: Initialization[T] | None = None):
        self.instructions = instructions
        self.transition = transition
        self.end_condition = end_condition
        self.initialization = initialization
        self._determine_collected_data_types()

    def _determine_collected_data_types(self):
        collected_data = self.transition.collected_data
        for instruction in self.instructions:
            collected_data.update(instruction.events.get_types_of_collected_data())
        self.collected_data = collected_data
