"""Turn-based simulation engine enforcing drone movement and capacities."""

from src.models import (Connection, Drone, Map, ZoneType, Zone)
from src.colors import Color


class SimulationError(Exception):
    """Exception raised when a simulation rule or capacity is violated."""
    pass


class SimulationEngine:
    """Executes the simulation step by step and formats turn outputs.

    Tracks drone positions, multi-turn transits into restricted zones,
    and simultaneous occupancy limits across zones and connections.

    Attributes:
        map: Validated simulation map defining zones and links.
        turn: Current simulation turn counter (1-indexed once started).
        drones: List of all Drone instances in the simulation fleet.
        color: Color utility instance for ANSI terminal formatting.
        use_colors: Whether ANSI colors are applied to formatted outputs.
    """
    def __init__(self, sim_map: Map, use_colors: bool | None = None) -> None:
        """Initializes the simulation engine with a map and drone fleet.

        Args:
            sim_map: Validated Map instance defining the network and fleet.
            use_colors: Optional override for ANSI color output. Defaults to
                auto-detecting TTY support via `Color.should_use_colors()`.
        """
        self.map: Map = sim_map
        self.turn: int = 0
        self.drones: list[Drone] = [
            Drone(id=i, current_zone=sim_map.start_zone)
            for i in range(1, sim_map.nb_drones + 1)
        ]
        self.color = Color()
        self.use_colors: bool = (
            self.color.should_use_colors() if use_colors is None
            else use_colors
        )

    @property
    def has_finished(self) -> bool:
        """Checks whether every drone has reached the destination hub.

        Returns:
            True if all drones have `delivered` set to True, False
            otherwise.
        """
        return all(drone.delivered for drone in self.drones)

    def _get_zone_occupancy(self) -> dict[str, int]:
        """Counts stationary active drones currently occupying each zone.

        Excludes drones that have already been delivered or are mid-transit
        on a connection toward a restricted zone.

        Returns:
            Mapping of zone names to their current stationary drone count.
        """
        occupancy: dict[str, int] = {name: 0 for name in self.map.zones}
        for drone in self.drones:
            if not drone.delivered and not drone.is_in_transit:
                occupancy[drone.current_zone] += 1
        return occupancy

    def _get_connection_occupancy(self) -> dict[tuple[str, str], int]:
        """Counts drones currently traversing each connection.

        Returns:
            Mapping of canonical `(min_zone, max_zone)` connection IDs
            to the number of drones currently in transit along them.
        """
        occupancy: dict[tuple[str, str], int] = {
            conn.canonical_id: 0 for conn in self.map.connections
        }
        for drone in self.drones:
            if drone.is_in_transit and drone.in_transit_connection:
                z_a, z_b = drone.in_transit_connection.split("-")
                cid = (min(z_a, z_b), max(z_a, z_b))
                occupancy[cid] += 1
        return occupancy

    def _find_connection(self, d_zone: str, t_zone: str) -> Connection:
        """Finds the direct Connection linking two adjacent zones.

        Args:
            d_zone: Name of the departure zone.
            t_zone: Name of the target destination zone.

        Returns:
            The matching Connection object from the map adjacency list.

        Raises:
            SimulationError: If no direct connection exists between
                `d_zone` and `t_zone`.
        """
        for conn in self.map.adjacency.get(d_zone, []):
            if {conn.zone_a, conn.zone_b} == {d_zone, t_zone}:
                return conn
        raise SimulationError(
            f"Nonexistent connection between: '{d_zone}' and '{t_zone}'.")

    def step(self, planned_moves: dict[int, str]) -> list[str]:
        """Advances the simulation by one turn and executes planned moves.

        Releases capacities from drones departing zones or completing
        restricted transits, validates connection and zone limits for all
        active movements, updates drone states, and formats output tokens.

        Args:
            planned_moves: Mapping of `drone_id` to target zone name for
                drones scheduled to move during this turn.

        Returns:
            List of formatted movement strings (e.g., `'D1-zone_a'` or
            `'D1-zone_a-zone_b'`) for all drones that moved or completed
            transit this turn.

        Raises:
            SimulationError: If a connection does not exist, a referenced
                zone is missing, or any zone or connection capacity limit
                is exceeded.
        """
        self.turn += 1
        turn_outputs: list[str] = []

        zone_occ = self._get_zone_occupancy()
        conn_occ = self._get_connection_occupancy()

        for drone in self.drones:
            if drone.delivered:
                continue

            if drone.is_in_transit and drone.in_transit_connection:
                z_a, z_b = drone.in_transit_connection.split("-")
                cid = (min(z_a, z_b), max(z_a, z_b))
                conn_occ[cid] -= 1
            elif drone.id in planned_moves:
                zone_occ[drone.current_zone] -= 1

        for drone in self.drones:
            if drone.delivered:
                continue

            if drone.is_in_transit and drone.target_restricted_zone:
                target = self.map.zones[drone.target_restricted_zone]
                if zone_occ[target.name] + 1 > target.effective_capacity:
                    raise SimulationError(
                        "Capacity conflict in a restricted zone:" +
                        f" '{target.name}'.")
                zone_occ[target.name] += 1
                drone.current_zone = target.name
                drone.turns_remaining = 0
                drone.in_transit_connection = None
                drone.target_restricted_zone = None
                if target.is_end:
                    drone.delivered = True
                turn = self.color.colorize(
                    target.name, target.color, self.use_colors)
                turn_outputs.append(f"{drone.format_id()}-{turn}")
                continue

            target_name = planned_moves.get(drone.id)
            if not target_name or target_name == drone.current_zone:
                continue

            conn = self._find_connection(drone.current_zone, target_name)
            target_zone = self.map.zones[target_name]

            if conn_occ[conn.canonical_id] + 1 > conn.max_link_capacity:
                raise SimulationError(
                    "Exceeded connection capacity" +
                    f" {conn.zone_a}-{conn.zone_b}")

            if target_zone.type == ZoneType.RESTRICTED:
                conn_occ[conn.canonical_id] += 1
                conn_label = conn.format_output(target_zone.name)
                origin = (conn.zone_b if target_zone.name == conn.zone_a
                          else conn.zone_a)
                z_origin: Zone | None = self.map.zones.get(origin)
                if not z_origin:
                    raise SimulationError(f"Zone {origin} not found.")
                z1, z2 = conn_label.split("-")
                z1 = self.color.colorize(z1, z_origin.color, self.use_colors)
                z2 = self.color.colorize(
                    z2, target_zone.color, self.use_colors)
                drone.in_transit_connection = conn_label
                drone.target_restricted_zone = target_zone.name
                drone.turns_remaining = 1
                turn_outputs.append(f"{drone.format_id()}-{z1}-{z2}")
            else:
                if (zone_occ[target_zone.name] + 1 >
                        target_zone.effective_capacity):
                    raise SimulationError(
                        f"Exceeded zone capacity '{target_zone.name}'.")
                conn_occ[conn.canonical_id] += 1
                zone_occ[target_zone.name] += 1
                drone.current_zone = target_zone.name
                if target_zone.is_end:
                    drone.delivered = True
                turn = self.color.colorize(
                    target_zone.name, target_zone.color, self.use_colors)
                turn_outputs.append(f"{drone.format_id()}-{turn}")
        return turn_outputs
