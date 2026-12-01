"""作业三 · 自动测试（参数对照实验）

跑法：

    cd ga/lab
    uv run python homework/tests/run.py hw3

这一组测试**不依赖作业一**：它注入一个「假引擎」，这个引擎的行为是
完全确定的（第 g 代的 best = g × mutation_rate），所以可以精确地
算出期望值。你只要把 sweep / summarize 的逻辑写对，测试就会过。
"""
import unittest

from homework.tests import loader
from homework.problem_base import OneMax

MY = loader.experiment()

# 记录假引擎收到过的所有种子，用来验证 seed_base + r 的逻辑
SEEDS_SEEN = []


class FakeEngine(object):
    """一个假的引擎：第 g 代的 best = g × value。

    它只实现 sweep 需要的那几个成员：generation / reset / step / stats。
    """

    def __init__(self, config):
        self.value = float(config["mutation_rate"])
        self.max_generations = int(config["max_generations"])
        self.generation = 0
        SEEDS_SEEN.append(config.get("seed"))

    def reset(self):
        self.generation = 0
        return self.stats()

    def step(self):
        self.generation += 1
        return self.stats()

    def run_to(self, target):
        while self.generation < target:
            self.generation += 1
        return self.stats()

    def stats(self):
        g = self.generation
        v = self.value
        return {
            "generation": g,
            "best": g * v,
            "mean": g * v - 1.0,
            "worst": g * v - 2.0,
            "diversity": 1.0 / (g + 1.0),
            "best_individual": None,
        }


def fake_create_engine(config):
    return FakeEngine(config)


def make_options():
    return {
        "param": "mutation_rate",
        "values": [10.0, 25.0, 50.0, 0.0],
        "runs": 3,
        "base_config": {"population_size": 10, "elitism": 1},
        "problem": OneMax(8),
        "max_generations": 50,
        "target_fitness": 100.0,
        "seed_base": 1000,
        "create_engine": fake_create_engine,
    }


class TestSweep(unittest.TestCase):

    def setUp(self):
        del SEEDS_SEEN[:]

    def test_每个取值一行(self):
        rows = MY.sweep(make_options())
        self.assertEqual(len(rows), 4)
        self.assertEqual([r["value"] for r in rows], [10.0, 25.0, 50.0, 0.0])
        for r in rows:
            self.assertEqual(r["runs"], 3)

    def test_统计量取的是各次运行的平均(self):
        rows = MY.sweep(make_options())
        # value=10：跑到第 50 代时 best = 50×10 = 500，mean = 499，worst = 498
        self.assertAlmostEqual(rows[0]["best"], 500.0, places=6)
        self.assertAlmostEqual(rows[0]["mean"], 499.0, places=6)
        self.assertAlmostEqual(rows[0]["worst"], 498.0, places=6)
        self.assertAlmostEqual(rows[0]["diversity"], 1.0 / 51.0, places=6)
        self.assertAlmostEqual(rows[2]["best"], 2500.0, places=6)

    def test_收敛代数取首次达标的那一代(self):
        rows = MY.sweep(make_options())
        # best = g × value，第一次 >= 100 的 g 就是 ceil(100 / value)
        self.assertEqual(rows[0]["generations_to_target"], 10.0)
        self.assertEqual(rows[1]["generations_to_target"], 4.0)
        self.assertEqual(rows[2]["generations_to_target"], 2.0)
        for r in rows[:3]:
            self.assertEqual(r["reached"], 3)

    def test_从未达标时收敛代数是None(self):
        rows = MY.sweep(make_options())
        self.assertIsNone(rows[3]["generations_to_target"])
        self.assertEqual(rows[3]["reached"], 0)
        self.assertAlmostEqual(rows[3]["best"], 0.0, places=6)

    def test_不传目标适应度时不统计收敛代数(self):
        options = make_options()
        options.pop("target_fitness")
        rows = MY.sweep(options)
        for r in rows:
            self.assertIsNone(r["generations_to_target"])

    def test_每次重复用不同的种子(self):
        MY.sweep(make_options())
        self.assertEqual(len(SEEDS_SEEN), 12)
        self.assertEqual(SEEDS_SEEN, [1000, 1001, 1002] * 4)

    def test_不会污染传进来的基准配置(self):
        options = make_options()
        before = dict(options["base_config"])
        MY.sweep(options)
        self.assertEqual(options["base_config"], before)


class TestSummarize(unittest.TestCase):

    def test_输出是markdown表格(self):
        rows = MY.sweep(make_options())
        out = MY.summarize(rows)
        self.assertIsInstance(out, str)
        lines = [l for l in out.splitlines() if l.strip()]
        self.assertGreaterEqual(len(lines), len(rows) + 2)
        table_lines = [l for l in lines if l.strip().startswith("|")]
        self.assertGreaterEqual(len(table_lines), len(rows) + 2,
                                "表头 + 分隔行 + 每个取值一行")
        self.assertIn("参数值", out)
        self.assertIn("收敛代数", out)

    def test_没有收敛时显示成破折号而不是None(self):
        rows = MY.sweep(make_options())
        out = MY.summarize(rows)
        self.assertIn("—", out)
        self.assertNotIn("None", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
