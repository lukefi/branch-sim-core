from collections.abc import Callable


def evaluate_sequence[T](payload: T, *operations: Callable[[T], T]) -> T:
    """
    Compute a single processing result for single data input.

    Execute all given control functions, chaining the input_data argument and
    iterative results as arguments to subsequent calls. Abort on any function raising an exception.

    :param payload: argument for the first control function
    :param operations: *arg list of operation functions to execute in order
    
    :return: return value of the last instruction function
    """
    current = payload
    for func in operations:
        current = func(current)
    return current
