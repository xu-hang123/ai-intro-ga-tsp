"""第 2 章 · 遗传算法求解 TSP：控制变量实验
运行：python run_experiments.py
输出：results/*.csv / *.json，figures/*.png
"""
import csv
import json
import math
import os
import random
import statistics
import sys

sys.path.insert(0, r"C:\Deepseek\.pylibs")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei"]
plt.rcParams["axes.unicode_minus"] = False

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from homework.hw1_ga_core import ga_core
from homework.hw2_problem import problems

ROOT = os.path.dirname(HERE)
RESULTS = os.path.join(ROOT, "results")
FIGURES = os.path.join(ROOT, "figures")
os.makedirs(RESULTS, exist_ok=True)
os.makedirs(FIGURES, exist_ok=True)

BASE = {
    "population_size": 120,
    "max_generations": 800,
    "crossover_rate": 0.9,
    "mutation_rate": 0.03,
    "elitism": 5,
    "selection": "tournament",
    "tournament_size": 5,
    "crossover_type": "auto",
}
SEEDS = [42, 43, 44]

GROUPS = [
    ("选择策略", [
        ("轮盘赌", {"selection": "roulette"}),
        ("锦标赛 k=5", {"selection": "tournament", "tournament_size": 5}),
        ("线性排名", {"selection": "rank", "rank_pressure": 1.8}),
    ]),
    ("精英保留", [
        ("精英 0", {"elitism": 0}),
        ("精英 2", {"elitism": 2}),
        ("精英 5", {"elitism": 5}),
    ]),
    ("变异率", [
        ("Pm=0.005", {"mutation_rate": 0.005}),
        ("Pm=0.03", {"mutation_rate": 0.03}),
        ("Pm=0.10", {"mutation_rate": 0.10}),
    ]),
]


def nearest_neighbor_length():
    cities = problems.DEFAULT_CITIES
    dist = problems.haversine
    n = len(cities)
    best_total = float("inf")
    best_order = None
    for start in range(n):
        order = [start]
        unvisited = set(range(n))
        unvisited.discard(start)
        while unvisited:
            last = order[-1]
            nxt = min(unvisited, key=lambda j: dist(cities[last][2], cities[last][3],
                                                    cities[j][2], cities[j][3]))
            order.append(nxt)
            unvisited.remove(nxt)
        total = 0.0
        for k in range(n):
            a, b = order[k], order[(k + 1) % n]
            total += dist(cities[a][2], cities[a][3], cities[b][2], cities[b][3])
        if total < best_total:
            best_total = total
            best_order = order
    return best_total, best_order


def random_baseline(samples=200, seed=0):
    rng = random.Random(seed)
    n = len(problems.DEFAULT_CITIES)
    total = 0.0
    for _ in range(samples):
        order = list(range(n))
        rng.shuffle(order)
        total += -problems.TSP().fitness(order)
    return total / samples


def run_one(problem, config, seed, generations):
    cfg = dict(BASE)
    cfg.update(config)
    cfg["problem"] = problem
    cfg["seed"] = seed
    engine = ga_core.create_engine(cfg)
    engine.reset()
    best_curve = [engine.stats()["best"]]
    while engine.generation < generations:
        engine.step()
        best_curve.append(engine.stats()["best"])
    stats = engine.stats()
    best = engine.best()
    return {
        "seed": seed,
        "length": -stats["best"],
        "best_fitness": stats["best"],
        "mean_fitness": stats["mean"],
        "worst_fitness": stats["worst"],
        "diversity": stats["diversity"],
        "best_genes": best["genes"],
        "curve": [-v for v in best_curve],
    }


def main():
    nn_length, nn_order = nearest_neighbor_length()
    rand_length = random_baseline()
    print("最近邻基线：%.0f km" % nn_length)
    print("随机平均：%.0f km" % rand_length)

    raw_rows = []
    summary = []
    convergence = {}
    overall_best = None

    for group, variants in GROUPS:
        convergence[group] = {}
        for label, overrides in variants:
            runs = []
            for seed in SEEDS:
                result = run_one(problems.TSP(), overrides, seed, BASE["max_generations"])
                runs.append(result)
                raw_rows.append({
                    "group": group,
                    "variant": label,
                    "seed": seed,
                    "length_km": round(result["length"], 2),
                    "mean_fitness": round(result["mean_fitness"], 2),
                    "diversity": round(result["diversity"], 4),
                })
                if overall_best is None or result["length"] < overall_best["length"]:
                    overall_best = dict(result)
                    overall_best["variant"] = label
                    overall_best["group"] = group

            lengths = [r["length"] for r in runs]
            summary.append({
                "group": group,
                "variant": label,
                "runs": len(runs),
                "mean_length": sum(lengths) / len(lengths),
                "std_length": statistics.pstdev(lengths),
                "best_length": min(lengths),
                "worst_length": max(lengths),
            })

            gens = len(runs[0]["curve"])
            mean_curve = []
            for g in range(gens):
                mean_curve.append(sum(r["curve"][g] for r in runs) / len(runs))
            convergence[group][label] = mean_curve
            print("%s / %-12s 平均 %.0f km  最好 %.0f km" % (
                group, label, summary[-1]["mean_length"], summary[-1]["best_length"]))

    with open(os.path.join(RESULTS, "raw.csv"), "w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(raw_rows[0].keys()))
        writer.writeheader()
        writer.writerows(raw_rows)

    with open(os.path.join(RESULTS, "summary.csv"), "w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(summary[0].keys()))
        writer.writeheader()
        for row in summary:
            writer.writerow({k: (round(v, 2) if isinstance(v, float) else v) for k, v in row.items()})

    with open(os.path.join(RESULTS, "convergence.json"), "w", encoding="utf-8") as fh:
        json.dump(convergence, fh, ensure_ascii=False)

    best_order = [problems.DEFAULT_CITIES[i][0] for i in overall_best["best_genes"]]
    with open(os.path.join(RESULTS, "best_route.json"), "w", encoding="utf-8") as fh:
        json.dump({
            "group": overall_best["group"],
            "variant": overall_best["variant"],
            "seed": overall_best["seed"],
            "length_km": overall_best["length"],
            "order": best_order,
            "genes": overall_best["best_genes"],
        }, fh, ensure_ascii=False, indent=2)

    with open(os.path.join(RESULTS, "meta.json"), "w", encoding="utf-8") as fh:
        json.dump({
            "base_config": BASE,
            "seeds": SEEDS,
            "nearest_neighbor_km": nn_length,
            "random_km": rand_length,
            "target_km": 90938,
        }, fh, ensure_ascii=False, indent=2)

    # 图 1~3：三组收敛曲线
    for idx, (group, variants) in enumerate(GROUPS, start=1):
        plt.figure(figsize=(7.2, 4.2), dpi=150)
        for label, _ in variants:
            curve = convergence[group][label]
            plt.plot(range(len(curve)), curve, linewidth=1.6, label=label)
        plt.axhline(nn_length, color="gray", linestyle="--", linewidth=1.2, label="最近邻基线")
        plt.xlabel("代数")
        plt.ylabel("最优路线里程 / km")
        plt.title("%s：收敛曲线（3 个种子平均）" % group)
        plt.legend()
        plt.grid(alpha=0.3)
        plt.tight_layout()
        plt.savefig(os.path.join(FIGURES, "fig%d_%s.png" % (idx, group)), dpi=200)
        plt.close()

    # 图 4：汇总柱状图
    labels = [row["variant"] for row in summary]
    means = [row["mean_length"] for row in summary]
    stds = [row["std_length"] for row in summary]
    colors = ["#4C78A8", "#F58518", "#54A24B"] * 3
    plt.figure(figsize=(9.5, 4.0), dpi=150)
    bars = plt.bar(range(len(summary)), means, yerr=stds, capsize=4, color=colors[:len(summary)])
    plt.axhline(nn_length, color="gray", linestyle="--", linewidth=1.2)
    plt.text(len(summary) - 0.5, nn_length + 800, "最近邻 %.0f km" % nn_length,
             ha="right", va="bottom", fontsize=8, color="gray")
    plt.xticks(range(len(summary)), labels, rotation=20, ha="right", fontsize=8)
    plt.ylabel("最终路线里程 / km")
    plt.title("九组策略的最终结果（3 个种子均值 ± 标准差）")
    plt.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(FIGURES, "fig4_summary.png"), dpi=200)
    plt.close()

    # 图 5：最优路线地图
    cities = problems.DEFAULT_CITIES
    genes = overall_best["best_genes"]
    plt.figure(figsize=(10, 6), dpi=150)
    xs = [cities[i][2] for i in genes]
    ys = [cities[i][3] for i in genes]
    xs.append(xs[0])
    ys.append(ys[0])
    plt.plot(xs, ys, "-", color="#4C78A8", linewidth=1.2, alpha=0.8)
    plt.scatter([c[2] for c in cities], [c[3] for c in cities], s=18, color="#E45756", zorder=3)
    for name, _, lon, lat in cities:
        plt.annotate(name, (lon, lat), fontsize=5.5, alpha=0.75)
    plt.xlabel("经度")
    plt.ylabel("纬度")
    plt.title("最优路线：%.0f km（%s / %s / seed=%s）" % (
        overall_best["length"], overall_best["group"], overall_best["variant"], overall_best["seed"]))
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(FIGURES, "fig5_best_route.png"), dpi=200)
    plt.close()

    print("完成：%d 组实验，%d 次运行" % (len(summary), len(raw_rows)))
    print("全局最优：%.0f km（%s / %s / seed=%s）" % (
        overall_best["length"], overall_best["group"], overall_best["variant"], overall_best["seed"]))


if __name__ == "__main__":
    main()
