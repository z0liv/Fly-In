"""Multi-drone trajectory planner coordinating space-time A* routes."""

from .reservation_table import ReservationTable
from .pathfinder import Pathfinder
from .models import Map, Drone


class SpaceTimePlanner:
    """Plans conflict-free routes for the entire drone fleet before runtime.

    Sequentially computes space-time A* trajectories for each drone and
    commits them to a shared reservation table so no two drones violate
    zone or connection capacity limits.

    Attributes:
        map: Validated simulation map containing zones and connections.
        reservations: Shared reservation table tracking occupied `(zone, turn)`
            and `(connection, turn)` slots.
        pathfinder: Space-time A* solver used to compute individual paths.
        trajectories: Mapping of each drone ID to its planned sequence of
            `(zone_name, turn)` states.
    """
    def __init__(self, sim_map: Map) -> None:
        """Initializes the planner and precomputes routes for all drones.

        Args:
            sim_map: Validated Map instance defining the network and fleet
                size.
        """
        self.map = sim_map
        self.reservations = ReservationTable(self.map)
        self.pathfinder = Pathfinder(self.map, self.reservations)
        self.trajectories: dict[int, list[tuple[str, int]]] = {}
        self._build_all_plans()

    def _build_all_plans(self) -> None:
        """Computes and reserves trajectories sequentially for every drone.

        Raises:
            RuntimeError: If no valid space-time path can be found for a
                drone within the maximum turn horizon.
        """
        heuristic = self.pathfinder.compute_reverse_heuristic()
        max_turns = len(self.map.zones) * (self.map.nb_drones + 2) + 20

        for drone_id in range(1, self.map.nb_drones + 1):
            traj = self.pathfinder.space_time_a_star(
                heuristic, max_turns=max_turns
            )
            if not traj:
                raise RuntimeError(
                    f"There is no possible route for the drone D{drone_id}."
                )
            self.reservations.reserve_trajectory(traj)
            self.trajectories[drone_id] = traj

    def get_moves_for_turn(
            self, current_turn: int, drones: list[Drone]
    ) -> dict[int, str]:
        """Extracts target zones for active drones at `current_turn`.

        Ignores drones that have already been delivered, are currently in
        transit to a restricted zone, or are scheduled to wait in place.

        Args:
            current_turn: Current simulation turn index (0-indexed before
                the step executes).
            drones: List of Drone instances representing the fleet state.

        Returns:
            Mapping of `drone_id` to the `next_zone` name for drones that
            must initiate a move during `current_turn`.
        """
        planned_moves: dict[int, str] = {}
        for drone in drones:
            if drone.delivered or drone.is_in_transit:
                continue

            traj = self.trajectories[drone.id]
            for counter in range(len(traj) - 1):
                zone_now, t_now = traj[counter]
                zone_next, _ = traj[counter + 1]
                if t_now == current_turn and zone_now == drone.current_zone:
                    if zone_next != zone_now:
                        planned_moves[drone.id] = zone_next
                    break

        return planned_moves
