"""flagday — feature flags for Django.

Public API:

    from flagday import (
        flag,
        Flag,
        FlagdayException,
        FlagdayNoSuchFlagException,
        FlagdayInvalidJSONException,
    )

``Flag`` is exposed via PEP 562 module-level ``__getattr__`` rather than
imported at the top of this file. The reason is subtle but load-bearing:
because ``flagday`` is itself listed in ``INSTALLED_APPS``, Django imports
this package during its own app-loading bootstrap. At that point the
app registry is not yet ready, so eagerly importing ``flagday.models``
(which defines a ``Model`` subclass) raises ``AppRegistryNotReady``.
Resolving ``Flag`` lazily means the model is touched only after Django
has finished bootstrapping.
"""

from typing import Any

from flagday.api import flag
from flagday.exceptions import (
    FlagdayException,
    FlagdayInvalidJSONException,
    FlagdayNoSuchFlagException,
)

__version__ = "1.0.0"

__all__ = [
    "Flag",
    "FlagdayException",
    "FlagdayInvalidJSONException",
    "FlagdayNoSuchFlagException",
    "__version__",
    "flag",
]


def __getattr__(name: str) -> Any:
    if name == "Flag":
        from flagday.models import Flag

        return Flag
    raise AttributeError(f"module 'flagday' has no attribute {name!r}")
