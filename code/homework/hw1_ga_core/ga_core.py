"""作业一 · 遗传算法核心（Python）

你要在这个文件里实现遗传算法的六个关键函数。文件里已经给好了：
参数默认值、配置合并、统计量、多样性度量，以及整个 Engine 主循环
—— 也就是说「骨架」是现成的，你要填的是「器官」。

六个 TODO 按顺序做，每做完一个就跑一次测试：

    cd ga/lab
    uv run python homework/tests/run.py

★ 不要改动文件里已经写好的部分，测试是按它们写的。
★ 参考实现在 solutions/ga_core.py，但请先自己写，卡住了再去看。

--------------------------------------------------------------------
你会用到的随机数接口（rng 是一个 random.Random 实例，已按种子初始化）：

    rng.random()            返回 [0, 1) 的浮点数
    rng.randrange(n)        返回 [0, n) 的整数
    rng.uniform(a, b)       返回 [a, b] 的浮点数
    rng.gauss(0.0, 1.0)     标准正态分布
    rng.choice(seq)         从序列里随机取一个
    rng.shuffle(lst)        ★ 原地打乱，返回 None！

同一个种子 → 同一串随机数 → 同一次实验结果完全一样。
这是做对照实验的前提。
"""

DEFAULTS = {
    "population_size": 60,
    "max_generations": 200,
    "crossover_rate": 0.9,
    "mutation_rate": 0.02,
    "mutation_strength": 0.2,
    "crossover_type": "auto",
    "selection": "tournament",
    "tournament_size": 3,
    "rank_pressure": 1.8,
    "elitism": 2,
    "seed": 42,
    "stagnation_limit": 0,     # > 0 时，最优值连续这么多代不涨就停止
}


# ====================================================================
# 已经给你写好的小工具 —— 直接用，不用改
# ====================================================================

def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def merge_config(user_config):
    """DEFAULTS ← 问题的 defaults ← 用户传进来的，后面的覆盖前面的。"""
    cfg = dict(DEFAULTS)
    user_config = user_config or {}
    problem = user_config.get("problem")
    if problem is not None:
        cfg.update(problem.defaults or {})
    cfg.update(user_config)
    return cfg


def by_fitness_desc(ind):
    return -ind["fitness"]


def to_fitness(raw):
    """适应度统一成「越大越好」。非有限值（None / NaN / inf）一律视为最差。

    为什么要拦一道：学生代码里最常见的 bug 就是某个分支忘了 return，
    适应度变成 None，然后后面所有比较都在静默出错。拦一下，那个个体
    自然被淘汰，你还能继续调试。
    """
    if isinstance(raw, bool):
        raw = float(raw)
    if not isinstance(raw, (int, float)):
        return float("-inf")
    raw = float(raw)
    if raw != raw:                      # NaN
        return float("-inf")
    return raw


# ====================================================================
# TODO 1 / 6 —— init_individual(problem, rng)
# --------------------------------------------------------------------
# 造一个随机个体，返回一个字典：{"genes": [...], "fitness": -inf}
#
# 步骤：
#   1. genes 的长度是 problem.gene_length；
#   2. 第 i 位调用 problem.init_gene(rng, i) 取初值；
#   3. 如果 problem.kind == "permutation"，初值是 0,1,2,...,L-1 这个
#      「顺序排列」，必须用 rng.shuffle(genes) 打乱 —— 注意它是原地
#      打乱、返回 None，所以单独写一行调用，不要把返回值赋回来；
#   4. 如果问题有 repair，调用 problem.repair(genes) 修复非法基因；
#   5. fitness 先填 float("-inf")，它由 TODO 2 的 evaluate 负责算。
# ====================================================================

def init_individual(problem, rng):
    length = problem.gene_length
    if problem.kind == "permutation":
        genes = list(range(length))
        rng.shuffle(genes)
    else:
        genes = [problem.init_gene(rng, i) for i in range(length)]
    repair = getattr(problem, "repair", None)
    if repair is not None:
        genes = repair(genes)
    return {"genes": genes, "fitness": float("-inf")}


# ====================================================================
# TODO 2 / 6 —— evaluate(problem, individual)
# --------------------------------------------------------------------
# 算适应度并写回个体。
#
# 要求：
#   - 调用 problem.fitness(individual["genes"]) 拿到原始值；
#   - 用上面给你的 to_fitness() 把它规整成「有限数字或 -inf」；
#   - 写回 individual["fitness"]；
#   - 返回这个适应度。
# ====================================================================

def evaluate(problem, individual):
    fitness = to_fitness(problem.fitness(individual["genes"]))
    individual["fitness"] = fitness
    return fitness


# ====================================================================
# TODO 3 / 6 —— select(population, config, rng)
# --------------------------------------------------------------------
# 从种群中挑一个个体当父代，返回那个个体（字典本身，不是下标）。
# 三种策略由 config["selection"] 决定，三种都要写：
#
#   "roulette"  轮盘赌
#       概率正比于适应度。两个坑必须处理：
#         a) 适应度可能是负数（比如 TSP 的适应度是负的路径长度），
#            必须先整体平移成非负：shift = -min_fitness，
#            权重 w = fitness + shift；
#         b) 如果所有 w 加起来 <= 0（全部相等或全为 0），
#            退化成均匀随机：return population[rng.randrange(n)]。
#       抽样方法：total = sum(w)；r = rng.random() * total；
#       从前往后累加，第一次「累加值 > r」的那个就是答案。
#
#   "tournament"  锦标赛
#       随机抽 k 个（k = config["tournament_size"]，可以重复抽到同一个），
#       其中适应度最高的那个胜出。k 越大，选择压力越大。
#       k 要限制在 [2, len(population)] 之间。
#
#   "rank"  线性排名
#       先按适应度从高到低排序，再按名次给权重：
#           第 0 名（最好）权重 = pressure
#           最后一名          权重 = 2 - pressure
#           中间线性插值
#       pressure = config["rank_pressure"]，夹在 [1, 2] 之间。
#       公式：w[i] = pressure - (pressure - 1) * 2 * i / (n - 1)
#       然后按权重做和轮盘赌一样的抽样。
#       它的好处是对适应度的绝对尺度完全不敏感 —— 适应度整体
#       乘 1000 也不影响结果。
#
#   其它值一律按 "tournament" 处理。
# ====================================================================

def select(population, config, rng):
    n = len(population)
    mode = config.get("selection", "tournament")

    if mode == "roulette":
        fitnesses = [ind["fitness"] for ind in population]
        lowest = min(fitnesses)
        shift = -lowest if lowest < 0 else 0.0
        weights = [f + shift for f in fitnesses]
        total = sum(weights)
        if total <= 0:
            return population[rng.randrange(n)]
        r = rng.random() * total
        acc = 0.0
        for i in range(n):
            acc += weights[i]
            if acc > r:
                return population[i]
        return population[-1]

    if mode == "rank":
        ordered = sorted(population, key=by_fitness_desc)
        pressure = config.get("rank_pressure", 1.8)
        pressure = max(1.0, min(2.0, pressure))
        if n == 1:
            return ordered[0]
        weights = [pressure - (pressure - 1) * 2 * i / (n - 1) for i in range(n)]
        total = sum(weights)
        r = rng.random() * total
        acc = 0.0
        for i in range(n):
            acc += weights[i]
            if acc > r:
                return ordered[i]
        return ordered[-1]

    k = int(config.get("tournament_size", 3))
    k = max(2, min(k, n))
    best = None
    for _ in range(k):
        candidate = population[rng.randrange(n)]
        if best is None or candidate["fitness"] > best["fitness"]:
            best = candidate
    return best


# ====================================================================
# TODO 4 / 6 —— crossover(parent_a, parent_b, problem, config, rng)
# --------------------------------------------------------------------
# 交叉：把两个父代的部分基因拼起来。参数是**个体字典**，返回值是
# 一个「子代基因数组」的列表（1 个或 2 个），比如 [child_genes]。
#
# 第一步：先掷一次骰子。
#   如果 rng.random() >= config["crossover_rate"]（也就是「这次不交叉」），
#   直接返回两个父代基因的副本：
#       return [list(parent_a["genes"]), list(parent_b["genes"])]
#   如果基因长度小于 2，也没法交叉，同样返回副本。
#
# 第二步：决定用哪种交叉方式：
#       kind = config["crossover_type"]
#       if kind == "auto":
#           if problem.kind == "permutation": kind = "ox"
#           elif problem.kind == "real":      kind = "arithmetic"
#           else:                             kind = "single"
#
# 第三步：按 kind 生成子代。
#
#   "single"  单点交叉
#       随机选一个切点 cut ∈ [1, L-1]：
#           child1 = A[:cut] + B[cut:]
#           child2 = B[:cut] + A[cut:]
#
#   "two"  两点交叉
#       随机选两个**不同**的切点（各在 [1, L-1] 内），
#       设 lo = min、hi = max，把中间那一段在两个父代之间交换：
#           child1 = A[:lo] + B[lo:hi] + A[hi:]
#           child2 = B[:lo] + A[lo:hi] + B[hi:]
#
#   "uniform"  均匀交叉
#       逐位掷硬币：正面 child1 取 A 的这一位、child2 取 B 的；反面反过来。
#
#   "arithmetic"  算术交叉（实数编码用）
#       逐位做线性插值，alpha 每次取 rng.uniform(-0.25, 1.25)：
#           child1[i] = A[i] + alpha * (B[i] - A[i])
#           child2[i] = B[i] + alpha * (A[i] - B[i])
#       然后用 clamp 夹回 problem.bounds = (下界, 上界)。
#       允许 alpha 稍微超出 [0,1] 是故意的：那叫 BLX-α，
#       让子代有机会跳出父母张成的区间，扩大探索范围。
#
#   "ox"  顺序交叉（排列编码用）
#       ★ 这个不用你写：下面已经给了 order_crossover()，直接调用：
#           return [order_crossover(A, B, rng), order_crossover(B, A, rng)]
#         注意 A、B 指的是 parent_a["genes"] 和 parent_b["genes"]。
#
# 返回的子代不要在这里算适应度，evolve_once 会统一算。
# ====================================================================

def crossover(parent_a, parent_b, problem, config, rng):
    genes_a = parent_a["genes"]
    genes_b = parent_b["genes"]
    L = len(genes_a)

    if rng.random() >= config.get("crossover_rate", 0.9) or L < 2:
        return [list(genes_a), list(genes_b)]

    kind = config.get("crossover_type", "auto")
    if kind == "auto":
        if problem.kind == "permutation":
            kind = "ox"
        elif problem.kind == "real":
            kind = "arithmetic"
        else:
            kind = "single"

    if kind == "ox":
        return [order_crossover(genes_a, genes_b, rng),
                order_crossover(genes_b, genes_a, rng)]

    if kind == "single":
        cut = rng.randrange(1, L)
        return [genes_a[:cut] + genes_b[cut:],
                genes_b[:cut] + genes_a[cut:]]

    if kind == "two":
        lo = rng.randrange(1, L)
        hi = rng.randrange(1, L)
        while hi == lo:
            hi = rng.randrange(1, L)
        if lo > hi:
            lo, hi = hi, lo
        return [genes_a[:lo] + genes_b[lo:hi] + genes_a[hi:],
                genes_b[:lo] + genes_a[lo:hi] + genes_b[hi:]]

    if kind == "uniform":
        child1 = []
        child2 = []
        for i in range(L):
            if rng.random() < 0.5:
                child1.append(genes_a[i])
                child2.append(genes_b[i])
            else:
                child1.append(genes_b[i])
                child2.append(genes_a[i])
        return [child1, child2]

    if kind == "arithmetic":
        low, high = problem.bounds or (0.0, 1.0)
        child1 = []
        child2 = []
        for i in range(L):
            alpha = rng.uniform(-0.25, 1.25)
            child1.append(clamp(genes_a[i] + alpha * (genes_b[i] - genes_a[i]), low, high))
            child2.append(clamp(genes_b[i] + alpha * (genes_a[i] - genes_b[i]), low, high))
        return [child1, child2]

    cut = rng.randrange(1, L)
    return [genes_a[:cut] + genes_b[cut:],
            genes_b[:cut] + genes_a[cut:]]


# ====================================================================
# ★ 已经给你写好的：顺序交叉（OX）
# --------------------------------------------------------------------
# 排列编码专用。它保证子代仍然是一个合法排列（不重复、不缺失）：
#   1. 在 A 上随机取一段 [lo, hi]，整段复制到子代的相同位置；
#   2. 从 B 的 hi+1 位置开始绕圈扫描，把还没用过的城市依次填进
#      子代的空位（从 hi+1 开始，绕回开头）。
# 作业二会让你自己写一遍。
# ====================================================================

def order_crossover(parent_a, parent_b, rng):
    L = len(parent_a)
    if L < 2:
        return list(parent_a)
    i = rng.randrange(L)
    j = rng.randrange(L)
    lo, hi = min(i, j), max(i, j)
    child = [None] * L
    used = set()
    for k in range(lo, hi + 1):
        child[k] = parent_a[k]
        used.add(parent_a[k])
    idx = (hi + 1) % L
    for k in range(L):
        gene = parent_b[(hi + 1 + k) % L]
        if gene not in used:
            child[idx] = gene
            used.add(gene)
            idx = (idx + 1) % L
    return child


# ====================================================================
# TODO 5 / 6 —— mutate(genes, problem, config, rng)
# --------------------------------------------------------------------
# 变异：返回一个**新的**基因数组（不要改动传进来的那个）。
#
# 规则统一是「每一个基因以 config["mutation_rate"] 的概率被扰动」，
# 但三种编码的「扰动」不是同一个动作：
#
#   problem.kind == "binary"
#       把这个位取反：genes[i] = 0 if genes[i] else 1
#
#   problem.kind == "real"
#       加一个高斯噪声。噪声强度 sigma =
#       config["mutation_strength"] * (上界 - 下界)，也就是：
#           b = problem.bounds or (0.0, 1.0)
#           sigma = config["mutation_strength"] * (b[1] - b[0])
#           genes[i] = clamp(genes[i] + rng.gauss(0.0, 1.0) * sigma, b[0], b[1])
#
#   problem.kind == "permutation"
#       反转一段随机区间（inversion）：随机取另一个下标 j，
#       把 [min(i,j), max(i,j)] 这一段整个倒过来。
#       为什么不是「交换两个位置」：在 TSP 里交换两个城市会破坏 4 条边，
#       几乎总是把一条好路径改坏；而反转一段只改变 2 条边，是真正能把
#       路径越改越短的动作。实测（种群 100 / 500 代 / pm 0.02 / 精英 2 /
#       锦标赛 k=3，5 个种子取平均）：反转变异 433，交换变异 470。
#
# 最后：如果问题有 repair，调用它修复，然后返回。
# ====================================================================

def mutate(genes, problem, config, rng):
    out = list(genes)
    rate = config.get("mutation_rate", 0.02)
    L = len(out)

    if problem.kind == "permutation":
        for i in range(L):
            if rng.random() < rate:
                j = rng.randrange(L)
                lo, hi = (i, j) if i <= j else (j, i)
                out[lo:hi + 1] = out[lo:hi + 1][::-1]
    elif problem.kind == "real":
        low, high = problem.bounds or (0.0, 1.0)
        sigma = config.get("mutation_strength", 0.2) * (high - low)
        for i in range(L):
            if rng.random() < rate:
                out[i] = clamp(out[i] + rng.gauss(0.0, 1.0) * sigma, low, high)
    else:
        for i in range(L):
            if rng.random() < rate:
                out[i] = 0 if out[i] else 1

    repair = getattr(problem, "repair", None)
    if repair is not None:
        out = repair(out)
    return out


# ====================================================================
# TODO 6 / 6 —— evolve_once(problem, population, config, rng)
# --------------------------------------------------------------------
# 推进一代：从当前种群生成下一代种群。返回新的种群列表（list of dict）。
#
# 步骤：
#   1. 先把当前种群按适应度从高到低排一份序（不要改动原列表）：
#          ordered = sorted(population, key=by_fitness_desc)
#   2. 精英保留：把前 elite 个原样复制进新种群，不参与交叉变异。
#          n = config["population_size"]
#          elite = max(0, min(int(config["elitism"]), len(ordered), n))
#          复制时要深拷贝基因：
#              {"genes": list(ordered[e]["genes"]), "fitness": ordered[e]["fitness"]}
#      为什么要有精英保留：没有它，当前最好的个体随时可能在交叉变异中
#      被毁掉，于是「最优适应度曲线」会出现向下的锯齿。加上之后，
#      这条曲线就是单调不下降的。测试会检查这一点。
#   3. 循环填空，直到新种群长度达到 n：
#          a) 用 select() 挑两个父代；
#          b) 用 crossover() 生成子代（可能是 1 个或 2 个）；
#          c) 每个子代先 mutate()，再用 evaluate() 算适应度，
#             然后 append 进新种群；
#          d) 注意别超过 n 个 —— 子代可能一次给两个。
#   4. 返回 kids[:n]
# ====================================================================

def evolve_once(problem, population, config, rng):
    ordered = sorted(population, key=by_fitness_desc)
    n = int(config.get("population_size", len(population)))
    elite = max(0, min(int(config.get("elitism", 0)), len(ordered), n))

    kids = [{"genes": list(ordered[e]["genes"]), "fitness": ordered[e]["fitness"]}
            for e in range(elite)]

    while len(kids) < n:
        parent_a = select(population, config, rng)
        parent_b = select(population, config, rng)
        for child_genes in crossover(parent_a, parent_b, problem, config, rng):
            if len(kids) >= n:
                break
            genes = mutate(child_genes, problem, config, rng)
            child = {"genes": genes, "fitness": float("-inf")}
            evaluate(problem, child)
            kids.append(child)

    return kids[:n]


# ====================================================================
# 下面全部已经给你写好了 —— 它们调用上面六个函数。
# 你不需要改，但值得读一遍，理解自己在整个流程里的位置。
# ====================================================================

def diversity(problem, population):
    """种群多样性 ∈ [0, 1]。1 = 完全分散，0 = 所有个体一模一样。

    二进制用「每一位的二元熵」、实数用「每一位标准差的归一化值」、
    排列用「每一位城市编号的熵」，最后都对位数取平均。
    """
    import math
    n = len(population)
    if n < 2:
        return 0.0
    L = len(population[0]["genes"])
    if L == 0:
        return 0.0
    total = 0.0

    if problem.kind == "real":
        b = problem.bounds or (0.0, 1.0)
        max_std = (b[1] - b[0]) / math.sqrt(12.0)
        for k in range(L):
            vals = [population[i]["genes"][k] for i in range(n)]
            mean = sum(vals) / n
            var = sum((v - mean) ** 2 for v in vals) / n
            total += min(1.0, math.sqrt(var) / max_std) if max_std > 0 else 0.0
        return total / L

    if problem.kind == "permutation":
        log_L = math.log(L) if L > 1 else 0.0
        if log_L <= 0:
            return 0.0
        for k in range(L):
            counts = {}
            for i in range(n):
                g = population[i]["genes"][k]
                counts[g] = counts.get(g, 0) + 1
            h = 0.0
            for c in counts.values():
                p = c / float(n)
                h -= p * math.log(p)
            total += h / log_L
        return total / L

    for k in range(L):
        ones = sum(1 for i in range(n) if population[i]["genes"][k])
        q = ones / float(n)
        total += 0.0 if (q <= 0 or q >= 1) else (-q * math.log(q) - (1 - q) * math.log(1 - q)) / math.log(2)
    return total / L


def compute_stats(problem, population, generation):
    n = len(population)
    best = float("-inf")
    worst = float("-inf")
    total = 0.0
    count = 0
    best_ind = population[0] if n else None
    for i in range(n):
        f = population[i]["fitness"]
        if f > best:
            best = f
            best_ind = population[i]
        if i == 0 or f > worst:
            worst = f
        if f != float("-inf") and f == f:
            total += f
            count += 1
    return {
        "generation": generation,
        "best": best,
        "mean": (total / count) if count else 0.0,
        "worst": worst,
        "diversity": diversity(problem, population),
        "best_individual": best_ind,
    }


class Engine(object):
    """一次实验。这个是给你的：它调用上面六个函数。

    用法：
        engine = create_engine({"problem": OneMax(), "seed": 42})
        engine.run(120)              # 一路跑到第 120 代
        for _ in range(10):
            engine.step()            # 或者一代一代走
        engine.stats()               # 当前统计
    """

    def __init__(self, user_config):
        self.config = merge_config(user_config)
        self.problem = self.config.get("problem")
        if self.problem is None:
            raise ValueError("create_engine 需要一个 problem")
        self.history = []
        self._rng = None
        self._population = []
        self._generation = 0
        self._evaluations = 0
        self._converged = False
        self._stagnation = 0
        self._last_best = float("-inf")
        self.reset()

    # ---- 只读属性，读起来像 JS 那边 ----
    @property
    def population(self):
        return self._population

    @property
    def generation(self):
        return self._generation

    @property
    def evaluations(self):
        return self._evaluations

    @property
    def converged(self):
        return self._converged

    def reset(self):
        import random
        self._rng = random.Random(self.config["seed"])
        self._population = []
        for _ in range(int(self.config["population_size"])):
            ind = init_individual(self.problem, self._rng)
            evaluate(self.problem, ind)
            self._population.append(ind)
        self._generation = 0
        self._evaluations = int(self.config["population_size"])
        self._converged = False
        self._stagnation = 0
        self._last_best = float("-inf")
        self.history = []
        s = compute_stats(self.problem, self._population, 0)
        self._record(s)
        return s

    def _record(self, s):
        self.history.append({
            "generation": s["generation"],
            "best": s["best"],
            "mean": s["mean"],
            "worst": s["worst"],
            "diversity": s["diversity"],
        })

    def step(self):
        if self._converged:
            return compute_stats(self.problem, self._population, self._generation)
        self._population = evolve_once(self.problem, self._population, self.config, self._rng)
        self._generation += 1
        self._evaluations += len(self._population)
        s = compute_stats(self.problem, self._population, self._generation)
        if s["best"] > self._last_best + 1e-12:
            self._last_best = s["best"]
            self._stagnation = 0
        else:
            self._stagnation += 1
        limit = int(self.config.get("stagnation_limit") or 0)
        if limit > 0 and self._stagnation >= limit:
            self._converged = True
        self._record(s)
        return s

    def run_to(self, target_generation):
        guard = 0
        while self._generation < target_generation and not self._converged and guard < 1000000:
            self.step()
            guard += 1
        return compute_stats(self.problem, self._population, self._generation)

    def stats(self):
        return compute_stats(self.problem, self._population, self._generation)

    def best(self):
        s = self.stats()
        ind = s["best_individual"]
        if ind is None:
            return None
        return {"genes": list(ind["genes"]), "fitness": ind["fitness"]}

    def run(self, max_generations=None):
        self.reset()
        target = int(self.config["max_generations"] if max_generations is None else max_generations)
        self.run_to(target)
        return self.stats()


def create_engine(user_config):
    return Engine(user_config)
