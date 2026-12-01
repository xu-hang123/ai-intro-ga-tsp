"""已给你写好的部分：问题基类 + 两个内置问题。

**这个文件不需要改，也不该改。** 作业二里你要照着这里的写法，
自己实现背包问题和旅行商问题（`homework/hw2_problem/problems.py`）。

--------------------------------------------------------------------
一个「问题」需要提供什么？

遗传算法本身是通用的：它只认一个数字——适应度。所以问题定义
全部封装在 Problem 子类里，引擎只依赖下面这几个成员：

    id            字符串，唯一标识
    name          显示名
    kind          'binary' | 'real' | 'permutation'，决定交叉和变异怎么做
    gene_length   基因个数（排列编码就是城市个数）

    init_gene(rng, index)   生成第 index 位的随机初值
    fitness(genes)          适应度，**越大越好**（本课程统一约定）
    repair(genes)           可选：把非法基因修成合法（原地修改并返回）
    decode(genes)           把基因翻译成人看得懂的结果
    describe(genes)         一行摘要字符串
    curve(n)                可选：只有连续函数问题需要，给画布采样曲线用

注意：Python 里 `random.Random.shuffle(lst)` 是**原地打乱并返回 None**，
不要写 `genes = rng.shuffle(genes)` —— 那会把 genes 变成 None。
"""
import math


class Problem(object):
    """所有问题的基类。子类最少要实现 init_gene 和 fitness。"""

    def __init__(self, pid, name, kind, gene_length,
                 target=None, target_label="", defaults=None,
                 bounds=None, items=None, weight_limit=None, volume_limit=None,
                 cities=None):
        self.id = pid
        self.name = name
        self.kind = kind
        self.gene_length = gene_length
        self.target = target
        self.target_label = target_label
        self.defaults = defaults or {}
        self.bounds = bounds
        self.items = items
        # 背包的两个上限：重量（kg）和体积（L），同时生效
        self.weight_limit = weight_limit
        self.volume_limit = volume_limit
        self.cities = cities

    # ---- 必须实现 ----

    def init_gene(self, rng, index):
        raise NotImplementedError

    def fitness(self, genes):
        """适应度，越大越好。返回 float。"""
        raise NotImplementedError

    # ---- 可选 ----

    def repair(self, genes):
        """把非法基因修成合法。原地修改并返回 genes。"""
        return genes

    def decode(self, genes):
        return list(genes)

    def describe(self, genes):
        return ""

    def curve(self, n=600):
        """连续函数问题：返回 [(x, y), ...]，给前端画目标函数曲线用。"""
        return []


# ====================================================================
# 内置问题一：OneMax —— 最经典的入门题
# ====================================================================

class OneMax(Problem):
    """一条 100 位的 0/1 串，目标是让所有位都变成 1。适应度 = 1 的个数。

    它简单到「一眼能看出答案」，所以最适合第一次跑：专心看曲线形状、
    看多样性怎么掉、看关掉变异会怎样。
    """

    def __init__(self, gene_length=100):
        super(OneMax, self).__init__(
            "onemax", "OneMax", "binary", gene_length,
            target=gene_length,
            target_label="理论最优 %d" % gene_length,
            defaults={
                "population_size": 60, "max_generations": 120,
                "crossover_rate": 0.9, "mutation_rate": 0.01,
                "mutation_strength": 0.2, "elitism": 2,
                "selection": "tournament", "tournament_size": 3,
            },
        )

    def init_gene(self, rng, index):
        return 1 if rng.random() < 0.5 else 0

    def repair(self, genes):
        for i in range(len(genes)):
            genes[i] = 1 if genes[i] else 0
        return genes

    def fitness(self, genes):
        return float(sum(1 for g in genes if g))

    def decode(self, genes):
        return list(genes)

    def describe(self, genes):
        return "1 的个数 %d / %d" % (int(self.fitness(genes)), len(genes))


# ====================================================================
# 内置问题二：函数极值 —— 连续优化，实数编码
# ====================================================================

FUNC_BOUNDS = (-1.0, 2.0)
FUNC_BEST = 3.850274
FUNC_BEST_X = 1.850547


def func_value(x):
    """f(x) = x·sin(10πx) + 2"""
    return x * math.sin(10.0 * math.pi * x) + 2.0


class FuncExtremum(Problem):
    """求 f(x) = x·sin(10πx) + 2 在 [-1, 2] 上的最大值。

    这个函数是教学神器：它有一堆间隔均匀的局部极大值，梯度法很容易
    卡在某个小山峰上，而 GA 天生会同时探索多处。

    已知全局最大值 ≈ 3.850274，在 x ≈ 1.850547 处取到。
    """

    def __init__(self):
        super(FuncExtremum, self).__init__(
            "func", "函数极值", "real", 1,
            bounds=FUNC_BOUNDS,
            target=FUNC_BEST,
            target_label="已知最优 %.6f（x ≈ %.6f）" % (FUNC_BEST, FUNC_BEST_X),
            defaults={
                "population_size": 60, "max_generations": 120,
                "crossover_rate": 0.9, "mutation_rate": 0.3,
                "mutation_strength": 0.15, "elitism": 2,
                "selection": "tournament", "tournament_size": 3,
            },
        )

    def init_gene(self, rng, index):
        return rng.uniform(FUNC_BOUNDS[0], FUNC_BOUNDS[1])

    def repair(self, genes):
        genes[0] = min(max(float(genes[0]), FUNC_BOUNDS[0]), FUNC_BOUNDS[1])
        return genes

    def fitness(self, genes):
        x = genes[0]
        if not math.isfinite(x):
            return float("-inf")
        return func_value(x)

    def decode(self, genes):
        return genes[0]

    def describe(self, genes):
        return "x = %.6f，f(x) = %.6f" % (genes[0], self.fitness(genes))

    def curve(self, n=600):
        lo, hi = FUNC_BOUNDS
        step = (hi - lo) / float(n)
        return [(lo + step * i, func_value(lo + step * i)) for i in range(n + 1)]
