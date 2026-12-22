import json
import random
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from astar import RuleEvaluator, SearchResult, astar_search
from genetic import RESULT_FILE, TRAIN_OBSTACLE_PROBS, TRAIN_SEEDS, TRAIN_SIZE, load_evolved_rules, training_mazes
from grid_env import GridMaze
from rules import RuleSet, random_rule_set

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
EXPERIMENT_JSON_PATH = RESULTS_DIR / "experiment_results.json"
COMPARISON_CHART_PATH = RESULTS_DIR / "comparison_charts.png"
MAZE_COMPARISON_PATH = RESULTS_DIR / "maze_comparison.png"

# Egitimde (seed 1000-1011) hic gorulmemis test haritalari: seed 0..49 (< 1000)
UNSEEN_MAZE_COUNT = 50
UNSEEN_SEEDS = range(UNSEEN_MAZE_COUNT)

# Rastgele Kuralli kontrol grubu icin tek bir sanssiz/sansli seed yerine coklu kural seti ortalamasi
RANDOM_RULE_SEED = 7
RANDOM_SET_COUNT = 10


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


def evaluate_single_evaluator(
    mazes: Sequence[GridMaze],
    evaluator: Optional[RuleEvaluator] = None,
    reference_lengths: Optional[Sequence[int]] = None,
) -> Dict[str, float]:
    """Verilen harita grubunda tek bir yontemi calistirir ve optimaliteyi dogrular."""
    total_exp = 0
    total_ms = 0.0
    total_len = 0

    for idx, maze in enumerate(mazes):
        res = astar_search(maze, rule_evaluator=evaluator)
        if not res.found:
            raise AssertionError(f"Harita #{idx} icin cozum bulunamadi!")
        if reference_lengths is not None and res.path_length != reference_lengths[idx]:
            raise AssertionError(
                f"Optimalite ihlali! Harita #{idx}: beklenen={reference_lengths[idx]}, bulunan={res.path_length}"
            )
        total_exp += res.node_expansions
        total_ms += res.runtime_ms
        total_len += res.path_length

    n = len(mazes)
    return {
        "avg_expansions": total_exp / n,
        "avg_runtime_ms": total_ms / n,
        "avg_path_len": total_len / n,
    }


def evaluate_all_methods_on_group(
    mazes: Sequence[GridMaze],
    handcrafted_rules: RuleSet,
    random_rule_sets: Sequence[RuleSet],
    evolved_rules: RuleSet,
) -> Dict[str, Dict[str, float]]:
    """4 yontemin tamamini ayni harita grubu uzerinde degerlendirir ve optimaliteyi kesin dogrular."""
    std_results: List[SearchResult] = [astar_search(m, rule_evaluator=None) for m in mazes]
    for idx, res in enumerate(std_results):
        if not res.found:
            raise AssertionError(f"Standart A* harita #{idx} uzerinde cozum bulamadi!")

    ref_lengths = [r.path_length for r in std_results]
    n = len(mazes)
    std_stats = {
        "avg_expansions": sum(r.node_expansions for r in std_results) / n,
        "avg_runtime_ms": sum(r.runtime_ms for r in std_results) / n,
        "avg_path_len": sum(ref_lengths) / n,
    }

    hand_stats = evaluate_single_evaluator(mazes, handcrafted_rules, ref_lengths)

    # Rastgele Kuralli: RANDOM_SET_COUNT farkli rastgele kural setinin ortalamasi
    rand_runs = [evaluate_single_evaluator(mazes, r_set, ref_lengths) for r_set in random_rule_sets]
    k = len(rand_runs)
    rand_stats = {
        "avg_expansions": sum(r["avg_expansions"] for r in rand_runs) / k,
        "avg_runtime_ms": sum(r["avg_runtime_ms"] for r in rand_runs) / k,
        "avg_path_len": sum(r["avg_path_len"] for r in rand_runs) / k,
    }

    evo_stats = evaluate_single_evaluator(mazes, evolved_rules, ref_lengths)

    group_summary = {
        "Standart A*": std_stats,
        "El ile Kurallı": hand_stats,
        "Rastgele Kurallı": rand_stats,
        "Evrimsel (GA)": evo_stats,
    }

    base_exp = std_stats["avg_expansions"]
    for m_name, stats in group_summary.items():
        reduction_pct = (1.0 - stats["avg_expansions"] / base_exp) * 100.0
        stats["expansion_reduction_pct"] = reduction_pct
        stats["optimality_preserved"] = True

    return group_summary


def print_group_table(title: str, group_stats: Dict[str, Dict[str, float]]) -> None:
    print(f"\n--- {title} ---")
    print(
        f"{'Yöntem':<18} | {'Ort. Düğüm':>11} | {'İyileşme (%)':>12} | "
        f"{'Ort. Süre (ms)':>14} | {'Ort. Yol':>9}"
    )
    print("-" * 76)
    for m_name, stats in group_stats.items():
        print(
            f"{m_name:<18} | {stats['avg_expansions']:11.2f} | "
            f"{stats['expansion_reduction_pct']:+11.2f}% | "
            f"{stats['avg_runtime_ms']:14.3f} | {stats['avg_path_len']:9.2f}"
        )


def save_plots(
    test_summary: Dict[str, Dict[str, Dict[str, float]]],
    history_data: Dict[str, List[float]],
    out_path: Path = COMPARISON_CHART_PATH,
) -> None:
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        print("\n[Bilgi] matplotlib kurulu değil. Grafik üretimi için: pip install matplotlib")
        return

    out_path.parent.mkdir(parents=True, exist_ok=True)
    plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Segoe UI", "Arial"]
    plt.rcParams["axes.unicode_minus"] = False

    fig, axes = plt.subplots(1, 2, figsize=(14.5, 5.6))

    # 1. Grafik: 4 Görülmemiş Test Senaryosunda 4 Yöntem Karşılaştırması
    scenarios = list(test_summary.keys())
    methods = [
        ("Standart A*", "Standart A*", "#64748b"),
        ("El ile Kurallı", "El ile Kurallı A*", "#2563eb"),
        ("Rastgele Kurallı", f"Rastgele Kurallı A* ({RANDOM_SET_COUNT} Set Ort.)", "#dc2626"),
        ("Evrimsel (GA)", "Evrimsel (GA) Kurallı A*", "#16a34a"),
    ]

    x = list(range(len(scenarios)))
    width = 0.19
    max_val = 0.0
    for idx, (key, label, color) in enumerate(methods):
        vals = [test_summary[sc][key]["avg_expansions"] for sc in scenarios]
        max_val = max(max_val, max(vals))
        offsets = [xi + (idx - 1.5) * width for xi in x]
        bars = axes[0].bar(
            offsets,
            vals,
            width=width,
            label=label,
            color=color,
            edgecolor="#1e293b",
            linewidth=0.5,
            zorder=3,
        )
        for bar, val in zip(bars, vals):
            axes[0].text(
                bar.get_x() + bar.get_width() / 2.0,
                bar.get_height() + 8,
                f"{val:.1f}",
                ha="center",
                va="bottom",
                fontsize=7.5,
                fontweight="bold" if key == "Evrimsel (GA)" else "normal",
                color="#0f172a",
            )

    axes[0].set_title(
        f"Görülmemiş Test Haritalarında Ortalama Genişletilen Düğüm\n(Her Senaryoda {UNSEEN_MAZE_COUNT} Harita, seed 0–{UNSEEN_MAZE_COUNT - 1})",
        fontsize=11.5,
        fontweight="bold",
        pad=10,
    )
    axes[0].set_ylabel("Ortalama Genişletilen Düğüm Sayısı (Düşük = İyi)", fontsize=10)
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(scenarios, fontsize=10)
    axes[0].set_ylim(0, max_val * 1.15)
    axes[0].legend(fontsize=8.5, loc="upper left", framealpha=0.95)
    axes[0].grid(axis="y", linestyle="--", alpha=0.45, zorder=0)

    # 2. Grafik: GA Eğitim Yakınsama Eğrisi
    best_hist = history_data.get("best_history", [])
    mean_hist = history_data.get("mean_history", [])
    gens = list(range(1, len(best_hist) + 1))

    if mean_hist:
        axes[1].plot(
            gens,
            mean_hist,
            linestyle="--",
            marker="s",
            markersize=3.5,
            linewidth=1.6,
            color="#2563eb",
            alpha=0.85,
            label="Popülasyon Ortalaması",
        )
    if best_hist:
        axes[1].plot(
            gens,
            best_hist,
            marker="o",
            markersize=4.5,
            linewidth=2.2,
            color="#16a34a",
            label="En İyi Birey (Best Fitness)",
        )
        # Yakınsama noktası (11. nesil)
        min_fit = min(best_hist)
        conv_gen = best_hist.index(min_fit) + 1
        axes[1].scatter([conv_gen], [min_fit], color="#dc2626", s=55, zorder=5)
        axes[1].annotate(
            f"Yakınsama: {conv_gen}. Nesil\n(Fitness = {min_fit:.4f})",
            xy=(conv_gen, min_fit),
            xytext=(conv_gen + 1.5, min_fit + 0.08),
            arrowprops={"arrowstyle": "->", "color": "#dc2626", "lw": 1.2},
            fontsize=8.5,
            fontweight="bold",
            color="#991b1b",
            bbox={"boxstyle": "round,pad=0.3", "fc": "#fef2f2", "ec": "#fca5a5"},
        )

    axes[1].set_title(
        "GA Eğitim Süreci Yakınsama Eğrisi\n(36 Eğitim Haritası, 20x20, seed 1000–1011)",
        fontsize=11.5,
        fontweight="bold",
        pad=10,
    )
    axes[1].set_xlabel("Nesil (Generation)", fontsize=10)
    axes[1].set_ylabel("Standart A*'a Göre Normalize Düğüm Oranı (Düşük = İyi)", fontsize=10)
    axes[1].legend(fontsize=9, loc="upper right", framealpha=0.95)
    axes[1].grid(True, linestyle="--", alpha=0.45)

    plt.tight_layout()
    plt.savefig(out_path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    print(f"[Başarılı] Karşılaştırma grafiği kaydedildi: {out_path}")


def save_maze_comparison(
    evolved_rules: RuleSet,
    width: int = 30,
    height: int = 30,
    obstacle_prob: float = 0.30,
    seed: int = 3,
    out_path: Path = MAZE_COMPARISON_PATH,
) -> Dict[str, object]:
    """
    Daha önce görülmemiş bir test haritasında (seed < 1000) Standart A* ile
    Evrimsel (GA) Kurallı A* yöntemlerinin genişlettiği düğümleri ve bulduğu
    en kısa yolu yan yana görselleştirir.
    """
    maze = GridMaze(width=width, height=height, obstacle_prob=obstacle_prob, seed=seed)
    res_std = astar_search(maze, rule_evaluator=None)
    res_evo = astar_search(maze, rule_evaluator=evolved_rules)

    assert res_std.found and res_evo.found, "Örnek labirentte çözüm bulunamadı!"
    assert res_std.path_length == res_evo.path_length, "Örnek labirentte optimalite bozuldu!"

    reduction_pct = (1.0 - res_evo.node_expansions / res_std.node_expansions) * 100.0
    info = {
        "scenario": f"{width}x{height} (%{int(obstacle_prob * 100)} Engel)",
        "seed": seed,
        "path_length": res_std.path_length,
        "standard_expansions": res_std.node_expansions,
        "evolved_expansions": res_evo.node_expansions,
        "expansion_reduction_pct": round(reduction_pct, 2),
    }

    try:
        import matplotlib.patches as mpatches
        import matplotlib.pyplot as plt
        from matplotlib.colors import ListedColormap
    except ImportError:
        print("\n[Bilgi] matplotlib kurulu değil. Labirent görseli atlandı.")
        return info

    out_path.parent.mkdir(parents=True, exist_ok=True)
    plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Segoe UI", "Arial"]
    plt.rcParams["axes.unicode_minus"] = False

    # Renk kodları:
    # 0: Boş (Ziyaret Edilmedi), 1: Engel (Duvar), 2: Genişletilen Düğüm,
    # 3: En Kısa Yol, 4: Başlangıç (S), 5: Hedef (G)
    cmap = ListedColormap([
        "#f8fafc",  # 0: Boş hücre
        "#1e293b",  # 1: Duvar / Engel
        "#93c5fd",  # 2: Genişletilen (Explored) düğüm
        "#16a34a",  # 3: Bulunan en kısa yol
        "#f59e0b",  # 4: Başlangıç (S)
        "#dc2626",  # 5: Hedef (G)
    ])

    def build_matrix(res: SearchResult) -> List[List[int]]:
        path_set = set(res.path)
        mat: List[List[int]] = []
        for r in range(maze.height):
            row_vals: List[int] = []
            for c in range(maze.width):
                pos = (r, c)
                if pos == maze.start:
                    row_vals.append(4)
                elif pos == maze.goal:
                    row_vals.append(5)
                elif maze.grid[r][c] == 1:
                    row_vals.append(1)
                elif pos in path_set:
                    row_vals.append(3)
                elif pos in res.expanded_nodes:
                    row_vals.append(2)
                else:
                    row_vals.append(0)
            mat.append(row_vals)
        return mat

    fig, axes = plt.subplots(1, 2, figsize=(13.5, 6.8))
    panels: List[Tuple[str, SearchResult, str]] = [
        (
            "Standart A* (Klasik Manhattan)",
            res_std,
            f"Genişletilen Düğüm: {res_std.node_expansions}  |  Yol Uzunluğu: {res_std.path_length} (Optimal)",
        ),
        (
            "Evrimsel (GA) Kurallı A*",
            res_evo,
            f"Genişletilen Düğüm: {res_evo.node_expansions} (-%{reduction_pct:.1f})  |  Yol Uzunluğu: {res_evo.path_length} (Optimal)",
        ),
    ]

    for ax, (title, res, subtitle) in zip(axes, panels):
        mat = build_matrix(res)
        ax.imshow(mat, cmap=cmap, vmin=0, vmax=5, interpolation="nearest")

        # Yol çizgisini hücre merkezlerinden geçirerek akışı belirginleştir
        if res.path:
            ys = [p[0] for p in res.path]
            xs = [p[1] for p in res.path]
            ax.plot(xs, ys, color="#052e16", linewidth=1.6, alpha=0.75)

        # Başlangıç ve Hedef harfleri
        ax.text(
            maze.start[1],
            maze.start[0],
            "S",
            ha="center",
            va="center",
            color="white",
            fontsize=9.5,
            fontweight="bold",
        )
        ax.text(
            maze.goal[1],
            maze.goal[0],
            "G",
            ha="center",
            va="center",
            color="white",
            fontsize=9.5,
            fontweight="bold",
        )

        # Hücre ızgara çizgileri
        ax.set_xticks([i - 0.5 for i in range(1, maze.width)], minor=True)
        ax.set_yticks([i - 0.5 for i in range(1, maze.height)], minor=True)
        ax.grid(which="minor", color="#cbd5e1", linestyle="-", linewidth=0.45)
        ax.tick_params(which="minor", bottom=False, left=False)
        ax.set_xticks(range(0, maze.width, 5))
        ax.set_yticks(range(0, maze.height, 5))
        ax.tick_params(labelsize=8)

        ax.set_title(f"{title}\n{subtitle}", fontsize=11, fontweight="bold", pad=8)

    legend_handles = [
        mpatches.Patch(facecolor="#f8fafc", edgecolor="#94a3b8", label="Boş Hücre (Ziyaret Edilmedi)"),
        mpatches.Patch(facecolor="#1e293b", edgecolor="#0f172a", label="Duvar / Engel"),
        mpatches.Patch(facecolor="#93c5fd", edgecolor="#3b82f6", label="Genişletilen (Explored) Düğüm"),
        mpatches.Patch(facecolor="#16a34a", edgecolor="#14532d", label="Bulunan En Kısa Yol (Optimal)"),
        mpatches.Patch(facecolor="#f59e0b", edgecolor="#b45309", label="Başlangıç (S)"),
        mpatches.Patch(facecolor="#dc2626", edgecolor="#7f1d1d", label="Hedef (G)"),
    ]

    fig.suptitle(
        f"Görülmemiş Test Haritasında Arama Uzayı Karşılaştırması — {width}x{height} (%{int(obstacle_prob * 100)} Engel, seed={seed})",
        fontsize=13,
        fontweight="bold",
        y=0.98,
    )
    fig.legend(
        handles=legend_handles,
        loc="lower center",
        ncol=3,
        fontsize=9.5,
        framealpha=0.95,
        bbox_to_anchor=(0.5, 0.01),
    )

    plt.tight_layout(rect=(0.0, 0.08, 1.0, 0.93))
    plt.savefig(out_path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    print(f"[Başarılı] Labirent karşılaştırma görseli kaydedildi: {out_path}")
    return info


def main() -> None:
    evolved_rules = load_evolved_rules(RESULT_FILE)
    handcrafted_rules = get_handcrafted_rules()
    rng = random.Random(RANDOM_RULE_SEED)
    random_rule_sets = [random_rule_set(rng) for _ in range(RANDOM_SET_COUNT)]

    # 1) Eğitim Haritaları Değerlendirmesi (36 Harita: 20x20, %20/%25/%30, seed 1000-1011)
    train_mazes = training_mazes()
    print("============================================================================")
    print(
        f"1) EĞİTİM HARİTALARI KARŞILAŞTIRMASI "
        f"({len(train_mazes)} harita: {TRAIN_SIZE}x{TRAIN_SIZE}, engel={list(TRAIN_OBSTACLE_PROBS)}, seed=1000–1011)"
    )
    print("============================================================================")
    train_summary = evaluate_all_methods_on_group(
        train_mazes, handcrafted_rules, random_rule_sets, evolved_rules
    )
    print_group_table("Eğitim Seti (36 Harita Ortalaması)", train_summary)

    # 2) Görülmemiş Test Haritaları Değerlendirmesi (4 Senaryo x 50 Harita, seed 0-49 < 1000)
    scenarios = [
        ("20x20 (%25)", 20, 20, 0.25),
        ("30x30 (%30)", 30, 30, 0.30),
        ("40x40 (%25)", 40, 40, 0.25),
        ("40x40 (%35)", 40, 40, 0.35),
    ]

    test_summary: Dict[str, Dict[str, Dict[str, float]]] = {}
    print("\n============================================================================")
    print(
        f"2) GÖRÜLMEMİŞ TEST HARİTALARI KARŞILAŞTIRMASI "
        f"(Her senaryoda {UNSEEN_MAZE_COUNT} harita, seed=0–{UNSEEN_MAZE_COUNT - 1}, Rastgele={RANDOM_SET_COUNT} kural seti ort.)"
    )
    print("============================================================================")

    for sc_name, w, h, prob in scenarios:
        mazes = [GridMaze(width=w, height=h, obstacle_prob=prob, seed=s) for s in UNSEEN_SEEDS]
        group_stats = evaluate_all_methods_on_group(
            mazes, handcrafted_rules, random_rule_sets, evolved_rules
        )
        test_summary[sc_name] = group_stats
        print_group_table(f"Test Senaryosu: {sc_name}", group_stats)

    print(
        "\n[Doğrulama Başarılı] Tüm eğitim (seed 1000–1011) ve görülmemiş test (seed 0–49) "
        "haritalarında 4 yöntemin tamamı birebir aynı en kısa yol uzunluğunu (optimaliteyi) korudu."
    )

    history_data = {}
    if RESULT_FILE.exists():
        history_data = json.loads(RESULT_FILE.read_text(encoding="utf-8"))

    print()
    save_plots(test_summary, history_data, COMPARISON_CHART_PATH)
    maze_viz_info = save_maze_comparison(
        evolved_rules, width=30, height=30, obstacle_prob=0.30, seed=3, out_path=MAZE_COMPARISON_PATH
    )

    # Sonuçları JSON olarak kaydet
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    export_payload = {
        "metadata": {
            "train_maze_count": len(train_mazes),
            "train_size": f"{TRAIN_SIZE}x{TRAIN_SIZE}",
            "train_obstacle_probs": list(TRAIN_OBSTACLE_PROBS),
            "train_seed_range": [min(TRAIN_SEEDS), max(TRAIN_SEEDS)],
            "unseen_test_maze_count_per_scenario": UNSEEN_MAZE_COUNT,
            "unseen_test_seed_range": [min(UNSEEN_SEEDS), max(UNSEEN_SEEDS)],
            "random_rule_set_count": RANDOM_SET_COUNT,
            "random_rule_generator_seed": RANDOM_RULE_SEED,
            "optimality_verified_all_maps": True,
            "handcrafted_weights": handcrafted_rules.to_dict(),
            "evolved_weights": evolved_rules.to_dict(),
        },
        "training_results": train_summary,
        "unseen_test_results": test_summary,
        "maze_comparison_example": maze_viz_info,
    }
    EXPERIMENT_JSON_PATH.write_text(
        json.dumps(export_payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"[Başarılı] Deney sonuçları JSON olarak kaydedildi: {EXPERIMENT_JSON_PATH}")


if __name__ == "__main__":
    main()
