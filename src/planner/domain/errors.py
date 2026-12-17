from enum import StrEnum


class ErrorCode(StrEnum):
    INVALID_VALUE = "invalid_value"
    DUPLICATE_ID = "duplicate_id"
    ID_SEQUENCE = "id_sequence"
    UNKNOWN_NODE = "unknown_node"
    DEPTH_EXCEEDED = "depth_exceeded"
    NOT_SIBLING = "not_sibling"
    SELF_DEPENDENCY = "self_dependency"
    DUPLICATE_DEPENDENCY = "duplicate_dependency"
    DEPENDENCY_ABSENT = "dependency_absent"
    CYCLE = "cycle"
    COMPOSITE_COMPLETED = "composite_completed"
    NOT_ACTIVITY = "not_activity"
    FORBIDDEN_ORIGIN = "forbidden_origin"


class DomainError(Exception):
    """A violated domain rule. `op_index` points at the failing operation of a change set."""

    def __init__(self, code: ErrorCode, message: str, op_index: int | None = None) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message
        self.op_index = op_index
