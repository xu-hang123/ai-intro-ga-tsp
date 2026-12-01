"""作业二 · 自动测试（自己写一个问题）

跑法：

    cd ga/lab
    uv run python homework/tests/run.py hw2

说明：这里用一个**已知正确**的引擎当测试夹具（solutions/ga_core.py），
所以作业二能不能过，只取决于你的问题写得对不对，不取决于作业一
做没做完。这正是「先写问题、再谈算法」的意思。
"""
import math
import random
import unittest

from homework.tests import loader
from homework.hw2_problem.problems import haversine
from solutions import ga_core as REF_GA

MY = loader.problems()


def _ox_ok(child, a, b):
    """检查 child 是不是一个合法的 OX 子代。

    OX 的定义特征：存在一段连续区间 [lo, hi]，子代在这段上和 parent_a
    完全一致；区间之外的位置，依次填入 parent_b 里还没用过的基因。
    填充顺序有两种常见写法，都接受：
        变体 1：从 hi+1 开始绕圈（Davis 的标准 OX）
        变体 2：从 0 开始顺着读
    """
    L = len(a)
    if len(child) != L or len(set(child)) != L or set(child) != set(a):
        return False
    for lo in range(L):
        for hi in range(lo, L):
            if list(child[lo:hi + 1]) != list(a[lo:hi + 1]):
                continue
            used = set(a[lo:hi + 1])

            order1 = [(hi + 1 + k) % L for k in range(L)]
            order1 = [p for p in order1 if not (lo <= p <= hi)]
            expect1 = [b[(hi + 1 + k) % L] for k in range(L)
                       if b[(hi + 1 + k) % L] not in used]
            if [child[p] for p in order1] == expect1:
                return True

            order2 = [p for p in range(L) if not (lo <= p <= hi)]
            expect2 = [g for g in b if g not in used]
            if [child[p] for p in order2] == expect2:
                return True
    return False


# ====================================================================
# 接口完整性
# ====================================================================

class TestInterface(unittest.TestCase):

    def test_两个问题对象都满足引擎需要的最小接口(self):
        for problem in (MY.knapsack(), MY.tsp()):
            self.assertTrue(isinstance(problem.id, str) and problem.id)
            self.assertIn(problem.kind, ("binary", "real", "permutation"))
            self.assertGreater(problem.gene_length, 0)
            for name in ("init_gene", "fitness", "repair", "decode", "describe"):
                self.assertTrue(callable(getattr(problem, name, None)),
                                "%s 缺少 %s" % (problem.id, name))
            self.assertTrue(isinstance(problem.defaults, dict) and problem.defaults)

    def test_背包题目数据带名字和两个上限(self):
        problem = MY.knapsack()
        self.assertEqual(len(problem.items), 20)
        for it in problem.items:
            self.assertEqual(len(it), 4, "每件装备应该是 (名称, 重量, 体积, 价值分)")
            self.assertIsInstance(it[0], str)
        self.assertGreater(problem.weight_limit, 0)
        self.assertGreater(problem.volume_limit, 0)

    def test_城市数据带国家和经纬度(self):
        problem = MY.tsp()
        self.assertGreaterEqual(len(problem.cities), 30)
        for c in problem.cities:
            self.assertEqual(len(c), 4, "每个城市应该是 (名称, 国家, 经度, 纬度)")
            self.assertTrue(-180 <= c[2] <= 180)
            self.assertTrue(-90 <= c[3] <= 90)

    def test_正交的初值合法(self):
        problem = MY.tsp()
        rng = random.Random(1)
        genes = [problem.init_gene(rng, i) for i in range(problem.gene_length)]
        self.assertEqual(sorted(int(g) for g in genes), list(range(problem.gene_length)))


# ====================================================================
# TODO 1 —— 露营打包（二维 0/1 背包）
# ====================================================================

class TestKnapsack(unittest.TestCase):

    def test_什么都没带时适应度为0(self):
        problem = MY.knapsack()
        self.assertEqual(problem.fitness([0] * problem.gene_length), 0.0)

    def test_两个上限都没超时等于总价值(self):
        problem = MY.knapsack()
        # 只带「头灯」和「充电宝」：0.9 kg / 1.2 L，肯定不超标
        genes = [0] * problem.gene_length
        genes[5] = 1      # 头灯
        genes[12] = 1     # 充电宝
        self.assertLessEqual(problem.total_weight(genes), problem.weight_limit)
        self.assertLessEqual(problem.total_volume(genes), problem.volume_limit)
        self.assertAlmostEqual(problem.fitness(genes), float(problem.total_value(genes)), places=6)

    def test_同价值时超重必须更差(self):
        # 两件价值一样，一件超重、一件刚好放得下
        problem = MY.knapsack(gear=[("重沙袋", 10.0, 5.0, 10), ("轻水壶", 1.0, 5.0, 10)],
                              weight_limit=5.0, volume_limit=5.0)
        self.assertLess(problem.fitness([1, 0]), problem.fitness([0, 1]),
                        "同样价值但超重的方案，适应度必须低于合法方案")

    def test_同价值时超体积也必须更差(self):
        # 两个约束是独立的：这件不重，但太占地方
        problem = MY.knapsack(gear=[("大帐篷", 1.0, 50.0, 10), ("小水壶", 1.0, 1.0, 10)],
                              weight_limit=12.0, volume_limit=35.0)
        self.assertLess(problem.fitness([1, 0]), problem.fitness([0, 1]),
                        "体积超限同样要被惩罚，不能只看重量")

    def test_超得越多越差(self):
        problem = MY.knapsack(
            gear=[("超重A", 10.0, 1.0, 10), ("超重B", 30.0, 1.0, 10), ("正常", 1.0, 1.0, 10)],
            weight_limit=5.0, volume_limit=5.0)
        a = problem.fitness([1, 0, 0])
        b = problem.fitness([0, 1, 0])
        self.assertLessEqual(b, a, "同样价值时，超得越多适应度必须越低")

    def test_不会差到变成负无穷(self):
        problem = MY.knapsack()
        all_on = problem.fitness([1] * problem.gene_length)
        self.assertTrue(math.isfinite(all_on))
        self.assertGreaterEqual(all_on, 0.0,
                                "全带上肯定超标，但适应度应该是有限的（有惩罚、不崩）")

    def test_能被引擎用来找到接近最优的解(self):
        problem = MY.knapsack()
        best = -1.0
        for seed in (1, 2, 3):
            engine = REF_GA.create_engine({"problem": problem, "seed": seed,
                                           "max_generations": 300})
            engine.run(300)
            best = max(best, engine.stats()["best"])
        self.assertGreaterEqual(best, 90.0,
                                "跑了 300 代，应该能找到 90 分以上的打包方案")
        self.assertLessEqual(best, 103.0 + 1e-9,
                             "适应度不应该超过二维动态规划的最优值 103")


# ====================================================================
# TODO 2 —— 环球旅行
# ====================================================================

class TestTSP(unittest.TestCase):

    def test_适应度等于负的闭合里程(self):
        cities = [("甲城", "甲国", 0.0, 0.0),
                  ("乙城", "乙国", 1.0, 0.0),
                  ("丙城", "丙国", 0.0, 1.0)]
        problem = MY.tsp(cities=cities)
        tour = [0, 1, 2]
        expect = (haversine(0, 0, 1, 0) + haversine(1, 0, 0, 1) + haversine(0, 1, 0, 0))
        self.assertAlmostEqual(problem.fitness(tour), -expect, places=6)
        self.assertLess(problem.fitness(tour), 0,
                        "适应度统一「越大越好」，这里要返回 -里程")

    def test_短的路线适应度更高(self):
        # 四个城市排成一个方阵；绕着边走一圈肯定比交叉穿过去短
        cities = [("左下", "X", 0.0, 0.0), ("右下", "X", 10.0, 0.0),
                  ("左上", "X", 0.0, 10.0), ("右上", "X", 10.0, 10.0)]
        problem = MY.tsp(cities=cities)
        loop = [0, 1, 3, 2]        # 绕边一圈
        cross = [0, 3, 1, 2]       # 交叉
        self.assertGreater(problem.fitness(loop), problem.fitness(cross))

    def test_跨半球的距离是合理的(self):
        # 北京 → 纽约 单程大约 11 000 公里
        cities = [("北京", "中国", 116.41, 39.90),
                  ("纽约", "美国", -74.01, 40.71)]
        problem = MY.tsp(cities=cities)
        length = -problem.fitness([0, 1])      # 两个城市的闭合路线 = 往返
        self.assertGreater(length, 20000)
        self.assertLess(length, 25000)

    def test_能真的把路线改短(self):
        problem = MY.tsp()
        engine = REF_GA.create_engine(dict(problem.defaults, problem=problem, seed=3,
                                           max_generations=400))
        first = -engine.stats()["best"]
        engine.run(400)
        last = -engine.stats()["best"]
        self.assertLess(last, first, "跑了 400 代，总里程应该变短")
        self.assertLess(last, 130000.0, "应该能跑到 13 万公里以内")


# ====================================================================
# TODO 3 —— OX
# ====================================================================

class TestOrderCrossover(unittest.TestCase):

    def test_结果一定是合法排列(self):
        rng = random.Random(1)
        n = 12
        for _ in range(2000):
            a, b = list(range(n)), list(range(n))
            rng.shuffle(a)
            rng.shuffle(b)
            child = MY.order_crossover(a, b, rng)
            self.assertEqual(len(child), n)
            self.assertEqual(len(set(child)), n, "子代里出现了重复的城市")
            self.assertEqual(set(child), set(range(n)), "子代里丢了城市")

    def test_保留父代的连续片段(self):
        rng = random.Random(2)
        n = 12
        for _ in range(200):
            a, b = list(range(n)), list(range(n))
            rng.shuffle(a)
            rng.shuffle(b)
            child = list(MY.order_crossover(a, b, rng))
            self.assertTrue(_ox_ok(child, a, b),
                            "不符合顺序交叉（OX）的定义："
                            "应该原样复制 A 的一段，其余位置按 B 的顺序补齐")

    def test_空输入不崩(self):
        rng = random.Random(3)
        self.assertEqual(list(MY.order_crossover([], [], rng)), [])
        self.assertEqual(list(MY.order_crossover([7], [7], rng)), [7])


if __name__ == "__main__":
    unittest.main(verbosity=2)
