"""作业二 · 自己写一个问题（Python）

遗传算法本身是「通用」的：它只认一个数字 —— 适应度。所以真正决定
成败的往往不是算法，而是**你怎么把问题翻译成基因和适应度**。

这个文件里有三个 TODO：

    TODO 1  Knapsack.fitness()    露营打包：两个上限下的 0/1 背包
    TODO 2  TSP.fitness()         环球旅行：注意适应度的方向
    TODO 3  order_crossover()     顺序交叉 OX（排列编码最关键的一步）

写法参考已经给你的 `homework/problem_base.py`（里面是 OneMax 和函数极值）。

做完之后跑测试：

    cd ga/lab
    uv run python homework/tests/run.py
"""
import math

from homework.problem_base import Problem


# ====================================================================
# 题目数据 —— 写死的，保证每个人做的题一样，结果可比
# ====================================================================

# 20 件露营装备：(名称, 重量 kg, 体积 L, 价值分)
# 背包**同时**限重 12 kg、限体积 35 L。
# 用二维动态规划算出来的最优总价值分是 103 分。
DEFAULT_GEAR = [
    ("帐篷", 3.2, 12.0, 10),
    ("睡袋", 1.8, 9.0, 9),
    ("防潮垫", 0.6, 5.0, 6),
    ("冲锋衣", 0.9, 4.0, 8),
    ("登山鞋", 1.2, 6.0, 7),
    ("头灯", 0.3, 0.5, 5),
    ("水壶", 0.4, 1.2, 6),
    ("净水器", 0.5, 1.5, 7),
    ("压缩饼干", 1.5, 2.5, 8),
    ("能量棒", 0.4, 0.8, 5),
    ("急救包", 0.8, 3.0, 10),
    ("对讲机", 0.5, 1.0, 6),
    ("充电宝", 0.6, 0.7, 7),
    ("地图和指南针", 0.2, 0.3, 6),
    ("雨衣", 0.4, 1.2, 5),
    ("登山杖", 1.0, 3.0, 6),
    ("户外炊具", 1.3, 6.0, 7),
    ("气罐", 0.7, 1.8, 6),
    ("登山绳", 1.1, 2.2, 5),
    ("单反相机", 1.4, 3.5, 6),
]
WEIGHT_LIMIT = 12.0     # kg
VOLUME_LIMIT = 35.0     # L
GEAR_BEST = 103         # 动态规划算出来的最优价值分

# 41 个国家的首都 / 主要城市：(名称, 国家/地区, 经度, 纬度)
# 里程用大圆公式（haversine）算，单位公里。
# 最近邻贪心法约 90938 公里；随便乱排平均约 348003 公里。
DEFAULT_CITIES = [
    ("北京", "中国", 116.41, 39.90),
    ("东京", "日本", 139.69, 35.69),
    ("首尔", "韩国", 126.98, 37.57),
    ("新德里", "印度", 77.21, 28.61),
    ("曼谷", "泰国", 100.50, 13.76),
    ("新加坡", "新加坡", 103.82, 1.35),
    ("雅加达", "印度尼西亚", 106.85, -6.21),
    ("马尼拉", "菲律宾", 120.98, 14.60),
    ("河内", "越南", 105.83, 21.03),
    ("迪拜", "阿联酋", 55.27, 25.20),
    ("利雅得", "沙特阿拉伯", 46.72, 24.63),
    ("德黑兰", "伊朗", 51.39, 35.69),
    ("伊斯坦布尔", "土耳其", 28.98, 41.01),
    ("莫斯科", "俄罗斯", 37.62, 55.75),
    ("阿拉木图", "哈萨克斯坦", 76.89, 43.24),
    ("伦敦", "英国", -0.13, 51.51),
    ("巴黎", "法国", 2.35, 48.86),
    ("柏林", "德国", 13.40, 52.52),
    ("罗马", "意大利", 12.50, 41.90),
    ("马德里", "西班牙", -3.70, 40.42),
    ("阿姆斯特丹", "荷兰", 4.90, 52.37),
    ("斯德哥尔摩", "瑞典", 18.07, 59.33),
    ("华沙", "波兰", 21.01, 52.23),
    ("雅典", "希腊", 23.73, 37.98),
    ("开罗", "埃及", 31.24, 30.04),
    ("内罗毕", "肯尼亚", 36.82, -1.29),
    ("拉各斯", "尼日利亚", 3.38, 6.52),
    ("约翰内斯堡", "南非", 28.05, -26.20),
    ("卡萨布兰卡", "摩洛哥", -7.59, 33.57),
    ("亚的斯亚贝巴", "埃塞俄比亚", 38.75, 9.02),
    ("纽约", "美国", -74.01, 40.71),
    ("洛杉矶", "美国", -118.24, 34.05),
    ("多伦多", "加拿大", -79.38, 43.65),
    ("墨西哥城", "墨西哥", -99.13, 19.43),
    ("圣保罗", "巴西", -46.63, -23.55),
    ("布宜诺斯艾利斯", "阿根廷", -58.38, -34.60),
    ("利马", "秘鲁", -77.04, -12.05),
    ("圣地亚哥", "智利", -70.65, -33.46),
    ("波哥大", "哥伦比亚", -74.07, 4.71),
    ("悉尼", "澳大利亚", 151.21, -33.87),
    ("奥克兰", "新西兰", 174.76, -36.85),
]

EARTH_RADIUS_KM = 6371.0


def haversine(lon1, lat1, lon2, lat2):
    """球面上两点之间的大圆距离（公里）。经纬度单位是度。"""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlam / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(min(1.0, math.sqrt(a)))


# ====================================================================
# TODO 1 / 3 —— Knapsack.fitness()
# --------------------------------------------------------------------
# 场景：周末去徒步露营，背包**同时**限重 12 kg、限体积 35 L。
# 基因 genes 是一个 0/1 列表，genes[i] 为真表示「把第 i 件装备带上」。
# items[i] = (名称, 重量, 体积, 价值分)。
#
# 要满足两条性质：
#   1. 两个上限都没超时，适应度 = 总价值分（把 items[i][3] 累加）；
#   2. 超限时，适应度必须**小于**同等价值的合法方案，而且
#      **超得越多越小** —— 否则搜索就没有「少带一点」的方向感。
#
# 一个可用的扣分写法（两个约束的量纲不同，所以扣分系数也不同）：
#       over = max(0, w - weight_limit) * 6 + max(0, v - volume_limit) * 1.5
#       return max(0, val - over)
# 你也可以自己设计，只要满足上面两条性质。测试是按性质验的，
# 不比对具体公式。
#
# 提示：先用一个 for 循环把 总重量 w、总体积 v、总价值 val 一起算出来，
#       再按「有没有超」分成两种情况返回。
# ====================================================================

class Knapsack(Problem):

    def __init__(self, gear=None, weight_limit=WEIGHT_LIMIT, volume_limit=VOLUME_LIMIT):
        gear = list(DEFAULT_GEAR if gear is None else gear)
        super(Knapsack, self).__init__(
            "knapsack", "露营打包", "binary", len(gear),
            target=GEAR_BEST,
            target_label="动态规划最优 %d 分" % GEAR_BEST,
            items=gear,
            weight_limit=weight_limit,
            volume_limit=volume_limit,
            defaults={
                "population_size": 80, "max_generations": 300,
                "crossover_rate": 0.9, "mutation_rate": 0.05,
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
        weight = self.total_weight(genes)
        volume = self.total_volume(genes)
        value = self.total_value(genes)

        over_weight = max(0.0, weight - self.weight_limit)
        over_volume = max(0.0, volume - self.volume_limit)
        if over_weight == 0.0 and over_volume == 0.0:
            return value

        penalty = over_weight * 6.0 + over_volume * 1.5
        return max(0.0, value - penalty)

    def total_weight(self, genes):
        return sum(self.items[i][1] for i in range(len(genes)) if genes[i])

    def total_volume(self, genes):
        return sum(self.items[i][2] for i in range(len(genes)) if genes[i])

    def total_value(self, genes):
        return sum(self.items[i][3] for i in range(len(genes)) if genes[i])

    def decode(self, genes):
        picked = [self.items[i][0] for i in range(len(genes)) if genes[i]]
        dropped = [self.items[i][0] for i in range(len(genes)) if not genes[i]]
        return {
            "picked": picked, "dropped": dropped,
            "weight": self.total_weight(genes),
            "volume": self.total_volume(genes),
            "value": self.total_value(genes),
        }

    def describe(self, genes):
        d = self.decode(genes)
        ok = d["weight"] <= self.weight_limit and d["volume"] <= self.volume_limit
        return "带了 %d 件，%.1f/%.0f kg，%.1f/%.0f L，价值 %d 分%s" % (
            len(d["picked"]), d["weight"], self.weight_limit,
            d["volume"], self.volume_limit, d["value"],
            "" if ok else "（超标了！）",
        )


# ====================================================================
# TODO 2 / 3 —— TSP.fitness()
# --------------------------------------------------------------------
# 场景：环球旅行，走遍 41 个国家的城市，每个只去一次，最后回到出发点。
# genes 是一个 0..n-1 的排列，表示访问顺序。
#
# 要算的是**闭合路线的总里程** L（公里）：
#       L = Σ distance(genes[k], genes[(k + 1) % n])
# 距离矩阵已经预先算好了，放在 self.dist 里，直接查表就行：
#       self.dist[i][j]  就是城市 i 到城市 j 的公里数
# （self.dist 在 __init__ 里用 haversine() 建好，不用你操心。）
#
# ★ 最容易错的一步：本课程统一约定「适应度越大越好」。
#   这里想求的是**最短**路线，所以适应度必须返回 **-L**，不是 L。
#   忘了取负号，GA 会非常努力地帮你找一条最长的环球路线。
#
# 另外：如果算出来不是有限数字（NaN、inf），返回 float("-inf")，
#       让这个个体自然被淘汰，而不是污染整个种群。
# ====================================================================

class TSP(Problem):

    def __init__(self, cities=None):
        cities = list(DEFAULT_CITIES if cities is None else cities)
        super(TSP, self).__init__(
            "tsp", "环球旅行", "permutation", len(cities),
            target=-90938.0,
            target_label="最近邻贪心 90938 公里（比它短就赢了）",
            cities=cities,
            defaults={
                "population_size": 120, "max_generations": 800,
                "crossover_rate": 0.9, "mutation_rate": 0.03,
                "mutation_strength": 0.2, "elitism": 5,
                "selection": "tournament", "tournament_size": 5,
            },
        )
        # 预先算好两两之间的距离矩阵。fitness 里就直接查表，
        # 比每次现场算 haversine 快几十倍（引擎每代要调用它 population_size 次）。
        n = len(cities)
        self.dist = [
            [haversine(cities[i][2], cities[i][3], cities[j][2], cities[j][3])
             for j in range(n)]
            for i in range(n)
        ]

    def init_gene(self, rng, index):
        return index

    def repair(self, genes):
        n = len(self.cities)
        seen = set()
        out = []
        for g in genes:
            g = int(g)
            if 0 <= g < n and g not in seen:
                seen.add(g)
                out.append(g)
        for i in range(n):
            if i not in seen:
                out.append(i)
        genes[:] = out[:len(genes)]
        return genes

    def fitness(self, genes):
        n = len(genes)
        if n < 2:
            return 0.0
        total = 0.0
        for k in range(n):
            a = genes[k]
            b = genes[(k + 1) % n]
            total += self.dist[a][b]
        if not math.isfinite(total):
            return float("-inf")
        return -total

    def tour_length(self, genes):
        f = self.fitness(genes)
        return -f if math.isfinite(f) else float("inf")

    def decode(self, genes):
        return {"order": [self.cities[g][0] for g in genes],
                "length": self.tour_length(genes)}

    def describe(self, genes):
        L = self.tour_length(genes)
        return "总里程 %s 公里" % ("{:,}".format(int(round(L))) if math.isfinite(L) else "—")


# ====================================================================
# TODO 3 / 3 —— order_crossover(parent_a, parent_b, rng)
# --------------------------------------------------------------------
# 排列编码不能直接用单点交叉：如果你把 A 的前半段和 B 的后半段拼起来，
# 结果里会出现重复的城市，同时丢掉另一些城市 —— 那不是一个合法路线。
#
# OX 的做法（保证结果一定是合法排列）：
#   1. 随机取两个下标 i、j，令 lo = min(i, j)，hi = max(i, j)；
#   2. 把 parent_a 在 [lo, hi] 这一段原样复制到子代的相同位置，
#      并把这些城市标记为「已用」；
#   3. 从 parent_b 的 hi+1 位置开始，沿环顺序扫描（越界就绕回 0），
#      遇到「还没用过」的城市，就把它依次填进子代的空位 ——
#      空位的顺序也是从 hi+1 开始绕圈。
#
# 参数是两个「基因列表」（不是个体字典），返回一个新的列表。
# 提示：python 里取模很自然，`(hi + 1 + k) % L` 就是绕圈。
#
# 测试会随机跑 2000 组，检查：
#   - 返回的列表长度和父代一样；
#   - 里面的城市不重复、不缺失（是一个合法排列）；
#   - [lo, hi] 这一段和 parent_a 完全一致 —— 这是 OX 的定义特征。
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
# 便捷构造函数（不用改）
# ====================================================================

def knapsack(gear=None, weight_limit=WEIGHT_LIMIT, volume_limit=VOLUME_LIMIT):
    return Knapsack(gear, weight_limit, volume_limit)


def tsp(cities=None):
    return TSP(cities)
