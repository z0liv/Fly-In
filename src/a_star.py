import heapq
from .reservation_table import ReservationTable
from .models import Map, ZoneType


def space_time_a_star(
        sim_map: Map,
        reservations: ReservationTable,
        heuristic: dict[str, float],
        max_turns: int = 500,
) -> list[tuple[str, int]]:
    start = sim_map.start_zone
    goal = sim_map.end_zone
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

        if reservations.is_zone_free(curr_zone, curr_turn + 1):
            wait_state = (curr_zone, curr_turn + 1)
            wait_penalty = 0.0001 if curr_zone != start else 0.0
            tentative_g = g_score[current] + 1.0 + wait_penalty
            if tentative_g < g_score.get(wait_state, float("inf")):
                came_from[wait_state] = current
                g_score[wait_state] = tentative_g
                f_score = tentative_g + heuristic.get(curr_zone, 0.0)
                counter += 1
                heapq.heappush(open_heap, (f_score, counter, wait_state))
        for neighbor_zone, conn in sim_map.get_neighbors(curr_zone):
            n_name = neighbor_zone.name
            is_restricted = neighbor_zone.type == ZoneType.RESTRICTED
            duration = 2 if is_restricted else 1
            arrival_turn = curr_turn + duration

            if arrival_turn > max_turns:
                continue
            if not reservations.is_conn_free(conn, curr_turn + 1):
                continue
            if not reservations.is_zone_free(n_name, arrival_turn):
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


def compute_reverse_heuristic(sim_map: Map) -> dict[str, float]:
    end = sim_map.end_zone
    dist: dict[str, float] = {end: 0.0}
    heap: list[tuple[float, str]] = [(0.0, end)]

    while heap:
        curr_cost, curr_zone_name = heapq.heappop(heap)
        if curr_cost > dist.get(curr_zone_name, float("inf")):
            continue
        enter_cost = float(
            int(round(sim_map.zones[curr_zone_name].type.move_cost))
        )
        for neighbor_zone, _ in sim_map.get_neighbors(curr_zone_name):
            n_name = neighbor_zone.name
            new_cost = curr_cost + enter_cost
            if new_cost < dist.get(n_name, float("inf")):
                dist[n_name] = new_cost
                heapq.heappush(heap, (new_cost, n_name))
    return dist

""" 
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
 """
