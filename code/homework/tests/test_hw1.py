"""作业一 · 自动测试（遗传算法核心）

跑法：

    cd ga/lab
    uv run python homework/tests/run.py hw1
"""
import math
import random
import unittest

from homework.tests import loader
from homework.problem_base import Problem, OneMax, FuncExtremum

GA = loader.ga_core()


# --------------------------------------------------------------------
# 测试用的小工具
# --------------------------------------------------------------------

class PermProblem(Problem):
    """一个只有 8 个「城市」的排列问题，用来测排列编码。"""

    def __init__(self, n=8):
        super(PermProblem, self).__init__(
            "perm-test", "PermTest", "permutation", n,
            cities=[(float(i), float(i)) for i in range(n)],
        )

    def init_gene(self, rng, index):
        return index

    def fitness(self, genes):
        return 0.0


class NoneFitnessProblem(Problem):
    """故意返回 None，检查 evaluate 有没有用 to_fitness 兜底。"""

    def __init__(self):
        super(NoneFitnessProblem, self).__init__("bad", "Bad", "binary", 4)

    def init_gene(self, rng, index):
        return 0

    def fitness(self, genes):
        return None


def make_pop(fitnesses):
    return [{"genes": [i], "fitness": float(f), "tag": i}
            for i, f in enumerate(fitnesses)]


def _is_valid_perm(genes, n):
    return len(genes) == n and sorted(int(g) for g in genes) == list(range(n))


# ====================================================================
# TODO 1
# ====================================================================

class TestInitIndividual(unittest.TestCase):

    def test_二进制长度和取值(self):
        problem = OneMax(20)
        rng = random.Random(1)
        ind = GA.init_individual(problem, rng)
        self.assertIn("genes", ind)
        self.assertEqual(len(ind["genes"]), 20)
        for g in ind["genes"]:
            self.assertIn(g, (0, 1))
        self.assertEqual(ind["fitness"], float("-inf"))

    def test_排列编码是合法排列(self):
        problem = PermProblem(8)
        rng = random.Random(2)
        ind = GA.init_individual(problem, rng)
        self.assertTrue(_is_valid_perm(ind["genes"], 8),
                        "排列编码的初值必须是 0..7 的一个排列（别忘了打乱）")

    def test_同一种子结果相同(self):
        problem = OneMax(20)
        a = GA.init_individual(problem, random.Random(9))["genes"]
        b = GA.init_individual(problem, random.Random(9))["genes"]
        self.assertEqual(a, b)

    def test_实数编码落在区间内(self):
        problem = FuncExtremum()
        rng = random.Random(3)
        for _ in range(30):
            ind = GA.init_individual(problem, rng)
            self.assertGreaterEqual(ind["genes"][0], -1.0)
            self.assertLessEqual(ind["genes"][0], 2.0)


# ====================================================================
# TODO 2
# ====================================================================

class TestEvaluate(unittest.TestCase):

    def test_算出正确适应度(self):
        problem = OneMax(10)
        ind = {"genes": [1, 0, 1, 1, 0, 0, 0, 1, 1, 0]}
        self.assertEqual(GA.evaluate(problem, ind), 5.0)
        self.assertEqual(ind["fitness"], 5.0)

    def test_非数字适应度被兜底(self):
        problem = NoneFitnessProblem()
        ind = {"genes": [0, 0, 0, 0]}
        self.assertEqual(GA.evaluate(problem, ind), float("-inf"))


# ====================================================================
# TODO 3
# ====================================================================

class TestSelect(unittest.TestCase):

    def test_三种策略都返回种群成员(self):
        population = make_pop([1, 2, 3, 4, 5])
        tags = set(ind["tag"] for ind in population)
        for mode in ("roulette", "tournament", "rank"):
            rng = random.Random(11)
            for _ in range(50):
                got = GA.select(population, {"selection": mode}, rng)
                self.assertIn(got["tag"], tags)

    def test_轮盘赌偏向高适应度(self):
        population = make_pop([1000, 1, 1, 1, 1])
        rng = random.Random(5)
        hits = sum(1 for _ in range(500)
                   if GA.select(population, {"selection": "roulette"}, rng)["tag"] == 0)
        self.assertGreater(hits, 400, "轮盘赌应该把绝大部分概率给最强的个体")

    def test_轮盘赌能处理负适应度(self):
        # 适应度是负数时，必须先整体平移成非负再算权重。
        # 不处理的话权重和 <= 0，只能退化成均匀随机 —— 那就选不出「最好的」。
        population = make_pop([-1, -100, -50])
        rng = random.Random(6)
        counts = {0: 0, 1: 0, 2: 0}
        for _ in range(400):
            counts[GA.select(population, {"selection": "roulette"}, rng)["tag"]] += 1
        self.assertGreater(counts[0], 200, "最好的个体（适应度 -1）应该被明显偏好")
        self.assertLess(counts[1], 20, "最差的个体（适应度 -100）几乎不该被选中")

    def test_轮盘赌适应度全平时退化成均匀(self):
        population = make_pop([5, 5, 5])
        rng = random.Random(7)
        seen = set()
        for _ in range(300):
            seen.add(GA.select(population, {"selection": "roulette"}, rng)["tag"])
        self.assertEqual(seen, {0, 1, 2}, "适应度全相同时应该退化成均匀随机，而不是永远选第 0 个")

    def test_锦标赛规模越大压力越大(self):
        population = make_pop(list(range(20)))

        def avg(k):
            rng = random.Random(21)
            tot = 0.0
            for _ in range(3000):
                tot += GA.select(population,
                                 {"selection": "tournament", "tournament_size": k}, rng)["fitness"]
            return tot / 3000.0

        self.assertGreater(avg(8), avg(2) + 0.5, "k 越大，选出来的个体平均质量应该越高")

    def test_排名选择偏向名次靠前(self):
        population = make_pop(list(range(20)))
        rng = random.Random(31)
        best = worst = 0
        for _ in range(2000):
            tag = GA.select(population, {"selection": "rank", "rank_pressure": 2.0}, rng)["tag"]
            if tag == 19:
                best += 1
            elif tag == 0:
                worst += 1
        self.assertGreater(best, worst)


# ====================================================================
# TODO 4
# ====================================================================

def _single_point_child(child, a, b):
    L = len(a)
    for cut in range(1, L):
        if child == a[:cut] + b[cut:]:
            return True
    return False


def _two_point_child(child, a, b):
    L = len(a)
    for lo in range(1, L):
        for hi in range(lo + 1, L):
            if child == a[:lo] + b[lo:hi] + a[hi:]:
                return True
    return False


class TestCrossover(unittest.TestCase):

    def test_交叉率为零时不交叉(self):
        problem = OneMax(10)
        a = {"genes": [1] * 10, "fitness": 0.0}
        b = {"genes": [0] * 10, "fitness": 0.0}
        rng = random.Random(1)
        kids = GA.crossover(a, b, problem,
                            {"crossover_rate": 0.0, "crossover_type": "single"}, rng)
        self.assertGreaterEqual(len(kids), 1)
        self.assertEqual(list(kids[0]), [1] * 10)
        self.assertEqual(list(kids[1]), [0] * 10)
        self.assertIsNot(kids[0], a["genes"], "应该返回副本，不要直接把父代数组交出去")

    def test_单点交叉的形状(self):
        problem = OneMax(12)
        a = {"genes": [1] * 12, "fitness": 0.0}
        b = {"genes": [0] * 12, "fitness": 0.0}
        rng = random.Random(2)
        for _ in range(50):
            kids = GA.crossover(a, b, problem,
                                {"crossover_rate": 1.0, "crossover_type": "single"}, rng)
            for k in kids:
                self.assertEqual(len(k), 12)
            self.assertTrue(_single_point_child(list(kids[0]), a["genes"], b["genes"]),
                            "单点交叉：子代 = A 的前缀 + B 的后缀")

    def test_两点交叉的形状(self):
        problem = OneMax(12)
        a = {"genes": [1] * 12, "fitness": 0.0}
        b = {"genes": [0] * 12, "fitness": 0.0}
        rng = random.Random(3)
        for _ in range(50):
            kids = GA.crossover(a, b, problem,
                                {"crossover_rate": 1.0, "crossover_type": "two"}, rng)
            self.assertTrue(_two_point_child(list(kids[0]), a["genes"], b["genes"]))

    def test_均匀交叉每一位都来自父母(self):
        problem = OneMax(12)
        a = {"genes": [1] * 12, "fitness": 0.0}
        b = {"genes": [0] * 12, "fitness": 0.0}
        rng = random.Random(4)
        kids = GA.crossover(a, b, problem,
                            {"crossover_rate": 1.0, "crossover_type": "uniform"}, rng)
        for k in kids:
            for v in k:
                self.assertIn(v, (0, 1))

    def test_算术交叉不越界(self):
        problem = FuncExtremum()
        a = {"genes": [-1.0], "fitness": 0.0}
        b = {"genes": [2.0], "fitness": 0.0}
        rng = random.Random(5)
        for _ in range(100):
            kids = GA.crossover(a, b, problem,
                                {"crossover_rate": 1.0, "crossover_type": "arithmetic"}, rng)
            for k in kids:
                self.assertGreaterEqual(k[0], -1.0)
                self.assertLessEqual(k[0], 2.0)

    def test_自动模式按编码挑交叉(self):
        perm = PermProblem(10)
        a = {"genes": list(range(10)), "fitness": 0.0}
        b = {"genes": list(reversed(range(10))), "fitness": 0.0}
        rng = random.Random(6)
        for _ in range(30):
            kids = GA.crossover(a, b, perm,
                                {"crossover_rate": 1.0, "crossover_type": "auto"}, rng)
            for k in kids:
                self.assertTrue(_is_valid_perm(k, 10),
                                "排列编码的 auto 应该走 OX，结果必须是合法排列")


# ====================================================================
# TODO 5
# ====================================================================

class TestMutate(unittest.TestCase):

    def test_变异率为零时不变(self):
        problem = OneMax(10)
        genes = [1, 0, 1, 1, 0, 0, 0, 1, 1, 0]
        rng = random.Random(1)
        got = GA.mutate(genes, problem, {"mutation_rate": 0.0}, rng)
        self.assertEqual(list(got), genes)
        self.assertIsNot(got, genes, "应该返回新数组，不要直接改传进来的那个")

    def test_二进制全变异等于取反(self):
        problem = OneMax(10)
        genes = [1, 0, 1, 1, 0, 0, 0, 1, 1, 0]
        rng = random.Random(2)
        got = GA.mutate(genes, problem, {"mutation_rate": 1.0}, rng)
        self.assertEqual(list(got), [0 if g else 1 for g in genes])

    def test_实数变异不越界(self):
        problem = FuncExtremum()
        rng = random.Random(3)
        for _ in range(200):
            got = GA.mutate([0.5], problem,
                            {"mutation_rate": 1.0, "mutation_strength": 0.5}, rng)
            self.assertGreaterEqual(got[0], -1.0)
            self.assertLessEqual(got[0], 2.0)

    def test_排列变异后仍是合法排列(self):
        problem = PermProblem(12)
        rng = random.Random(4)
        for _ in range(100):
            got = GA.mutate(list(range(12)), problem, {"mutation_rate": 0.5}, rng)
            self.assertTrue(_is_valid_perm(got, 12))

    def test_变异率是按基因而不是按个体(self):
        """同名的 mutation_rate 有两种口径，差 L 倍——这里锁定「按基因」。

        20 位的串、mutation_rate = 0.5：
          按基因 → 平均翻 20 × 0.5 = 10 位；
          按个体 → 每个个体掷一次骰子，中了只动一位，平均翻 0.5 位。
        两者差 20 倍，一测就分得开。
        """
        problem = OneMax(20)
        rng = random.Random(11)
        total = 0
        for _ in range(50):
            genes = [0] * 20
            got = GA.mutate(genes, problem, {"mutation_rate": 0.5}, rng)
            total += sum(1 for a, b in zip(genes, got) if a != b)
        avg = total / 50.0
        self.assertGreater(
            avg, 7.0,
            "平均只翻了 %.1f 位。mutation_rate 是「按基因」口径："
            "每个基因各自以该概率被扰动，而不是每个个体掷一次骰子、中了只动一位。" % avg)
        self.assertLess(avg, 13.0, "平均翻了 %.1f 位，翻得过多，检查概率判断是不是写反了。" % avg)


# ====================================================================
# TODO 6
# ====================================================================

class TestEvolveOnce(unittest.TestCase):

    def _population(self, problem, n, seed):
        rng = random.Random(seed)
        pop = []
        for _ in range(n):
            ind = GA.init_individual(problem, rng)
            GA.evaluate(problem, ind)
            pop.append(ind)
        return pop

    def test_种群规模保持不变(self):
        problem = OneMax(30)
        config = GA.merge_config({"problem": problem, "population_size": 24, "seed": 1})
        pop = self._population(problem, 24, 1)
        rng = random.Random(1)
        kids = GA.evolve_once(problem, pop, config, rng)
        self.assertEqual(len(kids), 24)
        for ind in kids:
            self.assertEqual(len(ind["genes"]), 30)
            self.assertTrue(math.isfinite(ind["fitness"]), "每个子代都要算过适应度")

    def test_精英保留会被原样复制(self):
        problem = OneMax(30)
        config = GA.merge_config({"problem": problem, "population_size": 24,
                                  "elitism": 3, "seed": 1})
        pop = self._population(problem, 24, 2)
        rng = random.Random(2)
        kids = GA.evolve_once(problem, pop, config, rng)
        top3 = sorted((list(i["genes"]) for i in sorted(pop, key=lambda x: -x["fitness"])[:3]))
        got = sorted(list(i["genes"]) for i in kids)
        for g in top3:
            self.assertIn(g, got, "精英保留的个体应该原样出现在下一代里")

    def test_有精英时最优不会下降(self):
        problem = OneMax(30)
        config = GA.merge_config({"problem": problem, "population_size": 24,
                                  "elitism": 2, "seed": 1})
        pop = self._population(problem, 24, 3)
        rng = random.Random(3)
        before = max(i["fitness"] for i in pop)
        kids = GA.evolve_once(problem, pop, config, rng)
        after = max(i["fitness"] for i in kids)
        self.assertGreaterEqual(after, before)


# ====================================================================
# 整体：引擎能跑起来并真的在变好
# ====================================================================

class TestEngine(unittest.TestCase):

    def test_能在OneMax上收敛(self):
        problem = OneMax(100)
        engine = GA.create_engine({"problem": problem, "seed": 42})
        engine.run(60)
        s = engine.stats()
        self.assertEqual(s["generation"], 60)
        self.assertGreater(s["best"], 60, "跑了 60 代，最优值应该明显高于随机起点")
        self.assertTrue(math.isfinite(s["best"]))

    def test_同一种子结果完全一致(self):
        problem = OneMax(60)
        a = GA.create_engine({"problem": problem, "seed": 7, "max_generations": 30})
        b = GA.create_engine({"problem": problem, "seed": 7, "max_generations": 30})
        a.run(30)
        b.run(30)
        self.assertEqual(a.history, b.history)

    def test_精英保留让最优曲线单调不降(self):
        problem = OneMax(100)
        engine = GA.create_engine({"problem": problem, "seed": 5, "elitism": 3,
                                   "max_generations": 40})
        engine.run(40)
        bests = [h["best"] for h in engine.history]
        for i in range(1, len(bests)):
            self.assertGreaterEqual(bests[i] + 1e-9, bests[i - 1],
                                    "有精英保留时，最优适应度不应该下降")

    def test_多样性会随代数下降(self):
        problem = OneMax(100)
        engine = GA.create_engine({"problem": problem, "seed": 9, "max_generations": 60})
        engine.run(60)
        self.assertGreater(engine.history[0]["diversity"], engine.history[-1]["diversity"])

    def test_适应度评价次数被记录(self):
        problem = OneMax(40)
        engine = GA.create_engine({"problem": problem, "seed": 1,
                                   "population_size": 20, "max_generations": 10})
        engine.run(10)
        self.assertEqual(engine.evaluations, 20 * 11)


if __name__ == "__main__":
    unittest.main(verbosity=2)
