from enum import Enum
from pydantic import (
    BaseModel, Field, field_validator, ConfigDict,
    ValidationInfo)


class ZoneType(Enum):
    NORMAL = "normal"
    RESTRICTED = "restricted"
    PRIORITY = "priority"
    BLOCKED = "blocked"

    @property
    def move_cost(self) -> float:
        if self == ZoneType.RESTRICTED:
            return 2.0
        if self == ZoneType.PRIORITY:
            return 0.999
        if self == ZoneType.BLOCKED:
            raise SyntaxError("Cannot calculate cost to a blocked zone")
        return 1.0


class Zone(BaseModel):
    model_config = ConfigDict(extra="forbid")
    l_index: int = Field(default=0, exclude=True)
    name: str
    x: int
    y: int
    type: ZoneType = ZoneType.NORMAL
    color: str | None = None
    max_drones: int = Field(default=1, ge=1)
    is_start: bool = False
    is_end: bool = False

    @field_validator("name")
    @classmethod
    def validate_name(cls, n: str, info: ValidationInfo) -> str:
        if not n or "-" in n or " " in n:
            line = info.data.get("l_index", 0)
            prefix = f"Error on line: {line}.\n"
            suffix: str = " Can't contain dashes or whitespaces."
            raise SyntaxError(prefix + f"Invalid zone name '{n}'." + suffix)
        return n

    @property
    def effective_capacity(self) -> float:
        if self.is_start or self.is_end:
            return float("inf")
        return float(self.max_drones)
