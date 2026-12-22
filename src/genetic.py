import json
import random
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

from astar import SearchResult, astar_search
from grid_env import GridMaze
from rules import MAX_WEIGHT, MIN_WEIGHT, RuleSet, random_rule_set

RESULT_FILE = Path(__file__).resolve().parent.parent / "results" / "evolved_rules.json"

# Egitim haritalari. Testte "gorulmemis" harita icin 1000'den kucuk seed kullanin.
TRAIN_SIZE = 20
TRAIN_OBSTACLE_PROBS = (0.20, 0.25, 0.30)
TRAIN_SEEDS = range(1000, 1012)

# En kisa yoldan sapmanin cezasi, dugum kazancindan agir basmalidir.
PATH_PENALTY = 5.0


@dataclass
class GAConfig:
    population_size: int = 30
    generations: int = 25
    tournament_size: int = 3
    crossover_rate: float = 0.9
    mutation_rate: float = 0.15
    elite_count: int = 2
    seed: int = 42


@dataclass
class GAResult:
    best: RuleSet
    best_fitness: float
    best_history: List[float]  # her neslin en iyi fitness degeri
    mean_history: List[float]  # her neslin ortalama fitness degeri


def training_mazes() -> List[GridMaze]:
    return [
        GridMaze(TRAIN_SIZE, TRAIN_SIZE, prob, seed=seed)
        for prob in TRAIN_OBSTACLE_PROBS
        for seed in TRAIN_SEEDS
    ]


def fitness(rules: RuleSet, mazes: Sequence[GridMaze], baselines: Sequence[SearchResult]) -> float:
    """
    Kucuk deger daha iyidir; 1.0 standart A* ile ayni demektir.
    Dugum orani + en kisa yoldan sapma cezasi, haritalar uzerinde ortalanir.
    """
    total = 0.0
    for maze, base in zip(mazes, baselines):
        result = astar_search(maze, rules)
        extra_path = (result.path_length - base.path_length) / base.path_length
        total += result.node_expansions / base.node_expansions + PATH_PENALTY * extra_path
    return total / len(mazes)


def select(ranked: Sequence[RuleSet], config: GAConfig, rng: random.Random) -> RuleSet:
    """Turnuva secilimi. ranked iyiden kotuye sirali oldugu icin en kucuk indeks kazanir."""
    return ranked[min(rng.sample(range(len(ranked)), config.tournament_size))]


def crossover(a: RuleSet, b: RuleSet, config: GAConfig, rng: random.Random) -> RuleSet:
    """Duzgun (uniform) caprazlama: her gen esit olasilikla bir ebeveynden gelir."""
    if rng.random() >= config.crossover_rate:
        return a
    return RuleSet(tuple(rng.choice(pair) for pair in zip(a.weights, b.weights)))


def mutate(rules: RuleSet, config: GAConfig, rng: random.Random) -> RuleSet:
    """Her gen mutation_rate olasilikla yeni bir rastgele agirlik alir."""
    return RuleSet(tuple(
        rng.randint(MIN_WEIGHT, MAX_WEIGHT) if rng.random() < config.mutation_rate else weight
        for weight in rules.weights
    ))


def evolve(mazes: Sequence[GridMaze], config: GAConfig) -> GAResult:
    rng = random.Random(config.seed)
    baselines = [astar_search(maze) for maze in mazes]
    scores: Dict[Tuple[int, ...], float] = {}

    def score(rules: RuleSet) -> float:
        if rules.weights not in scores:
            scores[rules.weights] = fitness(rules, mazes, baselines)
        return scores[rules.weights]

    population = [random_rule_set(rng) for _ in range(config.population_size)]
    best_history: List[float] = []
    mean_history: List[float] = []

    for generation in range(config.generations):
        population.sort(key=score)
        best_history.append(score(population[0]))
        mean_history.append(sum(map(score, population)) / len(population))
        if generation == config.generations - 1:
            break

        next_population = population[: config.elite_count]
        while len(next_population) < config.population_size:
            parent_a = select(population, config, rng)
            parent_b = select(population, config, rng)
            child = crossover(parent_a, parent_b, config, rng)
            next_population.append(mutate(child, config, rng))
        population = next_population

    return GAResult(population[0], best_history[-1], best_history, mean_history)


def save_result(result: GAResult, config: GAConfig, path: Path = RESULT_FILE) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "weights": result.best.to_dict(),
        "fitness": result.best_fitness,
        "config": asdict(config),
        "best_history": result.best_history,
        "mean_history": result.mean_history,
    }
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def load_evolved_rules(path: Path = RESULT_FILE) -> RuleSet:
    return RuleSet.from_dict(json.loads(path.read_text(encoding="utf-8"))["weights"])


def main():
    config = GAConfig()
    mazes = training_mazes()
    print(f"{len(mazes)} egitim haritasi, {config.population_size} birey, {config.generations} nesil")
    result = evolve(mazes, config)

    for i, (best, mean) in enumerate(zip(result.best_history, result.mean_history), start=1):
        print(f"Nesil {i:2d}  en iyi: {best:.3f}  ortalama: {mean:.3f}")
    print(f"\nEvrimlesen kurallar (fitness {result.best_fitness:.3f}, standart A* = 1.000):")
    print(result.best.describe())
    save_result(result, config)
    print(f"\nKaydedildi: {RESULT_FILE}")


if __name__ == "__main__":
    main()
