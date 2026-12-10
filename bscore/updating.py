import sqlite3
from typing import Sequence
from bscore.collected_data import CollectableDataTypes, init_collected_data_tables
from bscore.db_utils import NodeType, output_node_to_db
from bscore.exceptions import SimException
from bscore.model import ComputationalUnit
from bscore.sim_control import Updating
from bscore.simulation_payload import SimulationPayload
from bscore.treatment import PredeterminedTreatment


def update_units[T: ComputationalUnit](updating_instructions: Updating[T],
                                       units: Sequence[T],
                                       db: sqlite3.Connection | None = None) -> tuple[list[SimulationPayload[T]],
                                                                                      CollectableDataTypes | None]:
    """Advance units to the target time using the configured transition and treatments.

    For each unit, runs the optional initialization, applies predetermined
    treatments at their scheduled times, and advances the unit to the target
    time. Afterward, clears its treatment schedule and sets its start time to
    its resulting time. If a database connection is provided, writes the
    configured outputs and prepares the collected-data tables.

    :param updating_instructions: Configuration defining the target time,
        transition, initialization, and output options.
    :param units: Units to advance.
    :param db: Optional database connection for simulation outputs.
    :return: The resulting simulation payloads and collected-data types. The
        collected-data types are ``None`` when no database connection is
        provided.
    :raises SimException: If a unit is already past the target time.
    """
    target_time = updating_instructions.target_time
    transition = updating_instructions.transition
    initialization = updating_instructions.initialization
    output_treatment_state = updating_instructions.output_treatment_state
    output_treatment_cd = updating_instructions.output_treatment_cd
    cd_types: CollectableDataTypes | None = None

    if db is not None:
        cd_types = _get_collected_data_types(units, updating_instructions)
        init_collected_data_tables(db, cd_types)

    retval: list[SimulationPayload[T]] = []
    for unit in units:
        if unit.time > target_time:
            raise SimException(f"Unable to update unit {unit.identifier} to time {target_time}: "
                                 f"unit already at {unit.time}.")

        if initialization:
            initialization(unit)

        current = SimulationPayload(unit)
        keep_running = True
        while keep_running:
            step, treatments = get_step_and_treatments(current.unit, target_time)

            for treatment in treatments:
                current.unit, cd = treatment(current.unit)
                current.unit.update_aggregates()
                current.node_id.append(0)
                if db is not None:
                    output_node_to_db(
                        db,
                        current.node_id,
                        treatment.name,
                        treatment.evaluated_params,
                        current.unit,
                        cd,
                        treatment.tags,
                        output_state=output_treatment_state,
                        output_cd=output_treatment_cd,
                        node_type=NodeType.UPDATING_TREATMENT
                    )

            if step > 0:
                # TODO: This is a bit of a hack. DB stuff should be refactored.
                current.unit, cd = transition(current, None, step)
                current.unit.update_aggregates()
                if db is not None:
                    output_node_to_db(
                        db,
                        current.node_id,
                        transition.name,
                        {},
                        current.unit,
                        cd,
                        tags=None,
                        output_state=transition.db_output_state,
                        output_cd=transition.db_output_cd,
                        transition_count=1,
                        node_type=NodeType.UPDATING_TRANSITION
                    )
            else:
                keep_running = False

        # Drop performed treatments
        current.unit.predetermined_treatments = None

        # Update starting time for relative timepoints
        current.unit.start_time = current.unit.time

        # TODO: update initial state tables in db?

        retval.append(current)

    return retval, cd_types


def _get_collected_data_types[T: ComputationalUnit](
        units: Sequence[T],
        updating_instructions: Updating) -> CollectableDataTypes:

    if updating_instructions.transition.db_output_cd:
        retval = updating_instructions.transition.collected_data
    else:
        retval = set()

    if updating_instructions.output_treatment_cd:
        for unit in units:
            if unit.predetermined_treatments is not None:
                for _, treatment in unit.predetermined_treatments:
                    retval |= treatment.collected_data

    return retval


def get_step_and_treatments[T: ComputationalUnit](unit: T,
                                                  target_time: int) -> tuple[int, list[PredeterminedTreatment[T]]]:
    """Determine the next time increment and treatments due for a unit.

    Returns the treatments scheduled at ``unit.time`` and the increment to the
    first later treatment time in the unit's schedule that does not exceed
    ``target_time``. If there is no such treatment, the increment reaches
    ``target_time``.

    :param unit: Unit whose current time and treatment schedule are examined.
    :param target_time: Absolute time limit for the update.
    :return: The time increment and treatments scheduled at the unit's
        current time.
    """
    if unit.predetermined_treatments is not None:
        treatments = [treatment for time, treatment in unit.predetermined_treatments if time == unit.time]
        for time, _ in unit.predetermined_treatments:
            if unit.time < time <= target_time:
                return time - unit.time, treatments
        return target_time - unit.time, treatments
    return target_time - unit.time, []
