from astar import astar_search
from grid_env import GridMaze


def main():
    maze = GridMaze(width=15, height=15, obstacle_prob=0.25, seed=42)
    result = astar_search(maze)

    print(f"Cozum bulundu mu: {result.found}")
    print(f"Yol uzunlugu    : {result.path_length}")
    print(f"Genisletilen dugum: {result.node_expansions}")
    print(f"Sure (ms)       : {result.runtime_ms:.3f}")
    print("\nLabirent ve Bulunan Yol (*):")
    print(maze.render(result.path))


if __name__ == "__main__":
    main()
