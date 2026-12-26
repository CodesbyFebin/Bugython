"""Deprecated import path — the client now lives in bugython_sdk.py."""
from bugython_sdk import ApiError, BugythonClient, SPEC_SHA256  # noqa: F401

BugBountythonClient = BugythonClient      # legacy class name
