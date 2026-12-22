import heapq
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Set, Tuple

from grid_env import Coord, GridMaze

# Kural degerlendirici: (maze, current, action_name, next_pos) -> oncelik degeri (float, kucuk olan once secilir)
RuleEvaluator = Callable[[GridMaze, Coord, str, Coord], float]


@dataclass
class SearchResult:
    found: bool
    path: List[Coord]
    path_length: int
    node_expansions: int
    runtime_ms: float
    expanded_nodes: Set[Coord] = field(default_factory=set)


def manhattan(a: Coord, b: Coord) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def astar_search(
    maze: GridMaze,
    rule_evaluator: Optional[RuleEvaluator] = None,
) -> SearchResult:
    """
    Standart A* (veya kural destekli A*) arama algoritmasi.
    rule_evaluator verilirse, tie-breaking ve dugum onceliklendirmede kullanilir.
    """
    t0 = time.perf_counter()
    start = maze.start
    goal = maze.goal

    # (f_score, tie_breaker, g_score, current_pos)
    open_heap: List[Tuple[int, float, int, Coord]] = []
    heapq.heappush(open_heap, (manhattan(start, goal), 0.0, 0, start))

    came_from: Dict[Coord, Optional[Coord]] = {start: None}
    g_score: Dict[Coord, int] = {start: 0}
    closed = set()
    node_expansions = 0

    while open_heap:
        _, _, current_g, current = heapq.heappop(open_heap)

        if current in closed:
            continue
        closed.add(current)
        node_expansions += 1

        if current == goal:
            path = _reconstruct_path(came_from, goal)
            runtime_ms = (time.perf_counter() - t0) * 1000.0
            return SearchResult(
                found=True,
                path=path,
                path_length=len(path) - 1,
                node_expansions=node_expansions,
                runtime_ms=runtime_ms,
                expanded_nodes=closed,
            )

        for action_name, neighbor in maze.get_neighbors(current):
            if neighbor in closed:
                continue
            tentative_g = current_g + 1
            if tentative_g < g_score.get(neighbor, float("inf")):
                came_from[neighbor] = current
                g_score[neighbor] = tentative_g
                f = tentative_g + manhattan(neighbor, goal)
                # Kucuk tie_breaker degeri daha yuksek oncelik verir
                tie = rule_evaluator(maze, current, action_name, neighbor) if rule_evaluator else 0.0
                heapq.heappush(open_heap, (f, tie, tentative_g, neighbor))

    runtime_ms = (time.perf_counter() - t0) * 1000.0
    return SearchResult(
        found=False,
        path=[],
        path_length=0,
        node_expansions=node_expansions,
        runtime_ms=runtime_ms,
        expanded_nodes=closed,
    )


def _reconstruct_path(came_from: Dict[Coord, Optional[Coord]], goal: Coord) -> List[Coord]:
    path: List[Coord] = []
    cur: Optional[Coord] = goal
    while cur is not None:
        path.append(cur)
        cur = came_from[cur]
    path.reverse()
    return path
