import random
from dataclasses import dataclass
from typing import Callable, Dict, List, Tuple

from astar import manhattan
from grid_env import Coord, GridMaze

# Kural kosulu: (maze, current, next_pos) -> deger (kosullu kurallarda 0 veya 1)
Condition = Callable[[GridMaze, Coord, Coord], float]

MIN_WEIGHT = -3
MAX_WEIGHT = 3


@dataclass(frozen=True)
class Rule:
    name: str
    description: str
    condition: Condition


def _moves_toward_goal(maze: GridMaze, current: Coord, nxt: Coord) -> float:
    return float(manhattan(nxt, maze.goal) < manhattan(current, maze.goal))


def _follows_main_axis(maze: GridMaze, current: Coord, nxt: Coord) -> float:
    if not _moves_toward_goal(maze, current, nxt):
        return 0.0
    row_gap = abs(maze.goal[0] - current[0])
    col_gap = abs(maze.goal[1] - current[1])
    moves_vertically = nxt[0] != current[0]
    return float(row_gap >= col_gap if moves_vertically else col_gap >= row_gap)


def _enters_dead_end(maze: GridMaze, current: Coord, nxt: Coord) -> float:
    return float(nxt != maze.goal and len(maze.get_neighbors(nxt)) <= 1)


def _enters_open_area(maze: GridMaze, current: Coord, nxt: Coord) -> float:
    return float(len(maze.get_neighbors(nxt)) >= 3)


def _goal_side_blocked(maze: GridMaze, current: Coord, nxt: Coord) -> float:
    if nxt == maze.goal:
        return 0.0
    distance = manhattan(nxt, maze.goal)
    return float(all(manhattan(n, maze.goal) > distance for _, n in maze.get_neighbors(nxt)))


def _closeness_to_goal(maze: GridMaze, current: Coord, nxt: Coord) -> float:
    return -float(manhattan(nxt, maze.goal))


# Kromozomdaki gen sirasi bu listenin sirasidir.
RULES: List[Rule] = [
    Rule("hedef_yonu", "Hedef o yondeyse ve o yon bossa", _moves_toward_goal),
    Rule("ana_eksen", "Hedefe en uzak kalinan eksende ilerliyorsa", _follows_main_axis),
    Rule("cikmaz_sokak", "Gidilen hucre cikmaz sokaksa", _enters_dead_end),
    Rule("acik_alan", "Gidilen hucrenin en az 3 bos komsusu varsa", _enters_open_area),
    Rule("hedef_yonu_kapali", "Gidilen hucreden hedefe dogru yol kapaliysa", _goal_side_blocked),
    Rule("hedefe_yakinlik", "Gidilen hucre hedefe ne kadar yakinsa o kadar", _closeness_to_goal),
]


@dataclass(frozen=True)
class RuleSet:
    """
    Kromozom: her kural icin bir tam sayi agirlik.
    Pozitif: oncelik ver, negatif: ceza ver, 0: kural pasif.
    Nesne dogrudan astar_search'e rule_evaluator olarak verilebilir.
    """

    weights: Tuple[int, ...]

    def __post_init__(self) -> None:
        if len(self.weights) != len(RULES):
            raise ValueError(f"{len(RULES)} agirlik bekleniyor, {len(self.weights)} verildi")

    def __call__(self, maze: GridMaze, current: Coord, action_name: str, nxt: Coord) -> float:
        score = sum(
            weight * rule.condition(maze, current, nxt)
            for weight, rule in zip(self.weights, RULES)
            if weight
        )
        return -score  # A* kucuk degeri once secer

    @classmethod
    def from_dict(cls, weights: Dict[str, int]) -> "RuleSet":
        """Ornek: RuleSet.from_dict({"hedef_yonu": 2, "cikmaz_sokak": -3}). Yazilmayan kural pasiftir."""
        unknown = set(weights) - {rule.name for rule in RULES}
        if unknown:
            raise ValueError(f"Bilinmeyen kural: {sorted(unknown)}")
        return cls(tuple(weights.get(rule.name, 0) for rule in RULES))

    def to_dict(self) -> Dict[str, int]:
        return {rule.name: weight for rule, weight in zip(RULES, self.weights)}

    def describe(self) -> str:
        """Aktif kurallari mutlak agirligi en buyuk olandan baslayarak okunabilir bicimde listeler."""
        active = [(w, rule) for w, rule in zip(self.weights, RULES) if w]
        active.sort(key=lambda item: -abs(item[0]))
        if not active:
            return "(aktif kural yok)"
        return "\n".join(
            f"- {rule.description} -> {'ONCELIK VER' if w > 0 else 'CEZA VER'} (agirlik {w:+d})"
            for w, rule in active
        )


def random_rule_set(rng: random.Random) -> RuleSet:
    """Rastgele Kuralli A* (kontrol grubu) ve GA'nin baslangic populasyonu icin."""
    return RuleSet(tuple(rng.randint(MIN_WEIGHT, MAX_WEIGHT) for _ in RULES))
