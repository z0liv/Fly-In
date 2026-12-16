"""Data model representing the simulation map graph and pathfinding helpers."""

from . import Zone, ZoneType, Connection
from collections import deque
from pydantic import (BaseModel, Field, model_validator)


class Map(BaseModel):
    """Represents the complete simulation graph of zones and connections.

    Attributes:
        nb_drones: Total number of drones in the simulation fleet.
        zones: Mapping of zone names to their corresponding Zone models.
        connections: List of bidirectional links between zones.
        start_zone: Name of the unique starting hub.
        end_zone: Name of the unique destination hub.
        is_solvable: Flag indicating whether a valid path exists from
            `start_zone` to `end_zone`.
        adjacency: Adjacency list mapping each zone name to its incident
            connections.
    """
    nb_drones: int = Field(ge=1)
    zones: dict[str, Zone] = Field(default_factory=dict)
    connections: list[Connection] = Field(default_factory=list)
    start_zone: str = ""
    end_zone: str = ""
    is_solvable: bool = False
    l_index: int = Field(default=0)
    adjacency: dict[str, list[Connection]] = Field(
        default_factory=dict, exclude=True)

    @model_validator(mode="after")
    def build_and_validate_graph(self) -> "Map":
        """Validates graph constraints and builds the adjacency list.

        Ensures there is exactly one start hub and one end hub, verifies
        that all connections reference defined zones without duplicates,
        and populates `start_zone`, `end_zone`, and `adjacency`.

        Returns:
            The validated Map instance with its graph structure built.

        Raises:
            ValueError: If start or end hubs are missing or duplicated,
                if a connection references an undefined zone, or if
                duplicate connections exist.
        """
        starts = [z for z in self.zones.values() if z.is_start]
        ends = [z for z in self.zones.values() if z.is_end]

        if len(starts) == 0:
            prefix = f"Error on line: {self.l_index + 1}.\n"
            raise ValueError(prefix + "Missing start_hub definition.")
        if len(starts) != 1:
            prefix = f"Error on line: {starts[1].l_index}. \nDuplicated"
            raise ValueError(prefix + " start_hub.")
        if len(ends) == 0:
            prefix = f"Error on line: {self.l_index + 1}.\n"
            raise ValueError(prefix + "Missing end_hub definition.")
        if len(ends) != 1:
            prefix = f"Error on line: {ends[1].l_index}. \nDuplicated"
            raise ValueError(prefix + " end_hub.")

        self.start_zone = starts[0].name
        self.end_zone = ends[0].name

        self.adjacency = {zone_name: [] for zone_name in self.zones}
        seen_connections: set[tuple[str, str]] = set()

        for conn in self.connections:
            if conn.zone_a not in self.zones or conn.zone_b not in self.zones:
                msg = f"Error on line: {conn.l_index}\n."
                suffix = "Connection to an nonexistent zone"
                raise ValueError(
                    msg + suffix + f": {conn.zone_a}-{conn.zone_b}")

            cid = conn.canonical_id
            if cid in seen_connections:
                msg = "Duplicated connection"
                prefix = f"Error on line: {conn.l_index}.\n"
                raise ValueError(
                    prefix + msg + f": {conn.zone_a}-{conn.zone_b}.")

            seen_connections.add(cid)

            self.adjacency[conn.zone_a].append(conn)
            self.adjacency[conn.zone_b].append(conn)

        return self

    def get_neighbors(self, z_name: str) -> list[tuple[Zone, Connection]]:
        """Retrieves all accessible neighboring zones and their links.

        Filters out adjacent zones whose type is `ZoneType.BLOCKED`.

        Args:
            z_name: Name of the zone whose neighbors are queried.

        Returns:
            A list of `(neighbor_zone, connection)` tuples for every
            traversable adjacent zone.
        """
        neighbors: list[tuple[Zone, Connection]] = []
        for conn in self.adjacency.get(z_name, []):
            target_name = conn.zone_b if conn.zone_a == z_name else conn.zone_a
            target_zone = self.zones[target_name]
            if target_zone.type != ZoneType.BLOCKED:
                neighbors.append((target_zone, conn))
        return neighbors

    def solve_map_bfs(self) -> list[Zone]:
        """Finds a valid path from start to end using Breadth-First Search.

        Checks basic graph reachability ignoring capacity constraints and
        updates `self.is_solvable` to True if a route is found.

        Returns:
            An ordered list of Zone instances representing the path from
            `start_zone` to `end_zone`, or an empty list if unreachable.
        """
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
