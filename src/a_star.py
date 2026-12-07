import heapq
from .models import Map, Zone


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

            step_cost = neighbor_zone.type.move_cost + penalties.get(n_name, 0.0)
            tentative_g = g_score[current] + step_cost

            if tentative_g < g_score.get(n_name, float("inf")):
                came_from[n_name] = current
                g_score[n_name] = tentative_g
                f_score = tentative_g + 0.0
                counter += 1
                heapq.heappush(open_heap, (f_score, counter, n_name))
    return []
