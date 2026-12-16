"""Map file parser and syntax validator for the Fly-in simulation."""

from pydantic import ValidationError
from typing import Any
from .models import Zone, Connection, Map


class MapParserError(Exception):
    """Exception raised when a map file contains syntax or semantic errors."""
    def __init__(self, line: int, message: str) -> None:
        """Initializes the parser error with line context.

        Args:
            line: Line number in the map file where the error occurred
                (0 if file-level).
            message: Human-readable description of the parsing error.
        """
        super().__init__(f"Error in line {line}:\n{message}")


class Parser:
    """Parses and validates map configuration files into a `Map` model."""
    def _unpack_zone_metadata(
            self, raw_meta: str, l_index: int
    ) -> dict[str, Any]:
        """Extracts and validates bracketed metadata tags for a zone line.

        Supports `color`, `max_drones`, and `zone` tags, applying default
        values when optional tags are omitted.

        Args:
            raw_meta: Raw bracketed metadata string (e.g., '[color=red]').
            l_index: Current line number for error reporting.

        Returns:
            Dictionary containing normalized zone metadata keys and values,
            or an empty dictionary if `raw_meta` is blank.

        Raises:
            MapParserError: If brackets are malformed, tags lack `key=value`
                syntax, values are empty or invalid, or unknown/duplicate
                tags are present.
        """
        raw_meta = raw_meta.strip()
        if not raw_meta:
            return {}

        if not (raw_meta.startswith("[") and raw_meta.endswith("]")):
            raise MapParserError(
                l_index,
                f"Malformed metadata (missing brackets): '{raw_meta}'.")

        inner = raw_meta[1:-1].strip()
        if not inner:
            return {}

        base: dict[str, Any] = {"color": None, "max_drones": "1",
                                "zone": "normal"}
        parsed: dict[str, str] = {}
        for token in inner.split():
            if "=" not in token:
                raise MapParserError(
                    l_index,
                    f"Invalid tag '{token}', expected 'key=value' syntax.")
            key, value = token.split("=", 1)
            if not key or not value:
                raise MapParserError(
                    l_index, f"Key or value empty in '{token}'.")
            if key == "max_drones":
                if not value.isdigit():
                    raise MapParserError(
                        l_index,
                        f"{key} should be a valid positive integer, " +
                        f"got: '{token}'.")
            if key in parsed:
                raise MapParserError(
                    l_index, f"Duplicated tag '{key}' in metadata.")
            parsed[key] = value
        diff = parsed.keys() - base.keys()
        if diff:
            raise MapParserError(
                l_index, f"Unknown tag {diff.__str__()[1:-1]} in metadata.")
        for key, value in parsed.items():
            base[key] = value
        return base

    def _unpack_conn_metadata(
            self, raw_meta: str, l_index: int
    ) -> dict[str, Any]:
        """Extracts and validates bracketed metadata tags for a connection.

        Only allows the `max_link_capacity` tag and defaults it to `'1'`.

        Args:
            raw_meta: Raw bracketed metadata string for the connection.
            l_index: Current line number for error reporting.

        Returns:
            Dictionary with the `max_link_capacity` setting, or an empty
            dictionary if `raw_meta` is blank.

        Raises:
            MapParserError: If brackets are malformed, syntax is invalid,
                `max_link_capacity` is not numeric, or unsupported/duplicate
                tags are supplied.
        """
        raw_meta = raw_meta.strip()
        if not raw_meta:
            return {}

        if not (raw_meta.startswith("[") and raw_meta.endswith("]")):
            raise MapParserError(
                l_index,
                f"Malformed metadata (missing brackets): '{raw_meta}'.")

        inner = raw_meta[1:-1].strip()
        if not inner:
            return {}

        base: dict[str, Any] = {"max_link_capacity": "1"}
        parsed: dict[str, str] = {}
        for token in inner.split():
            if "=" not in token:
                raise MapParserError(
                    l_index,
                    f"Invalid tag '{token}', expected 'key=value' syntax.")
            key, value = token.split("=", 1)
            if not key or not value:
                raise MapParserError(
                    l_index, f"Key or value empty in '{token}'.")
            if key == "max_link_capacity":
                if not value.isdigit():
                    raise MapParserError(
                        l_index,
                        f"{key} should be a valid positive integer, " +
                        "got: '{token}'.")
            if key in parsed:
                raise MapParserError(
                    l_index, f"Duplicated tag '{key}' in metadata.")
            parsed[key] = value
        diff = parsed.keys() - base.keys()
        if diff:
            raise MapParserError(
                l_index, f"Unknown tag {diff.__str__()[1:-1]} in metadata.")
        for key, value in parsed.items():
            base[key] = value
        return base

    def _parse_nb_drones(self, line: str, l_index: int) -> int:
        """Parses the initial `nb_drones: <count>` directive.

        Args:
            line: Stripped line containing the drone count definition.
            l_index: Current line number for error reporting.

        Returns:
            Positive integer representing the total number of drones.

        Raises:
            MapParserError: If the line syntax is malformed or the drone
                count is not an integer greater than zero.
        """
        if len(line.split(":")) != 2:
            raise MapParserError(l_index, f"Invalid syntax in: '{line}'." +
                                 " Lines can't contain more than one ':'.")
        _, value = line.split(":")
        msg = "nb_drones should be a positive integer greater than 0."
        try:
            i_value = int(value.strip())
        except ValueError:
            raise MapParserError(
                l_index, msg + f" got: '{value.strip()}'.")
        if i_value < 1:
            raise MapParserError(
                l_index, msg + f" got: '{value.strip()}'.")
        return int(i_value)

    def _format_metadata(
            self, l_index: int, line: str
    ) -> tuple[list[str], str]:
        """Splits a zone definition into positional tokens and metadata.

        Ensures that bracketed metadata, if present, consists of a single
        well-formed `[...]` block positioned at the very end of the line.

        Args:
            l_index: Current line number for error reporting.
            line: Right-hand side of a zone line after the colon (`:`).

        Returns:
            A 2-tuple `(data, raw_metadata)` where `data` is the list of
            positional tokens before `[` and `raw_metadata` is the
            bracketed metadata string (or empty string if absent).

        Raises:
            MapParserError: If brackets are unmatched, duplicated, nested,
                or followed by trailing characters.
        """
        open_count = line.count("[")
        close_count = line.count("]")

        if open_count == 0 and close_count == 0:
            return (line.split(), "")

        if open_count != 1 or close_count != 1:
            raise MapParserError(
                l_index,
                "Malformed metadata: expected a single '[...]' block."
            )
        base, _, rest = line.partition("[")

        rest = rest.strip()
        if not rest.endswith("]"):
            raise MapParserError(
                l_index,
                "Malformed metadata: missing ']' at the end " +
                "or unexpected trailing text.")
        raw_metadata = f"[{rest}"
        data = base.split()
        return (data, raw_metadata)

    def _parse_zones(self, line: str, l_index: int) -> Zone:
        """Parses a hub definition line into a validated `Zone` model.

        Handles `start_hub`, `end_hub`, and standard `hub` directives,
        extracting coordinates and optional bracketed metadata.

        Args:
            line: Stripped map line defining a zone.
            l_index: Current line number for error reporting.

        Returns:
            A validated `Zone` instance populated with coordinates and
            metadata.

        Raises:
            MapParserError: If the line syntax is malformed, coordinates
                are not valid integers, metadata is empty, or Pydantic
                model validation fails.
        """
        if len(line.split(":")) != 2:
            raise MapParserError(l_index, f"Invalid syntax in: '{line}'." +
                                 " Lines can't contain more than one ':'.")
        key, data = line.split(":")
        try:
            if "[" in data:
                data_lst, metadata = self._format_metadata(
                    l_index, data.strip())
                if len(data_lst) != 3:
                    raise MapParserError(
                        l_index, f"Invalid zone syntax in: '{line}'.")
                name, x_str, y_str = data_lst
                d_meta = self._unpack_zone_metadata(metadata, l_index)
                if not d_meta:
                    raise MapParserError(
                            l_index, f"Invalid syntax in: '{line}'." +
                            " Metadata is empty.")
                i_x = int(x_str.strip())
                i_y = int(y_str.strip())
                if key == "start_hub":
                    zone = Zone(
                        name=name, x=int(i_x), y=int(i_y),
                        l_index=l_index, is_start=True,
                        type=d_meta["zone"],
                        color=d_meta["color"])
                elif key == "end_hub":
                    zone = Zone(
                        name=name, x=int(i_x), y=int(i_y),
                        l_index=l_index, is_end=True,
                        type=d_meta["zone"],
                        color=d_meta["color"])
                else:
                    zone = Zone(
                        name=name, x=int(i_x), y=int(i_y),
                        l_index=l_index, type=d_meta["zone"],
                        max_drones=d_meta["max_drones"],
                        color=d_meta["color"])
                return zone
            else:
                if len(data.strip().split()) != 3:
                    raise MapParserError(
                        l_index,
                        f"Invalid zone syntax in: '{line}'.")
                name, x_str, y_str = data.strip().split()
                i_x = int(x_str.strip())
                i_y = int(y_str.strip())
                if key == "start_hub":
                    zone = Zone(
                        name=name, x=int(i_x), y=int(i_y),
                        is_start=True, l_index=l_index)
                elif key == "end_hub":
                    zone = Zone(
                        name=name, x=int(i_x), y=int(i_y),
                        is_end=True, l_index=l_index)
                else:
                    zone = Zone(
                        name=name, x=int(i_x), y=int(i_y), l_index=l_index)
            return zone

        except ValidationError as error:
            err = error.errors()[0]
            field = err["loc"][0]
            msg = err["msg"].removeprefix("Value error, ")
            if not msg.endswith("."):
                msg = msg + "."
            if field == "type":
                field = "zone"
            raise MapParserError(
                l_index, f"Invalid '{field}': {msg}")
        except ValueError as e:
            error_split = e.__str__().split(" ")
            inner: str = ""
            for string in error_split:
                if (string.startswith("'") and string.endswith("'")):
                    inner = string
            if not inner:
                msg = "Coordinates should be a valid integer."
            else:
                msg = f"Coordinates should be a valid integer. got: {inner}"
            raise MapParserError(l_index, msg)

    def _parse_connections(self, line: str, l_index: int) -> Connection:
        """Parses a connection line into a validated `Connection` model.

        Extracts the two endpoint zone names and optional
        `max_link_capacity` metadata.

        Args:
            line: Stripped map line defining a connection.
            l_index: Current line number for error reporting.

        Returns:
            A validated `Connection` instance linking two zones.

        Raises:
            MapParserError: If the line lacks a valid `<zone_a>-<zone_b>`
                pair, contains multiple colons, or includes empty or
                unsupported metadata tags.
        """
        if len(line.split(":")) != 2:
            raise MapParserError(l_index, f"Invalid syntax in: '{line}'." +
                                 "\nLines can't contain more than one ':'.")
        _, data = line.split(":")
        tokens, metadata = self._format_metadata(l_index, data.strip())
        if len(tokens) != 1 or tokens[0].count("-") != 1:
            raise MapParserError(
                l_index,
                f"Invalid syntax in: '{line}'. Expected '<zone_a>-<zone_b>'."
            )
        zone_a, zone_b = tokens[0].split("-")

        if metadata:
            inner = metadata[1:-1].strip()
            if not inner:
                raise MapParserError(
                    l_index,
                    f"Invalid syntax in: '{line}'. Metadata is empty."
                )
            for token in inner.split():
                tag_key = token.split("=", 1)[0]
                if tag_key != "max_link_capacity":
                    raise MapParserError(
                        l_index,
                        f"Invalid metadata tag '{tag_key}'" +
                        f" for connection in: '{line}'."
                    )
            d_meta = self._unpack_conn_metadata(metadata, l_index)
            if not d_meta["max_link_capacity"].isdigit():
                raise MapParserError(
                    l_index,
                    f"Invalid metadata '{tag_key}'" +
                    f" for connection in: '{line}'."
                    f"max_link_capacity should be a valid positive integer."
                )
            if int(d_meta["max_link_capacity"]) < 1:
                raise MapParserError(
                    l_index,
                    f"Invalid '{tag_key}'. " +
                    "Input should be greater than or equal to 1, " +
                    f"got: '{d_meta['max_link_capacity']}'"
                )
            return Connection(
                zone_a=zone_a.strip(),
                zone_b=zone_b.strip(),
                l_index=l_index,
                max_link_capacity=d_meta["max_link_capacity"]
            )
        return Connection(
            zone_a=zone_a.strip(),
            zone_b=zone_b.strip(),
            l_index=l_index
        )

    def parse_map(self, filename: str) -> Map:
        """Reads and parses a map configuration file into a `Map` object.

        Skips blank lines and comments (`#`), enforces that `nb_drones`
        appears first, and validates all zone and connection definitions.

        Args:
            filename: Path to the map file to read.

        Returns:
            A fully constructed and graph-validated `Map` instance.

        Raises:
            MapParserError: If the file cannot be opened, is empty, has
                an invalid directive order, defines duplicate zones, or
                references undefined zones in a connection.
        """
        nb_drones: int | None = None
        zones: dict[str, Zone] = {}
        connections: list[Connection] = []
        try:
            with open(filename, "r") as file:
                for l_index, raw_line in enumerate(file, start=1):
                    line = raw_line.strip()
                    if not line or line.startswith("#"):
                        continue
                    if nb_drones is None:
                        if not line.startswith("nb_drones:"):
                            msg = "The first line must define "
                            suffix = "'nb_drones: <positive int>'."
                            raise MapParserError(l_index, msg + suffix)
                        nb_drones = self._parse_nb_drones(line, l_index)
                        continue
                    try:
                        if line.startswith(("start_hub:", "end_hub:", "hub:")):
                            zone = self._parse_zones(line, l_index)
                            if zone.name in zones:
                                raise MapParserError(
                                    l_index,
                                    f"Duplicated zone: '{zone.name}'.")
                            zones[zone.name] = zone
                        elif line.startswith("connection:"):
                            conn = self._parse_connections(line, l_index)
                            if (conn.zone_a not in zones
                                    or conn.zone_b not in zones):
                                raise MapParserError(
                                    l_index,
                                    f"Connection '{conn.zone_a}-{conn.zone_b}'"
                                    + " references an undefined zone.")
                            connections.append(conn)
                        else:
                            raise MapParserError(
                                l_index,
                                f"Unknown instruction: '{line}'.")
                    except Exception as error:
                        raise error
        except OSError as error:
            raise MapParserError(0, f"Couldn't open the file: {error}")
        if nb_drones is None:
            raise MapParserError(
                0,
                "Empty file.")
        return Map(nb_drones=nb_drones, zones=zones,
                   connections=connections, l_index=l_index)
