import sys
from src import err_color, reset
from pydantic import ValidationError
from src.parse import parse_map, MapParserError
from src.models import Zone


def main() -> None:
    filename = sys.argv[1]
    try:
        sim_map = parse_map(filename)
        solution: list[Zone] = sim_map.solve_map_bfs()
        for i, z in enumerate(solution):
            if i == len(solution) - 1:
                print(f"{z.name}")
            else:
                print(f"{z.name} -> ", end="")
        if sim_map:
            print("map has been created with nb_drones:", sim_map.nb_drones)
            print("connections:", sim_map.connections)
    except MapParserError as error:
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
    except ValueError as error:
        print(f"{err_color}{error}{reset}")
    except Exception as error:
        print(f"{err_color}{error}{reset}")


if __name__ == "__main__":
    main()
