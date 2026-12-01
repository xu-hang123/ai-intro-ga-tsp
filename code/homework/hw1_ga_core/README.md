# 作业一 · 遗传算法核心

**文件**：`homework/hw1_ga_core/ga_core.py` ｜ **6 个 TODO** ｜ **50 分** ｜ 难度 ★★★

---

## 目标

从零实现遗传算法的六个关键函数，让它能真的把种群一代一代变好。

骨架已经给你了：参数默认值、配置合并、统计量、多样性度量，以及整个 `Engine`
（`reset` / `step` / `run_to` / `stats` / `best`）。你要填的是**器官**。

---

## 六个空

### TODO 1 · `init_individual(problem, rng)`

造一个随机个体，返回 `{"genes": [...], "fitness": float("-inf")}`。

- 基因长度 = `problem.gene_length`，第 i 位调 `problem.init_gene(rng, i)`；
- `problem.kind == "permutation"` 时初值是 `0,1,...,L-1` 的顺序排列，**必须打乱**，
  否则所有个体都是同一条路线，算法根本没法搜索；
- 有 `problem.repair` 就调用它修复非法基因。

⚠️ `rng.shuffle(lst)` 是**原地打乱并返回 `None`**。

### TODO 2 · `evaluate(problem, individual)`

调 `problem.fitness(individual["genes"])`，用给定的 `to_fitness()` 规整，
写回 `individual["fitness"]`，然后返回它。

为什么要用 `to_fitness`：某个分支忘了 `return` 是最常见的 bug，
适应度会变成 `None`，然后后面所有比较都静默出错。拦一道，那个个体自然被淘汰，
你还能继续调试。

### TODO 3 · `select(population, config, rng)`

三种策略都要实现，由 `config["selection"]` 决定：

- **`"roulette"` 轮盘赌**：概率正比适应度。两个坑：
  适应度可能是负数（TSP 就是），要先整体平移 `shift = -min`；
  所有权重加起来 <= 0 时退化成 `population[rng.randrange(n)]`。
- **`"tournament"` 锦标赛**：随机抽 k 个（可重复），最强胜出。k 夹在 `[2, n]`。
- **`"rank"` 线性排名**：先排序，再按名次给权重
  `w[i] = pressure - (pressure-1)*2*i/(n-1)`，然后按权重抽样。
  它对适应度的绝对尺度完全不敏感。

### TODO 4 · `crossover(parent_a, parent_b, problem, config, rng)`

参数是**个体字典**，返回**基因列表的列表**（1 或 2 个）。

- 先掷骰子：`rng.random() >= config["crossover_rate"]` 就返回父代副本；
- `"auto"` 按编码挑：排列→`"ox"`，实数→`"arithmetic"`，其它→`"single"`；
- `"single"` 单点 / `"two"` 两点 / `"uniform"` 均匀 / `"arithmetic"` 算术（BLX-α，夹回 bounds）；
- `"ox"` **已经给你写好了**（`order_crossover`），直接调用。

### TODO 5 · `mutate(genes, problem, config, rng)`

每个基因以 `config["mutation_rate"]` 的概率被扰动，**返回新列表**：

> ⚠️ **这里的 `mutation_rate` 是「按基因」口径**：骰子掷在循环**里面**，每一位各自掷一次。
> 很多教材和现成代码（包括不少 MATLAB 版本）用的是「按个体」口径：每个个体掷一次，
> 中了才动，而且只翻一个位。两者差一个系数 L——同样是写 `pm = 0.1`，
> 按基因的实现每代翻 `N × L × 0.1` 位，按个体只翻 `N × 0.1` 位，20 位编码下差 **20 倍**。
> 如果你从别处抄来一个 0.1 直接填进去，算法会当场退化成随机搜索。
> 本作业请按 1/L 量级取：16 位的串填 `0.06` 左右，100 位填 `0.01` 左右。
> 详细解释见文档 2.2 ⑤。

- `"binary"`：这个位取反；
- `"real"`：加高斯噪声，`sigma = mutation_strength * (上界 - 下界)`，再夹回区间；
- `"permutation"`：**反转一段随机区间**。为什么不是交换两个位置——
  在 TSP 里交换两个城市会破坏 4 条边，几乎总是把好路径改坏；
  反转一段只改 2 条边。实测（种群 100 / 500 代 / pm 0.02 / 精英 2 / 锦标赛 k=3，
  5 个种子取平均）：反转变异 433，交换变异 470。

### TODO 6 · `evolve_once(problem, population, config, rng)`

推进一代：

1. 按适应度降序排一份**副本**；
2. 前 `elitism` 个**深拷贝**进新种群（精英保留）；
3. 循环填空到 `population_size`：选两个父代 → 交叉 → 每个子代先变异再算适应度 → 追加；
4. 返回 `kids[:n]`。

精英保留的作用：没有它，当前最好的个体随时可能被交叉变异毁掉，
最优曲线会出现向下的锯齿；有了它，这条曲线单调不下降。

---

## 验收

```bash
cd ga/lab
uv run python homework/tests/run.py hw1
```

30 个用例，重点检查：排列初值合法、负适应度的轮盘赌、k 越大压力越大、
交叉率为 0 不交叉且返回副本、变异率为 0 不变、精英原样保留、
有精英时最优单调不降、同种子可复现。

---

## 常见错误

| 现象 | 原因 |
|---|---|
| `TypeError: 'NoneType' object is not iterable` | `genes = rng.shuffle(genes)`。<br>`shuffle` 原地打乱并返回 `None` |
| 排列问题的多样性一开始就是 0 | TODO 1 忘了打乱，所有个体都是同一条路线 |
| 轮盘赌永远选第 0 个 | 权重全 <= 0 时忘了退化成均匀随机 |
| TSP 上表现特别差 | 变异用了「交换两个位置」而不是「反转一段」 |
| 最优曲线一直抖 | 精英保留没写对，或者忘了深拷贝基因 |
| 两次运行结果不同 | 你的代码里用了 `random` 模块的全局函数，应该用传进来的 `rng` |
