import heapq
from .models import Map, Connection, Drone


def a_star_path(
        sim_map: Map,
        start: str,
        goal: str,
        congestion_penalty: dict[str, float] | None = None
) -> list[str]:
    penalties = congestion_penalty or {}
    counter = 0
    open_heap: list[tuple[float, int, str]] = [(0.0, counter, start)]
    came_from: dict[str, str] = {}
    g_score: dict[str, float] = {start: 0.0}
    closed_set: set[str] = set()

    while open_heap:
        _, _, current = heapq.heappop(open_heap)
        if current == goal:
            path: list[str] = []
            curr: str | None = goal
            while curr is not None:
                path.append(curr)
                curr = came_from.get(curr)
            path.reverse()
            return path

        if current in closed_set:
            continue
        closed_set.add(current)

        for neighbor_zone, _ in sim_map.get_neighbors(current):
            n_name = neighbor_zone.name
            if n_name in closed_set:
                continue
            step_cost = (neighbor_zone.type.move_cost +
                         penalties.get(n_name, 0.0))
            tentative_g = g_score[current] + step_cost

            if tentative_g < g_score.get(n_name, float("inf")):
                came_from[n_name] = current
                g_score[n_name] = tentative_g
                f_score = tentative_g + 0.0
                counter += 1
                heapq.heappush(open_heap, (f_score, counter, n_name))
    return []


def _get_conn(sim_map: Map, zone_a: str, zone_b: str) -> Connection:
    for conn in sim_map.adjacency.get(zone_a, []):
        if {conn.zone_a, conn.zone_b} == {zone_a, zone_b}:
            return conn
    raise ValueError(f"No connection between {zone_a} and {zone_b}")


def plan_next_turn(sim_map: Map, drones: list[Drone]) -> dict[int, str]:
    planned_moves: dict[int, str] = {}

    zone_occ: dict[str, int] = {name: 0 for name in sim_map.zones}
    conn_occ: dict[tuple[str, str], int] = {
        c.canonical_id: 0 for c in sim_map.connections
    }
    penalties: dict[str, float] = {name: 0.0 for name in sim_map.zones}

    for drone in drones:
        if drone.delivered:
            continue
        if drone.is_in_transit and drone.target_restricted_zone:
            zone_occ[drone.target_restricted_zone] += 1
        else:
            zone_occ[drone.current_zone] += 1
            if (drone.current_zone not in
                    (sim_map.start_zone, sim_map.end_zone)):
                penalties[drone.current_zone] += 1.5

    active_drones = [
        d for d in drones if not d.delivered and not d.is_in_transit
    ]
    active_drones.sort(key=lambda d: d.current_zone == sim_map.start_zone)

    for drone in active_drones:
        path = a_star_path(
            sim_map, drone.current_zone, sim_map.end_zone, penalties
        )
        if len(path) < 2:
            continue

        next_zone_name = path[1]
        next_zone = sim_map.zones[next_zone_name]
        conn = _get_conn(sim_map, drone.current_zone, next_zone_name)

        can_use_conn = (
            conn_occ[conn.canonical_id] + 1 <= conn.max_link_capacity
        )
        can_enter_zone = (
            zone_occ[next_zone_name] + 1 <= next_zone.effective_capacity
        )

        if can_use_conn and can_enter_zone:
            planned_moves[drone.id] = next_zone_name
            zone_occ[drone.current_zone] -= 1
            zone_occ[next_zone_name] += 1
            conn_occ[conn.canonical_id] += 1
            if next_zone_name != sim_map.end_zone:
                penalties[next_zone_name] += 2.0

    return planned_moves
