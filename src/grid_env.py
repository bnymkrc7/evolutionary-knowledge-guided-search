import random
from collections import deque
from typing import List, Optional, Tuple

Coord = Tuple[int, int]


class GridMaze:
    """2D Grid Labirent ortami (0: bos, 1: engel)."""

    # Yukari, Asagi, Sol, Sag
    ACTIONS: List[Tuple[str, Coord]] = [
        ("UP", (-1, 0)),
        ("DOWN", (1, 0)),
        ("LEFT", (0, -1)),
        ("RIGHT", (0, 1)),
    ]

    def __init__(
        self,
        width: int = 20,
        height: int = 20,
        obstacle_prob: float = 0.25,
        seed: Optional[int] = None,
    ):
        self.width = width
        self.height = height
        self.obstacle_prob = obstacle_prob
        self.start: Coord = (0, 0)
        self.goal: Coord = (height - 1, width - 1)
        self.grid: List[List[int]] = []
        self._generate_solvable_grid(seed)

    def _generate_solvable_grid(self, seed: Optional[int]) -> None:
        rng = random.Random(seed)
        while True:
            self.grid = [
                [1 if rng.random() < self.obstacle_prob else 0 for _ in range(self.width)]
                for _ in range(self.height)
            ]
            self.grid[self.start[0]][self.start[1]] = 0
            self.grid[self.goal[0]][self.goal[1]] = 0
            if self._is_solvable():
                break

    def _is_solvable(self) -> bool:
        visited = {self.start}
        queue = deque([self.start])
        while queue:
            r, c = queue.popleft()
            if (r, c) == self.goal:
                return True
            for _, (dr, dc) in self.ACTIONS:
                nr, nc = r + dr, c + dc
                if self.is_free(nr, nc) and (nr, nc) not in visited:
                    visited.add((nr, nc))
                    queue.append((nr, nc))
        return False

    def is_free(self, r: int, c: int) -> bool:
        return (
            0 <= r < self.height
            and 0 <= c < self.width
            and self.grid[r][c] == 0
        )

    def get_neighbors(self, pos: Coord) -> List[Tuple[str, Coord]]:
        r, c = pos
        neighbors = []
        for action_name, (dr, dc) in self.ACTIONS:
            nr, nc = r + dr, c + dc
            if self.is_free(nr, nc):
                neighbors.append((action_name, (nr, nc)))
        return neighbors

    def render(self, path: Optional[List[Coord]] = None) -> str:
        path_set = set(path) if path else set()
        lines = []
        for r in range(self.height):
            row_chars = []
            for c in range(self.width):
                if (r, c) == self.start:
                    row_chars.append("S")
                elif (r, c) == self.goal:
                    row_chars.append("G")
                elif (r, c) in path_set:
                    row_chars.append("*")
                elif self.grid[r][c] == 1:
                    row_chars.append("#")
                else:
                    row_chars.append(".")
            lines.append(" ".join(row_chars))
        return "\n".join(lines)
