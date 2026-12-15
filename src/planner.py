from .reservation_table import ReservationTable
from .a_star import compute_reverse_heuristic, space_time_a_star
from .models import Map, Drone


class SpaceTimePlanner:

    def __init__(self, sim_map: Map) -> None:
        self.map = sim_map
        self.trajectories: dict[int, list[tuple[str, int]]] = {}
        self._build_all_plans()

    def _build_all_plans(self) -> None:
        reservations = ReservationTable(self.map)
        heuristic = compute_reverse_heuristic(self.map)
        max_turns = len(self.map.zones) * (self.map.nb_drones + 2) + 20

        for drone_id in range(1, self.map.nb_drones + 1):
            traj = space_time_a_star(
                self.map, reservations, heuristic, max_turns=max_turns
            )
            if not traj:
                raise RuntimeError(
                    f"There is not posible route for the drone D{drone_id}."
                )
            reservations.reserve_trajectory(traj)
            self.trajectories[drone_id] = traj

    def get_moves_for_turn(
            self, current_turn: int, drones: list[Drone]
    ) -> dict[int, str]:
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
