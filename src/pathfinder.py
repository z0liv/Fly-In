"""Space-time A* pathfinding algorithm and heuristic utilities."""

import heapq
from .reservation_table import ReservationTable
from .models import Map, ZoneType


class Pathfinder:
    """Computes conflict-free drone trajectories in space-time.

    Uses a space-time A* search over `(zone, turn)` states guided by a
    reverse Dijkstra heuristic and a reservation table to avoid collisions
    and capacity bottlenecks.

    Attributes:
        sim_map: Validated simulation map containing zones and links.
        reservations: Shared reservation table tracking future zone and
            connection occupancy across turns.
    """
    def __init__(self, map: Map, reservations: ReservationTable) -> None:
        """Initializes the pathfinder with a map and reservation table.

        Args:
            map: Simulation map defining graph topology and capacities.
            reservations: Reservation table storing previously planned
                drone trajectories.
        """
        self.sim_map = map
        self.reservations = reservations

    def space_time_a_star(
            self,
            heuristic: dict[str, float],
            max_turns: int = 500,
    ) -> list[tuple[str, int]]:
        """Finds an optimal `(zone, turn)` path avoiding reserved states.

        Evaluates both waiting in place (`turn + 1`) and moving to
        accessible neighbors (`turn + 1` or `turn + 2` for restricted
        zones) while respecting zone and link capacity limits.

        Args:
            heuristic: Precomputed minimum cost-to-goal from each zone.
            max_turns: Maximum simulation turn horizon to explore before
                aborting the search.

        Returns:
            An ordered list of `(zone_name, turn)` states from
            `start_zone` to `end_zone`, or an empty list if no valid
            trajectory exists within `max_turns`.
        """
        start = self.sim_map.start_zone
        goal = self.sim_map.end_zone
        start_state = (start, 0)

        counter = 0
        open_heap: list[tuple[float, int, tuple[str, int]]] = [
            (heuristic.get(start, 0.0), counter, start_state)
            ]
        came_from: dict[tuple[str, int], tuple[str, int]] = {}
        g_score: dict[tuple[str, int], float] = {start_state: 0.0}
        closed_set: set[tuple[str, int]] = set()

        while open_heap:
            _, _, current = heapq.heappop(open_heap)
            curr_zone, curr_turn = current

            if curr_zone == goal:
                path: list[tuple[str, int]] = []
                node: tuple[str, int] | None = current
                while node is not None:
                    path.append(node)
                    node = came_from.get(node)
                path.reverse()
                return path

            if current in closed_set or curr_turn >= max_turns:
                continue
            closed_set.add(current)

            if self.reservations.is_zone_free(curr_zone, curr_turn + 1):
                wait_state = (curr_zone, curr_turn + 1)
                wait_penalty = 0.0001 if curr_zone != start else 0.0
                tentative_g = g_score[current] + 1.0 + wait_penalty
                if tentative_g < g_score.get(wait_state, float("inf")):
                    came_from[wait_state] = current
                    g_score[wait_state] = tentative_g
                    f_score = tentative_g + heuristic.get(curr_zone, 0.0)
                    counter += 1
                    heapq.heappush(open_heap, (f_score, counter, wait_state))
            for neighbor_zone, conn in self.sim_map.get_neighbors(curr_zone):
                n_name = neighbor_zone.name
                is_restricted = neighbor_zone.type == ZoneType.RESTRICTED
                duration = 2 if is_restricted else 1
                arrival_turn = curr_turn + duration

                if arrival_turn > max_turns:
                    continue
                if not self.reservations.is_conn_free(conn, curr_turn + 1):
                    continue
                if not self.reservations.is_zone_free(n_name, arrival_turn):
                    continue

                next_state = (n_name, arrival_turn)
                tentative_g = g_score[current] + neighbor_zone.type.move_cost

                if tentative_g < g_score.get(next_state, float("inf")):
                    came_from[next_state] = current
                    g_score[next_state] = tentative_g
                    f_score = tentative_g + heuristic.get(n_name, 0.0)
                    counter += 1
                    heapq.heappush(open_heap, (f_score, counter, next_state))
        return []

    def compute_reverse_heuristic(self) -> dict[str, float]:
        """Computes the minimum unobstructed cost from every zone to goal.

        Runs a reverse Dijkstra search starting from `end_zone` so that
        the resulting distances serve as an admissible heuristic for A*.

        Returns:
            Mapping of each reachable zone name to its minimum traversal
            cost to `end_zone`.
        """
        end = self.sim_map.end_zone
        dist: dict[str, float] = {end: 0.0}
        heap: list[tuple[float, str]] = [(0.0, end)]

        while heap:
            curr_cost, curr_zone_name = heapq.heappop(heap)
            if curr_cost > dist.get(curr_zone_name, float("inf")):
                continue
            enter_cost = self.sim_map.zones[curr_zone_name].type.move_cost
            for neighbor_zone, _ in self.sim_map.get_neighbors(curr_zone_name):
                n_name = neighbor_zone.name
                new_cost = curr_cost + enter_cost
                if new_cost < dist.get(n_name, float("inf")):
                    dist[n_name] = new_cost
                    heapq.heappush(heap, (new_cost, n_name))
        return dist
