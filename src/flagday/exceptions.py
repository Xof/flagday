"""Exception classes raised by flagday.

Kept in their own module so models.py and api.py can both import from
here without setting up a circular import.
"""


class FlagdayException(Exception):
    """Base class for all flagday-specific exceptions."""


class FlagdayNoSuchFlagException(FlagdayException):
    """Raised when a flag is read that does not exist and the
    ``FLAGDAY_MISSING_FLAG_HANDLING`` setting is configured to raise."""

    def __init__(self, flag_name: str):
        super().__init__(f"No such flag: {flag_name!r}")
        self.flag_name = flag_name


class FlagdayInvalidJSONException(FlagdayException):
    """Raised by ``flag.set_from_json`` when the input is malformed,
    of the wrong type, or contains values flagday cannot store.

    Intentionally message-only: unlike ``FlagdayNoSuchFlagException`` (which
    exposes ``.flag_name``), this carries no structured payload. The message
    already names the offending object index and key; a programmatic field
    would be speculative until a caller actually needs to branch on it.
    """
