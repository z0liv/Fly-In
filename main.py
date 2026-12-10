import sys
from pydantic import ValidationError
from src import err_color, reset
from src.planner import SpaceTimePlanner
from src.parse import parse_map, MapParserError
from src.models import Zone
from src.simulation import SimulationEngine, SimulationError


def main() -> None:
    filename = sys.argv[1]
    try:
        sim_map = parse_map(filename)
        solution: list[Zone] = sim_map.solve_map_bfs()
        if not solution:
            print(f"{err_color}Error: Map has no valid path to end.{reset}")
            return
        engine = SimulationEngine(sim_map)
        planner = SpaceTimePlanner(sim_map)
        while not engine.has_finished:
            moves = planner.get_moves_for_turn(engine.turn, engine.drones)
            turn_output = engine.step(moves)
            if turn_output:
                print(" ".join(turn_output))
        print(f"Turns: {engine.turn}.")
    except (MapParserError, SimulationError) as error:
        print(f"{err_color}{error}{reset}")
    except ValidationError as error:
        if "ctx" in error.errors()[0]:
            msg: str = error.errors()[0]["ctx"]["error"]
            if (msg.__str__().startswith("Value Error")):
                msg = msg.removeprefix("Value Error, ")
                print(f"{err_color}{msg}{reset}")
            else:
                msg = error.errors()[0]["ctx"]["error"]
                print(f"{err_color}{msg}{reset}")
        else:
            msg = error.errors()[0]["msg"]
            print(f"{err_color}{msg}{reset}")
    except (Exception, ValueError) as error:
        print(f"{err_color}{error}{reset}")


if __name__ == "__main__":
    main()
