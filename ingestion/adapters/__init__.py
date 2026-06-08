"""Source adapters. Importing this package registers all bundled adapters.

Add a new source by dropping a module here that decorates its class with
``@register("<key>")`` and importing it below — no core changes required.
"""
from . import csv_adapter, mock_api_adapter  # noqa: F401  (import = self-register)
