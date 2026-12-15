"""Entry point for the Fly-in drone routing simulation."""

import sys
from pydantic import ValidationError
from src import Color, Parser, MapParserError
from src.planner import SpaceTimePlanner
from src.models import Zone
from src.simulation import SimulationEngine, SimulationError


def main() -> None:
    """Parses the map file, plans trajectories, and runs the simulation.

    Validates command-line arguments, checks basic map solvability via
    Breadth-First Search, precomputes conflict-free trajectories using
    space-time A*, and prints each turn's drone movements to stdout.
    Catches parsing, validation, and runtime errors to display formatted
    error messages.
    """
    try:
        if len(sys.argv) != 2:
            print("Usage: python3 main.py map.txt")
            return
        filename = sys.argv[1]
        parser = Parser()
        sim_map = parser.parse_map(filename)
        solution: list[Zone] = sim_map.solve_map_bfs()
        if not solution:
            print(f"{Color.ERR_COLOR}Error: Map has no valid path " +
                  f"to end.{Color.RESET}")
            return
        engine = SimulationEngine(sim_map)
        planner = SpaceTimePlanner(sim_map)
        while not engine.has_finished:
            moves = planner.get_moves_for_turn(engine.turn, engine.drones)
            turn_output = engine.step(moves)
            if turn_output:
                print(" ".join(turn_output))
    except (MapParserError, SimulationError) as error:
        print(f"{Color.ERR_COLOR}{error}{Color.RESET}")
    except ValidationError as error:
        if "ctx" in error.errors()[0]:
            msg: str = error.errors()[0]["ctx"]["error"]
            if (msg.__str__().startswith("Value Error")):
                msg = msg.removeprefix("Value Error, ")
                print(f"{Color.ERR_COLOR}{msg}{Color.RESET}")
            else:
                msg = error.errors()[0]["ctx"]["error"]
                print(f"{Color.ERR_COLOR}{msg}{Color.RESET}")
        else:
            msg = error.errors()[0]["msg"]
            print(f"{Color.ERR_COLOR}{msg}{Color.RESET}")
    except Exception as error:
        print(f"{Color.ERR_COLOR}{error}{Color.RESET}")


if __name__ == "__main__":
    main()
