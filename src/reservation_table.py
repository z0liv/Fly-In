from .models import Map, Connection

class ReservationTable:

    def __init__(self, sim_map: Map):
        self.map = sim_map
        self.zone_occ: dict[tuple[str, int], int] = {}
        self.conn_occ: dict[tuple[tuple[str, str], int], int] = {}

    def is_zone_free(self, zone_name: str, turn: int) -> bool:
        zone = self.map.zones[zone_name]
        if zone.is_start or zone.is_end:
            return True
        return self.zone_occ.get((zone_name, turn), 0) + 1 <= zone.max_drones

    def is_conn_free(self, conn: Connection, turn: int) -> bool:
        return (
            self.conn_occ.get((conn.canonical_id, turn), 0) + 1
            <= conn.max_link_capacity
        )

    def reserve_trajectory(self, trajectory: list[tuple[str, int]]) -> None:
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
        zone = self.map.zones[zone_name]
        if not (zone.is_start or zone.is_end):
            self.zone_occ[(zone_name, turn)] = (
                self.zone_occ.get((zone_name, turn), 0) + 1
            )
    
    def _add_conn(self, cid: tuple[str, str], turn: int) -> None:
        self.conn_occ[(cid, turn)] = self.conn_occ.get((cid, turn), 0) + 1

    def _get_conn(self, zone_a: str, zone_b: str) -> Connection:
        for conn in self.map.adjacency.get(zone_a, []):
            if {conn.zone_a, conn.zone_b} == {zone_a, zone_b}:
                return conn
        raise ValueError(f"Conecction not found: {zone_a}-{zone_b}")
