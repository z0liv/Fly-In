"""Space-time reservation table for conflict-free drone path planning."""

from .models import Map, Connection


class ReservationTable:
    """Tracks zone and connection occupancy across future simulation turns.

    Used by the space-time A* pathfinder to prevent capacity conflicts
    and deadlocks when planning routes sequentially for multiple drones.

    Attributes:
        map: The simulation map containing zones and link capacities.
        zone_occ: Mapping of `(zone_name, turn)` to the number of drones
            occupying that zone at the end of the given turn.
        conn_occ: Mapping of `(canonical_id, turn)` to the number of
            drones traversing that connection during the given turn.
    """
    def __init__(self, sim_map: Map) -> None:
        """Initializes an empty reservation table for the given map.

        Args:
            sim_map: Validated Map instance defining zones and links.
        """
        self.map = sim_map
        self.zone_occ: dict[tuple[str, int], int] = {}
        self.conn_occ: dict[tuple[tuple[str, str], int], int] = {}

    def is_zone_free(self, zone_name: str, turn: int) -> bool:
        """Checks if a zone can accommodate an additional drone at `turn`.

        Start and end hubs are always considered available since they
        have unlimited capacity.

        Args:
            zone_name: Name of the target zone to check.
            turn: Simulation turn index at which the drone would arrive
                or remain in the zone.

        Returns:
            True if adding one drone does not exceed `max_drones`, False
            otherwise.
        """
        zone = self.map.zones[zone_name]
        if zone.is_start or zone.is_end:
            return True
        return self.zone_occ.get((zone_name, turn), 0) + 1 <= zone.max_drones

    def is_conn_free(self, conn: Connection, turn: int) -> bool:
        """Checks if a connection has available capacity during `turn`.

        Args:
            conn: Connection instance to evaluate.
            turn: Simulation turn index during which the link is used.

        Returns:
            True if adding one drone does not exceed
            `max_link_capacity`, False otherwise.
        """
        return (
            self.conn_occ.get((conn.canonical_id, turn), 0) + 1
            <= conn.max_link_capacity
        )

    def reserve_trajectory(self, trajectory: list[tuple[str, int]]) -> None:
        """Commits a planned `(zone, turn)` trajectory to the table.

        Registers both wait actions in the same zone and link traversals
        between adjacent zones, accounting for 2-turn restricted moves.

        Args:
            trajectory: Ordered sequence of `(zone_name, turn)` states
                from `start_zone` to `end_zone`.
        """
        for counter in range(len(trajectory) - 1):
            curr_zone, t_curr = trajectory[counter]
            next_zone, t_next = trajectory[counter + 1]

            if curr_zone == next_zone:
                self._add_zone(curr_zone, t_next)
                continue

            conn = self._get_conn(curr_zone, next_zone)
            self._add_conn(conn.canonical_id, t_curr + 1)
            self._add_zone(next_zone, t_next)

    def _add_zone(self, zone_name: str, turn: int) -> None:
        """Increments the occupancy counter for a zone at a specific turn.

        Start and end hubs are ignored because their capacity is infinite.

        Args:
            zone_name: Name of the zone being occupied.
            turn: Simulation turn index of occupancy.
        """
        zone = self.map.zones[zone_name]
        if not (zone.is_start or zone.is_end):
            self.zone_occ[(zone_name, turn)] = (
                self.zone_occ.get((zone_name, turn), 0) + 1)

    def _add_conn(self, cid: tuple[str, str], turn: int) -> None:
        """Increments the occupancy counter for a zone at a specific turn.

        Start and end hubs are ignored because their capacity is infinite.

        Args:
            zone_name: Name of the zone being occupied.
            turn: Simulation turn index of occupancy.
        """
        self.conn_occ[(cid, turn)] = self.conn_occ.get((cid, turn), 0) + 1

    def _get_conn(self, zone_a: str, zone_b: str) -> Connection:
        """Retrieves the Connection object linking two adjacent zones.

        Args:
            zone_a: Name of the origin zone.
            zone_b: Name of the destination zone.

        Returns:
            The matching Connection instance from the map adjacency list.

        Raises:
            ValueError: If no direct connection exists between the zones.
        """
        for conn in self.map.adjacency.get(zone_a, []):
            if {conn.zone_a, conn.zone_b} == {zone_a, zone_b}:
                return conn
        raise ValueError(f"Connection not found: {zone_a}-{zone_b}")
