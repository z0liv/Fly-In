import sys
from pydantic import ValidationError
from src import err_color, reset
from src.a_star import plan_next_turn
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
        while not engine.has_finished:
            moves = plan_next_turn(sim_map, engine.drones)
            turn_outputs = engine.step(moves)
            if turn_outputs:
                print(" ".join(turn_outputs))
        print(f"Turns: {engine.turn}.")
    except (MapParserError, SimulationError) as error:
        print(f"{err_color}{error}{reset}")
    except ValidationError as error:
        if error.errors()[0]["ctx"]:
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
