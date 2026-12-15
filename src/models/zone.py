"""Data models representing map zones and their traversal types."""

from enum import Enum
from pydantic import (
    BaseModel, Field, field_validator, ConfigDict)


class ZoneType(Enum):
    """Enumeration of supported zone types and their movement rules.

    Attributes:
        NORMAL: Standard zone with a 1-turn traversal cost.
        RESTRICTED: Hazardous or narrow zone requiring 2 turns to enter.
        PRIORITY: Preferred zone with a slightly lower pathfinding cost.
        BLOCKED: Inaccessible zone that drones cannot enter.
    """
    NORMAL = "normal"
    RESTRICTED = "restricted"
    PRIORITY = "priority"
    BLOCKED = "blocked"

    @property
    def move_cost(self) -> float:
        """Returns the pathfinding movement cost to enter this zone type.

        Returns:
            Movement cost in turns (0.999 for priority, 1.0 for normal,
            2.0 for restricted).

        Raises:
            ValueError: If called on a `ZoneType.BLOCKED` zone.
        """
        if self == ZoneType.RESTRICTED:
            return 2.0
        if self == ZoneType.PRIORITY:
            return 0.999
        if self == ZoneType.BLOCKED:
            raise ValueError("Cannot calculate cost to a blocked zone")
        return 1.0


class Zone(BaseModel):
    """Represents a node (hub) on the simulation map.

    Attributes:
        l_index: Line number in the map file where the zone is defined.
        name: Unique zone identifier without spaces or dashes.
        x: Horizontal grid coordinate of the zone.
        y: Vertical grid coordinate of the zone.
        type: Behavioral classification of the zone.
        color: Optional ANSI color name used for terminal rendering.
        max_drones: Maximum number of drones allowed simultaneously.
        is_start: Whether this zone is the initial launch hub.
        is_end: Whether this zone is the final destination hub.
    """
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
    def validate_name(cls, n: str) -> str:
        """Validates that the zone name is non-empty and well-formed.

        Args:
            n: Raw zone name string to validate.

        Returns:
            The validated zone name.

        Raises:
            ValueError: If `n` is empty or contains dashes or spaces.
        """
        if not n or "-" in n or " " in n:
            suffix: str = "Can't contain dashes or whitespaces."
            raise ValueError(f"zone name '{n}'.\n" + suffix)
        return n

    @property
    def effective_capacity(self) -> float:
        """Calculates the operational drone capacity of the zone.

        Returns:
            Infinite capacity (`float('inf')`) for start and end hubs,
            or `max_drones` as a float for regular hubs.
        """
        if self.is_start or self.is_end:
            return float("inf")
        return float(self.max_drones)
