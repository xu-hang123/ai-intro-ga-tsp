"""不依赖课程 solutions/ 的自检脚本：验证核心逻辑能跑通。

运行：
    python selfcheck.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from homework.hw1_ga_core import ga_core
from homework.hw2_problem import problems


def check_knapsack():
    problem = problems.Knapsack()
    empty = {"genes": [0] * problem.gene_length, "fitness": float("-inf")}
    assert ga_core.evaluate(problem, empty) == 0, "空背包适应度应为 0"

    engine = ga_core.create_engine({
        "problem": problem, "seed": 42, "max_generations": 300,
    })
    best = engine.run(300)
    assert best["best"] >= 90, "背包 300 代应能找到 90 分以上"
    assert best["best"] <= 103, "背包不应超过动态规划最优 103 分"
    print("背包：%.0f 分（上限 103）" % best["best"])


def check_tsp():
    problem = problems.TSP()
    order = list(range(len(problem.cities)))
    length = -problem.fitness(order)
    assert length > 0, "闭合路线长度应为正"

    engine = ga_core.create_engine({
        "problem": problem, "seed": 42, "max_generations": 400,
    })
    engine.reset()
    start = engine.stats()["best"]
    result = engine.run(400)
    assert result["best"] > start, "TSP 400 代后应比初始种群更好"
    final_length = -result["best"]
    print("TSP：初始 %.0f km → 400 代后 %.0f km" % (-start, final_length))


def main():
    check_knapsack()
    check_tsp()
    print("selfcheck OK")


if __name__ == "__main__":
    main()
