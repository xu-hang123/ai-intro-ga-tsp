# 作业总说明

遗传算法这一章一共 **11 个 `# TODO`**，全部是 **Python**。
前端（`playground/`）已经给你写好了，你不需要写任何网页代码——
你写完代码，用 `run.py` 把结果导出来，在前端里看它跑成什么样。

---

## 一、先看全貌

| 作业 | 改哪个文件 | 几个空 | 满分 | 难度 | 考什么 |
|---|---|---|---|---|---|
| **作业一** | `homework/hw1_ga_core/ga_core.py` | 6 | 50 | ★★★ | 遗传算法的五个部件 + 主循环怎么串起来 |
| **作业二** | `homework/hw2_problem/problems.py` | 3 | 30 | ★★ | 把现实问题翻译成「基因 + 适应度」 |
| **作业三** | `homework/hw3_analysis/experiment.py` | 2 | 20 | ★★ | 用控制变量法搞清楚一个参数的作用 |

加起来 11 个空、100 分。建议按顺序做——作业三要用到前两个。

---

## 二、三条规矩

1. **交的是你自己账号下的仓库链接**，不是原仓库。先 Fork。
2. **允许讨论思路，不允许互相复制代码。** 讨论完自己敲一遍。
3. **`solutions/` 交作业前别偷看。** 卡住半小时可以看**一个** TODO，
   然后合上它，自己把剩下的写完。

---

## 三、环境

这个项目用 [uv](https://docs.astral.sh/uv/) 管理 Python 环境，**零第三方依赖**。

```bash
cd ga/lab
uv sync                 # 建一个干净的 .venv（很快，因为不用装任何包）
```

没装 uv 的话，直接 `python3` 也能跑——把下面命令里的 `uv run python` 换成 `python3` 就行。

---

## 四、怎么跑测试

```bash
uv run python homework/tests/run.py            # 三个作业全测
uv run python homework/tests/run.py hw1        # 只测作业一
uv run python homework/tests/run.py hw2 hw3    # 只测作业二和作业三
```

一开始你会看到一堆这样的报错——**这是正常的**：

```
ERROR: test_算出正确适应度
    raise NotImplementedError("TODO 2 未实现：evaluate()")
```

它的意思就是「这个空还没填」。**先看第一个失败项**，后面的失败常常是它引起的连锁反应。

全部通过时最后会打印：

```
✓ 全部通过（hw1、hw2、hw3）。
  现在可以跑一次真实的实验，把结果导出到可视化前端看：
      uv run python run.py --problem onemax --seed 42
```

### 想看参考实现能不能通过？

```bash
uv run python homework/tests/run.py --solution
```
这会把测试跑在 `solutions/` 上。它必须全绿——如果它红了，那是测试写错了，告诉老师。

---

## 五、作业一 · 遗传算法核心（50 分）

**文件**：`homework/hw1_ga_core/ga_core.py`

文件里已经给好了参数默认值、配置合并、统计量、多样性度量，以及整个 `Engine` 主循环。
你要填的是**器官**，不是骨架。

| # | 函数 | 一句话 |
|---|---|---|
| TODO 1 | `init_individual(problem, rng)` | 造一个随机个体 |
| TODO 2 | `evaluate(problem, individual)` | 算适应度并写回 |
| TODO 3 | `select(population, config, rng)` | 挑父代（轮盘赌 / 锦标赛 / 排名，三种都要） |
| TODO 4 | `crossover(parent_a, parent_b, problem, config, rng)` | 交叉（单点 / 两点 / 均匀 / 算术；OX 已给你） |
| TODO 5 | `mutate(genes, problem, config, rng)` | 变异（二进制翻转 / 实数高斯 / 排列反转） |
| TODO 6 | `evolve_once(problem, population, config, rng)` | 推进一代（含精英保留） |

### 接口契约

引擎（已给你）会这样调用你的函数，签名一个字都不能改：

```python
individual = init_individual(problem, rng)          # -> {"genes": list, "fitness": float("-inf")}
fitness    = evaluate(problem, individual)          # -> float，并且写回 individual["fitness"]
parent     = select(population, config, rng)        # -> 种群里的**那个字典本身**
children   = crossover(pa, pb, problem, config, rng) # -> [基因列表, ...]（1 或 2 个）
new_genes  = mutate(genes, problem, config, rng)    # -> 新的基因列表
new_pop    = evolve_once(problem, population, config, rng)  # -> 新的种群列表，长度 = population_size
```

- **适应度统一「越大越好」**。最小化问题（比如 TSP 的路径长度）要返回负值。
- `rng` 是 `random.Random` 实例。可用 `rng.random()` / `randrange(n)` / `uniform(a,b)` /
  `gauss(0,1)` / `choice(seq)` / `shuffle(lst)`。
  ⚠️ `shuffle` 是**原地打乱并返回 `None`**，不要写 `genes = rng.shuffle(genes)`。
- `problem` 是一个 `Problem` 子类实例（见 `homework/problem_base.py`），
  有 `kind`（`"binary"` / `"real"` / `"permutation"`）、`gene_length`、`bounds`、`defaults` 等属性。

### 验收标准

测试会逐条检查，重点这几条：

- 排列编码的初值必须是**合法排列**（不重复、不缺失）。
- 轮盘赌要能处理**负适应度**（先整体平移成非负），适应度全平时退化成均匀随机。
- 锦标赛的 k 越大，选出来的个体平均质量越高。
- 交叉率为 0 时返回父代副本，且**不能把父代数组直接交出去**。
- 变异率为 0 时结果不变，且**返回新列表而不是改原列表**。
- 精英保留的个体必须**原样**出现在下一代；有精英时最优适应度**单调不下降**。
- 同一个随机种子，两次运行的历史必须完全一致。

---

## 六、作业二 · 自己写一个问题（30 分）

**文件**：`homework/hw2_problem/problems.py`

| # | 要实现的 | 一句话 |
|---|---|---|
| TODO 1 | `Knapsack.fitness()` | **露营打包**：20 件装备各有名字、重量、体积、价值分；背包**同时**限重 12 kg、限体积 35 L。不超时 = 总价值分，超了按超出量递减 |
| TODO 2 | `TSP.fitness()` | **环球旅行**：41 个国家的城市，适应度 = 闭合路线总里程的**负值**（别忘了负号！） |
| TODO 3 | `order_crossover()` | 排列编码的顺序交叉 OX |

### 两个场景长什么样

**露营打包**（0/1 背包）——基因每一位就是「这件装备带不带」：

```python
items[i] = ("帐篷", 3.2, 12.0, 10)
#          名称   重量kg 体积L 价值分
weight_limit = 12.0      # kg
volume_limit = 35.0      # L
```

| 走法 | 结果 |
|---|---|
| 二维动态规划（真正的最优） | **103 分** |
| 随便乱选 | 几十分 |
| 你写的 GA 应该能跑到 | **103 分**（能追平最优） |

**环球旅行**（TSP）——基因就是一串城市编号：

```python
cities[i] = ("北京", "中国", 116.41, 39.90)
#            名称   国家    经度    纬度
```

| 走法 | 总里程 |
|---|---|
| 随便乱排（平均） | 约 348 003 公里 |
| 贪心：每次都去最近的没去过的城市 | 约 90 938 公里 |
| 你写的 GA 应该能跑到 | 约 86,000 公里（赢过贪心） |

### 验收标准

**露营打包**（测试按性质验，不比对具体公式）：
- 什么都没带时适应度 = 0；
- 两个上限都没超时适应度 = 总价值分；
- **同样价值但超重的方案，适应度必须低于合法方案**；
- **同样价值但超体积的方案，也必须更差**（两个约束是独立的，都得管）；
- 超得越多适应度越低，而且不会崩成 `-inf`；
- 用参考引擎跑 300 代，能找到 90 分以上、且不超过 103 分的方案。

**环球旅行**：
- 适应度等于负的闭合里程（测试会手算一遍跟你对）；
- 短的路线适应度**更高**（忘了负号就会反过来）；
- 北京 → 纽约 的往返量级是 2.2 万公里左右（验距离公式没写错）；
- 用参考引擎跑 400 代，总里程必须真的变短。

**OX**：
- 跑 2000 组随机用例，子代必须都是**合法排列**（不重复、不缺失）；
- 必须符合 OX 的定义特征：**原样保留 `parent_a` 的一段连续区间**，
  其余位置按 `parent_b` 的顺序补齐。

### 提示

背包的经典错误是「超限就返回 0」。想想为什么那样不行：
所有超限个体适应度都变成 0，长得一模一样「差」，搜索就失去了
「少带一点」的方向感。惩罚项的关键是**随超限程度连续递减**。

还有两个坑：**体积约束也要管**（只处理重量会在测试里露馅）；
以及 TSP 的**负号**（这是这一章最常见的错误，没有之一）。

---

## 七、作业三 · 参数对照实验（20 分）

**文件**：`homework/hw3_analysis/experiment.py`

| # | 函数 | 一句话 |
|---|---|---|
| TODO 1 | `sweep(options)` | 扫一个参数的一组取值，每组重复跑 N 次 |
| TODO 2 | `summarize(rows)` | 把结果整理成 markdown 表格 |

**报告**：`homework/hw3_analysis/report.md`（模板已给，照着填）

### 验收标准

- `sweep` 对每个取值返回一行，`runs` 次重复分别用 `seed_base + r` 当种子；
- 每行有 `value / runs / best / mean / worst / diversity / generations_to_target / reached`；
- `generations_to_target` 是**首次**达到 `target_fitness` 的那一代，取达到过的那些次的平均；
  一次都没达到就是 `None`；
- **不能污染传进来的 `base_config`**；
- `summarize` 输出合法的 markdown 表格，`None` 显示成 `—`。

> 作业三的测试会注入一个**假引擎**（第 g 代 best = g × 参数值），
> 所以就算作业一还没做完，作业三也能单独测。

### 报告要求

`report.md` 里要写清楚：**假设 → 实验设置 → 结果表 → 曲线截图 → 结论**。
只贴图不写结论不算完成。

---

## 八、评分标准

| 项目 | 分值 | 怎么给 |
|---|---|---|
| 作业一 | 50 | 6 个 TODO，测试全绿给满；缺一个扣 8 分左右 |
| 作业二 | 30 | 3 个 TODO，每个 10 分 |
| 作业三 · 代码 | 10 | 测试全绿 |
| 作业三 · 报告 | 10 | 有假设、有对照、有数据、有结论 |
| **合计** | **100** | **测试全绿是及格线；报告质量决定高分** |

扣分项：改了 `problem_base.py` 或 `solutions/` 里的文件；`run.py` / 测试文件被改动；
交上来的是原仓库链接而不是自己 fork 的。

---

## 九、提交流程

### 1. Fork + clone

在 GitHub 上点原仓库右上角的 **Fork**，它会复制到你自己的账号下。
然后：

```bash
git clone https://github.com/你的用户名/AIIntroduceCourse.git
cd AIIntroduceCourse/ga/lab
uv sync
```

### 2. 每个作业一个分支

```bash
git checkout -b hw1
```

### 3. 边写边测

```bash
uv run python homework/tests/run.py hw1
```
反复改、反复跑，直到全绿。

### 4. 顺手看看可视化效果

```bash
uv run python run.py --problem onemax --seed 42
```
浏览器打开 `playground/index.html` → 「回放我的实验」→ 选择 `results/last-run.json`，
拖时间轴看你的算法一代一代跑。**把好看的那一帧截图放进报告里。**

### 5. 提交

```bash
git add .
git commit -m "hw1: 实现遗传算法核心的 6 个 TODO"
git push origin hw1
```

### 6. 交上来

把 `https://github.com/你的用户名/AIIntroduceCourse/tree/hw1/ga/lab` 交到教学平台。

三个作业都做完后，把报告放在 `hw3_analysis/report.md`，最后交一次 master 分支的链接。

---

## 十、常见坑

| 现象 | 原因 |
|---|---|
| `ModuleNotFoundError: No module named 'homework'` | 没在 `ga/lab/` 目录下跑命令。`cd ga/lab` 再来 |
| `error: Failed to initialize cache` | uv 的缓存目录不可写。设一个 `UV_CACHE_DIR` 到你有权限的目录 |
| `git push` 报 403 | 你 clone 的是原仓库而不是自己 fork 的 |
| 测试全红但代码看着没错 | 先看**第一个**失败项，后面多半是连锁反应 |
| 布局问题适应度全是 0 | 超重处理不当，见作业二的提示 |
| TSP 越跑越长 | `fitness` 忘了取负号 |
| 每次结果都不一样 | 没有固定随机种子。测试和实验都要求固定 |
| 改了 `solutions/` | 那里不算分，改回来 |
| 前端白屏 | `playground/js/` 下的文件不全；或者浏览器拦住了本地文件，起个 `uv run python -m http.server` |
| 报告只有图没有字 | 要写：你**假设**什么、怎么**设计对照**、数据说明什么、**结论**是什么 |
