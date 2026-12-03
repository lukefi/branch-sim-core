class SimException(Exception):
    """ Base type for Metsi exceptions """


class ConfigurationException(SimException):
    """ Custom exception for invalid user control and configurations settings """


class ConditionFailed(SimException):
    """ Pre- or postcondition failed """


class CancelTreatment(SimException):
    """ Treatment canceled while executing """
