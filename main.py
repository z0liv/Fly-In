import sys
from pydantic import ValidationError
from src.parse import parse_map, MapParserError


def main() -> None:
    filename = sys.argv[1]
    try:
        sim_map = parse_map(filename)
        if sim_map:
            print("map has been created with nb_drones:", sim_map.nb_drones)
            print("connections:", sim_map.connections)
    except MapParserError as error:
        print(error)
    except ValidationError as error:
        if error.errors()[0]["ctx"]:
            msg: str = error.errors()[0]["ctx"]["error"]
            if (msg.__str__().startswith("Value Error")):
                msg = msg.removeprefix("Value Error, ")
                print(msg)
            else:
                print(error.errors()[0]["ctx"]["error"])
        else:
            print(error.errors()[0]["msg"])
    except ValueError as error:
        print(error)
    except Exception as error:
        print(error)


if __name__ == "__main__":
    main()
