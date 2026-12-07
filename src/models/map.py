from . import Zone, ZoneType, Connection
from collections import deque
from pydantic import (BaseModel, Field, model_validator, ValidationError)


class Map(BaseModel):
    nb_drones: int = Field(ge=1)
    zones: dict[str, Zone] = Field(default_factory=dict)
    connections: list[Connection] = Field(default_factory=list)
    l_index: int = Field(default=0)
    start_zone: str = ""
    end_zone: str = ""
    is_solvable: bool = False
    adjacency: dict[str, list[Connection]] = Field(
        default_factory=dict, exclude=True)

    @model_validator(mode="after")
    def build_and_validate_graph(self) -> "Map":
        starts = [z for z in self.zones.values() if z.is_start]
        ends = [z for z in self.zones.values() if z.is_end]

        if len(starts) == 0:
            raise ValueError("Missing start_hub definition.")
        if len(starts) != 1:
            prefix = f"Error on line: {starts[1].l_index}. \nDuplicated"
            raise ValueError(prefix + f" start_hub got: {len(starts)}.")
        if len(ends) == 0:
            raise ValueError("Missing start_hub definition.")
        if len(ends) != 1:
            prefix = f"Error on line: {ends[1].l_index}. \nDuplicated"
            raise ValueError(prefix + f" end_hub got: {len(ends)}.")

        self.start_zone = starts[0].name
        self.end_zone = ends[0].name

        self.adjacency = {zone_name: [] for zone_name in self.zones}
        seen_connections: set[tuple[str, str]] = set()

        for conn1 in self.connections:
            for conn2 in self.connections:
                if (conn1.zone_a == conn2.zone_b and
                        conn1.zone_b == conn2.zone_a):
                    msg = f"Error on line: {conn1.l_index}.\n"
                    raise ValueError(
                        msg + "Duplicated connections" +
                        f": {conn1.zone_a}-{conn1.zone_b} =" +
                        f"= {conn2.zone_a}-{conn2.zone_b}")
        
        for zname1, zone1 in self.zones.items():
            for zname2, zone2 in self.zones.items():
                if (zname1 != zname2 and
                        zone1.x == zone2.x and
                        zone1.y == zone2.y):
                    msg = f"Error on line: {conn1.l_index}.\n"
                    raise ValueError(
                        msg + "Diferent zones in the same coordinate" +
                        f": {zname1} {zone1.x} {zone1.y} =" +
                        f"= {zname2} {zone2.x} {zone2.y} ")

        for conn in self.connections:
            if conn.zone_a not in self.zones or conn.zone_b not in self.zones:
                msg = f"Error on line: {conn.l_index}\n."
                suffix = "Connection to an unexistent zone"
                raise ValueError(
                    msg + suffix + f": {conn.zone_a}-{conn.zone_b}")

            cid = conn.canonical_id
            if cid in seen_connections:
                msg = "Duplicated connection"
                prefix = f"Error on line: {self.l_index}.\n"
                raise ValidationError(
                    prefix + f": {conn.zone_a}-{conn.zone_b}")

            seen_connections.add(cid)

            self.adjacency[conn.zone_a].append(conn)
            self.adjacency[conn.zone_b].append(conn)

        return self

    def get_neighbors(self, z_name: str) -> list[tuple[Zone, Connection]]:
        neighbors: list[tuple[Zone, Connection]] = []
        for conn in self.adjacency.get(z_name, []):
            target_name = conn.zone_b if conn.zone_a == z_name else conn.zone_a
            target_zone = self.zones[target_name]
            if target_zone.type != ZoneType.BLOCKED:
                neighbors.append((target_zone, conn))
        return neighbors

    def solve_map_bfs(self) -> list[Zone]:
        frontier: deque[str] = deque([self.start_zone])
        visited: set[str] = {self.start_zone}
        parent: dict[str, str] = {}

        while frontier:
            current = frontier.popleft()
            if current == self.end_zone:
                break

            neighbors = self.get_neighbors(current)
            for zone, _ in neighbors:
                if zone.name not in visited:
                    visited.add(zone.name)
                    parent[zone.name] = current
                    frontier.append(zone.name)

        if self.end_zone not in visited:
            return []
        solution: list[Zone] = []
        curr = self.end_zone

        while curr != self.start_zone:
            solution.append(self.zones[curr])
            curr = parent[curr]
        solution.append(self.zones[self.start_zone])
        solution.reverse()
        if len(solution) > 0:
            self.is_solvable = True
        return solution
