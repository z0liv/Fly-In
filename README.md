*This project has been created as part of the 42 curriculum by omarquez.*

# Fly In

## Description

**Fly-in** is an autonomous drone routing and fleet simulation engine. Given a map configuration file describing hubs (zones), bidirectional connections, fleet size, and capacity constraints, the program computes conflict-free trajectories to guide all drones from a `start_hub` to an `end_hub` in the minimum number of simulation turns.

The system handles multiple zone behaviors (`normal`, `priority`, `restricted`, and `blocked`), multi-turn transits into restricted zones, simultaneous movement validation, and ANSI colorized terminal output.

### Algorithm and Implementation:
---
**1.Map Parsing & Graph Validation** (`src/parse.py`, `src/models/`)
- **Line-by-line Parser** (`Parser`): Parses `nb_drones`, hub definitions (`start_hub`, `end_hub`, `hub`), and connection directives while reporting exact line numbers on syntax or semantic errors (MapParserError).

- **Domain Models** (Pydantic):

- `Zone` & `ZoneType`: Validates coordinates, naming rules (no spaces or dashes), capacities (`max_drones`), and traversal costs (`0.999` for `priority`, `1.0` for `normal`, `2.0` for `restricted`, and impassable for `blocked`).

- `Connection`: Prevents self-loops, enforces `max_link_capacity`, and generates an order-independent `canonical_id`.

- `Map`: Builds an adjacency list, enforces unique start/end hubs, rejects duplicate connections, and performs an initial Breadth-First Search (`solve_map_bfs`) to verify basic reachability before planning.

**2.Routing Strategy**: Space-Time A* (`src/pathfinder.py`, `src/reservation_table.py`, `src/planner.py`)
To coordinate multiple drones without violating zone or connection capacities, the planner uses **Cooperative Space-Time A***:

- **Admissible Heuristic** (`compute_reverse_heuristic`): Runs a reverse Dijkstra search starting from `end_hub` to compute the minimum unobstructed traversal cost from every zone to the goal.

- **State Space** (`(zone, turn)`): Each node in the A* search represents being at a specific zone at a specific turn. At each step, a drone can either wait in place (`turn + 1`, with a small tie-breaking penalty `0.0001` outside the start hub to avoid unnecessary delays) or move to an accessible neighbor (`turn + 1`, or `turn + 2` for `restricted` zones).

- **Reservation Table** (`ReservationTable`): Trajectories are planned sequentially for each drone (`D1` through `Dn`) and committed to a space-time occupancy table tracking `(zone, turn)` and `(connection, turn)` usage. Subsequent drones automatically route around occupied bottlenecks or wait until capacity frees up.

**3.Simulation Engine** (`src/simulation.py`)
`SimulationEngine` executes the planned moves turn by turn, independently verifying capacity release (departing drones and completed restricted transits) before validating new entries into connections and target zones.

### Documentation of the Visual Representation:
---
The project provides real-time visual feedback directly in the terminal via the `Color` utility (`src/colors.py`):

- Maps zone `color` metadata tags (such as `red`, `green`, `blue`, `cyan`, `yellow`, `orange`, `purple`, `magenta`, `rainbow`, etc.) to 256-color/RGB ANSI escape codes.

- Colorizes both single-zone arrivals (`D1-hub_a`) and connection transits (`D1-hub_a-hub_b`) using each zone's respective color while keeping delimiters and drone identifiers in default terminal formatting.

Automatically disables ANSI codes when output is not a TTY so automated grading scripts receive clean plain text.

## Instructions:

### Prerequisites

- Python **3.10** or higher
- **GNU Make**
- `pip` (used automatically by the `Makefile` to set up the virtual environment and install dependencies)

### Installation

1. Clone the repository and enter the project directory:
   ```bash
   git clone <url>
   cd <repo_name>
   ```
2. Set up the virtual environment and install all required dependencies (`pydantic`, `flake8`, `mypy`) using the Makefile:
    ```bash
    make install
    ```
### Makefile Targets

The project includes a `Makefile` to automate environment setup, execution, static analysis, and cleanup:

| Target | Description |
| :--- | :--- |
| `make install` | Creates the virtual environment and installs dependencies from `requirements.txt`. |
| `make run` | Runs the simulation with the default map configured in the `Makefile` (or via `MAP=<path>`). |
| `make lint` | Runs `flake8` and `mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs` to verify PEP 8 compliance and static typing. |
| `make lint-strict` | Runs `flake8` and `mypy . --strict` to verify PEP 8 compliance and strict static typing. |
| `make clean` | Removes temporary cache files (`__pycache__`, `.mypy_cache`, `.pytest_cache`). |

### Execution

You can run the simulation either through `make` or directly using the virtual environment interpreter, using the default provided map file '`map.txt`':

- **Using the Makefile:**
  ```bash
  make
  ```
### Example input with the expected output:
```txt
# Easy Level 1: Simple linear path
nb_drones: 2

start_hub: start 0 0 [color=green]
hub: waypoint1 1 0 [color=blue]
hub: waypoint2 2 0 [color=blue]
end_hub: goal 3 0 [color=red]

connection: start-waypoint1
connection: waypoint1-waypoint2
connection: waypoint2-goal
```
#### Output Format
```txt
D1-waypoint1
D1-waypoint2 D2-waypoint1
D1-goal D2-waypoint2
D2-goal
```
- Each line printed to standard output (`stdout`) corresponds to one simulation turn and lists the movements executed during that turn:
  - Entering a standard or priority zone: `D<id>-<zone_name>`
  - Initiating a 2-turn transit toward a restricted zone: `D<id>-<origin_zone>-<restricted_zone>`
  - Completing the transit into the restricted zone on the following turn: `D<id>-<restricted_zone>`
- When `stdout` is connected to an interactive terminal (`sys.stdout.isatty()`), zone names are automatically rendered using their configured ANSI colors. Redirecting output to a file or pipe outputs plain text without escape sequences.

### Code Quality & Static Analysis

Run the linter and type checker via the `Makefile`:

```bash
make lint

make lint-strict
```

## Resources:
### Pathfinding & Multi-Agent Routing:~

- [Understanding A* algorithm](https://medium.com/@matilitheory/implementing-a-simple-pathfinding-algorithm-a-from-scratch-b41127f35d75)

- [Base to implement A* algorithm](https://www.datacamp.com/tutorial/a-star-algorithm?dc_referrer=https%3A%2F%2Fwww.google.com%2F)

### Python & Tooling Documentation:

- [Pydantic V2 Documentation](https://pydantic.dev/docs/validation/latest/get-started/)

- [Python heapq & collections.deque Documentation — Priority queues and BFS traversal](https://docs.python.org/3/library/heapq.html)

### Visual Web to Help understanding of the moves:

- [Visualizer](https://fly-in.ahmadkailany.com/)

### AI Usage:

AI assistance was used during development for reviewing edge cases in map syntax validation, discussing space-time reservation data structures, drafting Google-style docstrings, and structuring this documentation. All architecture decisions, core logic, and testing were implemented and verified by the author.
