
from typing import Any, Callable

from bscore.model import ComputationalUnit


type InitFn[T: ComputationalUnit] = Callable[[T], None]


class Initialization[T: ComputationalUnit]:
    """ Callable class for additional customization of initialization for control level simulations. """
    init_fn: InitFn[T]
    """ Computational unit bound initialization function. """
    params: dict[str, Any]
    """ Mapping of named parameters that are passed for `init_fn`. """

    def __init__(self, init_fn: InitFn[T], init_params: dict[str, Any] | None = None) -> None:
        self.init_fn = init_fn
        self.params = init_params or {}

    def __call__(self, unit: T):
        self.init_fn(unit, **self.params)
