# 作业三 · 参数对照实验

**文件**：`homework/hw3_analysis/experiment.py` ｜ **2 个 TODO** ｜ **20 分**（代码 10 + 报告 10）｜ 难度 ★★

---

## 目标

「调参」不是玄学，它是一门做实验的手艺：

> 先写下假设 → 只改一个参数 → 每组重复跑几次 → 看分布 → 下结论

这一作业要你把这件事写成代码，然后拿它真的做一次实验、写一份报告。

---

## 两个空

### TODO 1 · `sweep(options)`

对**一个**参数扫一组取值，每个取值重复跑 `runs` 次，返回结果行列表。

```
options = {
  "param": "mutation_rate",          # 要扫的参数
  "values": [0, 0.005, 0.02, 0.1],   # 取值
  "runs": 3,                         # 每个取值重复几次
  "base_config": {...},              # 其余参数的基准（不含 param / problem / seed）
  "problem": <问题对象>,
  "max_generations": 200,
  "target_fitness": 100.0,           # 可选
  "seed_base": 1000,                 # 第 r 次重复用 seed_base + r
  "create_engine": <引擎工厂>,        # 可选，测试会注入假引擎
}
```

每一行至少有：

```python
{
  "value": 0.02,
  "runs": 3,
  "best": ...,          # 各次最终 stats()["best"] 的平均
  "mean": ...,          # 各次最终 stats()["mean"] 的平均
  "worst": ...,
  "diversity": ...,
  "generations_to_target": ...,   # 见下
  "reached": 2,                   # 达到目标的次数
}
```

`generations_to_target` 的定义（最容易写错）：

- 每次运行从第 0 代开始，用 `step()` **一代一代走**；
- 第一次出现 `stats()["best"] >= target_fitness` 时记下当时的代数；
- 取「达到过的那些次」的平均值；
- 一次都没达到 → `None`；
- 没传 `target_fitness` → `None`。

**为什么要一步步 `step()` 而不是 `run_to()`**：只有一步步走，你才知道目标是在第几代
第一次被达到的。

⚠️ 不要污染传进来的 `base_config`——用 `dict(base_config)` 拷一份。

### TODO 2 · `summarize(rows)`

把结果行变成一段 markdown 表格字符串，直接贴进 `report.md` 就能渲染。
`generations_to_target` 是 `None` 时显示成 `—`，不要显示 `None`。

---

## 验收

```bash
cd ga/lab
uv run python homework/tests/run.py hw3
```

测试注入一个**假引擎**（第 g 代 `best = g × mutation_rate`），所以期望值是可以精确算出来的，
而且**不依赖作业一**。重点检查：每个取值一行、统计量正确、
收敛代数取首次达标那一代、未达标是 `None`、种子是 `seed_base + r`、不污染 `base_config`。

---

## 真跑一次

代码写对之后，用真的引擎跑：

```bash
uv run python run.py --sweep mutation_rate --values 0,0.005,0.01,0.05,0.2 --runs 3
```

它会：

1. 在终端打印一张 markdown 表（直接贴进报告）；
2. 把每个取值的一条代表曲线导出到 `results/last-run.json`。

然后打开 `playground/index.html` → **「回放我的实验」** → 选择那个文件：
你会看到 5 条曲线叠在一起，还有一张「收敛所需代数 vs 参数取值」的柱状图。

**把这张图截图放进报告。** 再看一眼别的参数：

```bash
uv run python run.py --sweep population_size --values 20,60,200 --runs 3
uv run python run.py --sweep elitism --values 0,2,5 --runs 3
uv run python run.py --sweep selection --values roulette,tournament,rank --runs 3
```

---

## 报告要求

模板在 `homework/hw3_analysis/report.md`。必须包含：

| 部分 | 要求 |
|---|---|
| 假设 | 你预期这个参数怎么影响结果，为什么 |
| 实验设置 | 问题、参数取值、重复次数、代数、随机种子 |
| 结果 | 表格（`summarize` 的输出）+ 前端里的曲线对比截图 |
| 结论 | 数据支持你的假设吗？拐点在哪？为什么？ |
| 意外发现 | 有没有哪一组的结果出乎意料 |

**只贴图不写结论不算完成。**

---

## 常见错误

| 现象 | 原因 |
|---|---|
| `test_收敛代数取首次达标的那一代` 失败 | 用了 `run_to()`，只能拿到最终状态，不知道第几代达标 |
| `test_每次重复用不同的种子` 失败 | 所有重复用了同一个种子，等于只跑了一次 |
| `test_不会污染传进来的基准配置` 失败 | 直接改了 `options["base_config"]` |
| `summarize` 输出了 `None` | 忘了把 `None` 转成 `—` |
| 报告里数字和自己跑的对不上 | 报告用的是旧的导出文件，重跑一次 |
