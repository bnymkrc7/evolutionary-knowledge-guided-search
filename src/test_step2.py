import random

from astar import astar_search
from genetic import load_evolved_rules
from grid_env import GridMaze
from rules import random_rule_set

MAZE_COUNT = 50
RANDOM_SET_COUNT = 10


def average_expansions(mazes, shortest, rules=None):
    total = 0
    for maze, length in zip(mazes, shortest):
        result = astar_search(maze, rules)
        # Kurallar yalnizca f esitligini bozar; yol her zaman en kisa kalmalidir.
        assert result.path_length == length
        total += result.node_expansions
    return total / len(mazes)


def main():
    evolved = load_evolved_rules()
    rng = random.Random(7)
    random_sets = [random_rule_set(rng) for _ in range(RANDOM_SET_COUNT)]

    print("Evrimlesen kurallar:")
    print(evolved.describe())
    print(f"\nEgitimde gorulmemis {MAZE_COUNT} haritada ortalama genisletilen dugum:")
    print(f"{'Harita':<14}{'Standart':>10}{'Rastgele':>10}{'Evrimlesmis':>13}")
    for size, prob in [(20, 0.25), (30, 0.30), (40, 0.25), (40, 0.35)]:
        mazes = [GridMaze(size, size, prob, seed=seed) for seed in range(MAZE_COUNT)]
        shortest = [astar_search(maze).path_length for maze in mazes]
        standard = average_expansions(mazes, shortest)
        rand = sum(average_expansions(mazes, shortest, r) for r in random_sets) / RANDOM_SET_COUNT
        evo = average_expansions(mazes, shortest, evolved)
        label = f"{size}x{size} %{prob * 100:.0f}"
        print(f"{label:<14}{standard:>10.1f}{rand:>10.1f}{evo:>13.1f}")
        assert evo < rand and evo < standard


if __name__ == "__main__":
    main()
