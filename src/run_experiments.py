import json
import random
from pathlib import Path
from typing import Dict, List

from astar import astar_search
from genetic import RESULT_FILE, load_evolved_rules
from grid_env import GridMaze
from rules import RuleSet, random_rule_set


def get_handcrafted_rules() -> RuleSet:
    """El ile yazilmis mantikli kural agirliklari (Handcrafted Baseline)."""
    return RuleSet.from_dict(
        {
            "hedef_yonu": 2,
            "ana_eksen": 1,
            "cikmaz_sokak": -2,
            "acik_alan": 1,
            "hedef_yonu_kapali": -2,
            "hedefe_yakinlik": 1,
        }
    )


def evaluate_on_mazes(mazes: List[GridMaze], evaluator=None) -> Dict[str, float]:
    total_exp = 0
    total_ms = 0.0
    total_len = 0
    for m in mazes:
        res = astar_search(m, rule_evaluator=evaluator)
        total_exp += res.node_expansions
        total_ms += res.runtime_ms
        total_len += res.path_length
    n = len(mazes)
    return {
        "avg_expansions": total_exp / n,
        "avg_runtime_ms": total_ms / n,
        "avg_path_len": total_len / n,
    }


def save_plots(
    summary_by_scenario: Dict[str, Dict[str, Dict[str, float]]],
    history_data: Dict[str, List[float]],
    out_path: Path = Path("results/comparison_charts.png"),
) -> None:
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        print("\n[Bilgi] matplotlib kurulu degil. Grafik icin: pip install matplotlib")
        return

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))

    # 1. Grafik: 40x40 %25 ve 30x30 %30 senaryolarinda 4 yontem karsilastirmasi
    scenarios = list(summary_by_scenario.keys())
    methods = ["Standart A*", "El ile Kuralli", "Rastgele Kuralli", "Evrimsel (GA)"]
    colors = ["#718096", "#3182ce", "#e53e3e", "#38a169"]

    x = list(range(len(scenarios)))
    width = 0.2
    for idx, (method, color) in enumerate(zip(methods, colors)):
        vals = [summary_by_scenario[sc][method]["avg_expansions"] for sc in scenarios]
        offsets = [xi + (idx - 1.5) * width for xi in x]
        axes[0].bar(offsets, vals, width=width, label=method, color=color)

    axes[0].set_title("Gorulmemis Haritalarda Ortalama Genisletilen Dugum")
    axes[0].set_ylabel("Ort. Node Expansions (Dusuk = Iyi)")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(scenarios, rotation=15)
    axes[0].legend(fontsize=8)
    axes[0].grid(axis="y", linestyle="--", alpha=0.4)

    # 2. Grafik: GA Egitim Yakinsama Egrisi
    best_hist = history_data.get("best_history", [])
    mean_hist = history_data.get("mean_history", [])
    gens = list(range(1, len(best_hist) + 1))
    if best_hist:
        axes[1].plot(gens, best_hist, marker="o", linewidth=2, color="#38a169", label="En Iyi Fitness")
    if mean_hist:
        axes[1].plot(gens, mean_hist, linestyle="--", color="#3182ce", label="Populasyon Ort.")
    axes[1].set_title("GA Egitim Sureci (Normalize Dugum Orani)")
    axes[1].set_xlabel("Nesil (Generation)")
    axes[1].set_ylabel("Standart A*'a Oran (Dusuk = Iyi)")
    axes[1].legend()
    axes[1].grid(True, linestyle="--", alpha=0.4)

    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    print(f"\n[Basarili] Grafik kaydedildi: {out_path}")


def main():
    evolved_rules = load_evolved_rules(RESULT_FILE)
    handcrafted_rules = get_handcrafted_rules()
    random_rules = random_rule_set(random.Random(7))

    methods = [
        ("Standart A*", None),
        ("El ile Kuralli", handcrafted_rules),
        ("Rastgele Kuralli", random_rules),
        ("Evrimsel (GA)", evolved_rules),
    ]

    scenarios = [
        ("20x20 (%25)", 20, 20, 0.25),
        ("30x30 (%30)", 30, 30, 0.30),
        ("40x40 (%25)", 40, 40, 0.25),
        ("40x40 (%35)", 40, 40, 0.35),
    ]

    summary: Dict[str, Dict[str, Dict[str, float]]] = {}
    print("=== 4 YONTEM KARSILASTIRMASI (Her senaryoda 20 gorulmemis harita) ===")
    for sc_name, w, h, prob in scenarios:
        mazes = [GridMaze(width=w, height=h, obstacle_prob=prob, seed=1000 + i) for i in range(20)]
        summary[sc_name] = {}
        print(f"\n--- Senaryo: {sc_name} ---")
        print(f"{'Yontem':18s} | {'Ort. Dugum':>12s} | {'Ort. Sure (ms)':>14s} | {'Ort. Yol':>10s}")
        print("-" * 62)
        for m_name, evaluator in methods:
            stats = evaluate_on_mazes(mazes, evaluator)
            summary[sc_name][m_name] = stats
            print(
                f"{m_name:18s} | {stats['avg_expansions']:12.2f} | "
                f"{stats['avg_runtime_ms']:14.3f} | {stats['avg_path_len']:10.2f}"
            )

    history_data = {}
    if RESULT_FILE.exists():
        history_data = json.loads(RESULT_FILE.read_text(encoding="utf-8"))

    save_plots(summary, history_data)


if __name__ == "__main__":
    main()
