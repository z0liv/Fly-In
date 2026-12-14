from src.models import (Connection, Drone, Map, ZoneType)
from src.colors import (d_colors, reset)


class SimulationError(Exception):
    pass


class SimulationEngine:
    def __init__(self, sim_map: Map) -> None:
        self.map: Map = sim_map
        self.turn: int = 0
        self.drones: list[Drone] = [
            Drone(id=i, current_zone=sim_map.start_zone)
            for i in range(1, sim_map.nb_drones + 1)
        ]

    @property
    def has_finished(self) -> bool:
        return all(drone.delivered for drone in self.drones)

    def _get_zone_occupancy(self) -> dict[str, int]:
        occupancy: dict[str, int] = {name: 0 for name in self.map.zones}
        for drone in self.drones:
            if not drone.delivered and not drone.is_in_transit:
                occupancy[drone.current_zone] += 1
        return occupancy

    def _get_connection_occupancy(self) -> dict[tuple[str, str], int]:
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
        for conn in self.map.adjacency.get(d_zone, []):
            if {conn.zone_a, conn.zone_b} == {d_zone, t_zone}:
                return conn
        raise SimulationError(
            f"Unexistent connection between: '{d_zone}' and '{t_zone}'.")

    def _make_rainbow(self, zone: str) -> str:
        colors = list(d_colors.values())
        counter = 0
        result = ""
        for char in zone:
            if counter >= len(colors) - 1:
                counter = 0
            result += f"{colors[counter]}{char}"
            counter += 1
        return result

    def step(self, planned_moves: dict[int, str]) -> list[str]:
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
                if target.color:
                    if target.color == "rainbow":
                        z_text = self._make_rainbow(target.name)
                        print(f"\n {z_text} \n")
                        turn_outputs.append(
                            f"{drone.format_id()}-{z_text}{reset}")
                    else:
                        turn_outputs.append(
                            f"{drone.format_id()}-" +
                            f"{d_colors[target.color]}{target.name}{reset}")
                else:
                    turn_outputs.append(f"{drone.format_id()}-{target.name}")
                continue

            target_name = planned_moves.get(drone.id)
            if not target_name or target_name == drone.current_zone:
                continue

            conn = self._find_connection(drone.current_zone, target_name)
            target_zone = self.map.zones[target_name]

            if conn_occ[conn.canonical_id] + 1 > conn.max_link_capacity:
                raise SimulationError(
                    f"Exceded connection capacity {conn.zone_a}-{conn.zone_b}")

            if target_zone.type == ZoneType.RESTRICTED:
                conn_occ[conn.canonical_id] += 1
                conn_label = f"{drone.current_zone}-{target_zone.name}"
                drone.in_transit_connection = conn_label
                drone.target_restricted_zone = target_zone.name
                drone.turns_remaining = 1
                turn_outputs.append(f"{drone.format_id()}-{conn_label}")
            else:
                if (zone_occ[target_zone.name] + 1 >
                        target_zone.effective_capacity):
                    raise SimulationError(
                        f"Exceded zone capacity '{target_zone.name}'.")
                conn_occ[conn.canonical_id] += 1
                zone_occ[target_zone.name] += 1
                drone.current_zone = target_zone.name
                if target_zone.is_end:
                    drone.delivered = True
                if target_zone.color:
                    if target_zone.color == "rainbow":
                        z_text = self._make_rainbow(target_name)
                        turn_outputs.append(
                            f"{drone.format_id()}-{z_text}{reset}")
                    else:
                        turn_outputs.append(
                            f"{drone.format_id()}-" +
                            f"{d_colors[target_zone.color]}" +
                            f"{target_zone.name}{reset}")
                else:
                    turn_outputs.append(
                        f"{drone.format_id()}-{target_zone.name}")
        return turn_outputs
