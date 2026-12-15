"""Data model representing a bidirectional connection between two zones."""

from pydantic import (BaseModel, Field, model_validator, ConfigDict)


class Connection(BaseModel):
    """Represents a bidirectional link connecting two distinct zones.

    Attributes:
        zone_a: Name of the first connected zone.
        zone_b: Name of the second connected zone.
        l_index: Line number in the map file where the connection is
            defined.
        max_link_capacity: Maximum number of drones that can traverse
            the connection simultaneously in a single turn.
    """
    zone_a: str
    zone_b: str
    model_config = ConfigDict(extra="forbid")
    l_index: int = Field(default=0)
    max_link_capacity: int = Field(default=1, ge=1)

    @model_validator(mode="after")
    def validate_distinct_zones(self) -> "Connection":
        """Ensures a connection does not link a zone to itself.

        Returns:
            The validated Connection instance.

        Raises:
            ValueError: If `zone_a` and `zone_b` have the same name.
        """
        if self.zone_a == self.zone_b:
            prefix = f"Error on line: {self.l_index}.\n"
            msg = "Connection Loop: zones cannot be connected to themselves."
            suffix = f" got '{self.zone_a}-{self.zone_b}'."
            raise ValueError(prefix + msg + suffix)
        return self

    @property
    def canonical_id(self) -> tuple[str, str]:
        """Returns an order-independent identifier for the connection.

        Returns:
            A sorted 2-tuple `(min_zone, max_zone)` uniquely
            identifying the undirected link.
        """
        return (min(self.zone_a, self.zone_b), max(self.zone_a, self.zone_b))

    def format_output(self, target_zone: str) -> str:
        """Formats a directed traversal label toward the target zone.

        Args:
            target_zone: Name of the destination zone being entered.

        Returns:
            Formatted connection string in the form
            '<origin>-<target_zone>'.
        """
        origin = self.zone_b if target_zone == self.zone_a else self.zone_a
        return f"{origin}-{target_zone}"
