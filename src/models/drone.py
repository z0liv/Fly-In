"""Data model representing an autonomous drone in the simulation."""

from pydantic import BaseModel, Field


class Drone(BaseModel):
    """Represents a single drone and tracks its state across turns.

    Attributes:
        id: Unique positive identifier for the drone (1-indexed).
        current_zone: Name of the zone where the drone is currently located.
        in_transit_connection: Formatted connection label (e.g.,
            'zone_a-zone_b') while traversing a link toward a
            restricted zone.
        target_restricted_zone: Destination zone name when the drone
            is mid-transit into a restricted zone.
        turns_remaining: Number of turns left before completing
            transit into a restricted zone.
        delivered: Whether the drone has reached the end hub.
    """
    id: int = Field(ge=1)
    current_zone: str
    in_transit_connection: str | None = None
    target_restricted_zone: str | None = None
    turns_remaining: int = Field(default=0, ge=0)
    delivered: bool = False

    @property
    def is_in_transit(self) -> bool:
        """Checks whether the drone is currently traversing a connection.

        Returns:
            True if the drone still has transit turns remaining, False
            otherwise.
        """
        return self.turns_remaining > 0

    def format_id(self) -> str:
        """Formats the drone identifier for simulation output.

        Returns:
            Formatted drone tag in the form 'D<id>' (e.g., 'D1').
        """
        return f"D{self.id}"
