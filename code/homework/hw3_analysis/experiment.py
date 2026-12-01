"""作业三 · 参数对照实验（Python）

「调参」不是玄学，它是一门做实验的手艺：
    先写下假设 → 只改一个参数 → 每组重复跑几次 → 看分布 → 下结论

这个文件里有两个 TODO：

    TODO 1  sweep()      扫一个参数的一组取值，每组重复跑 N 次
    TODO 2  summarize()  把结果整理成一张 markdown 表格

做完之后：

    cd ga/lab
    uv run python homework/tests/run.py                    # 跑测试
    uv run python run.py --sweep mutation_rate --values 0,0.01,0.05,0.2 --runs 3 --export results/sweep.json
                                                     # 跑一次真的实验，导出到可视化前端看
"""
from homework.hw1_ga_core import ga_core as _ga_core


def _default_create_engine(config):
    return _ga_core.create_engine(config)


# ====================================================================
# TODO 1 / 2 —— sweep(options)
# --------------------------------------------------------------------
# 对**一个**参数扫一组取值，每个取值重复跑 runs 次，把结果汇总成表格数据。
#
# options 的字段：
#   param            要扫的参数名，比如 "mutation_rate"
#   values           取值列表，比如 [0, 0.005, 0.02, 0.1]
#   runs             每个取值重复跑几次（至少 3 次，因为 GA 是随机的）
#   base_config      其余参数的基准配置（字典，不含 param，也不含 problem / seed）
#   problem          问题对象
#   max_generations  每次跑多少代
#   target_fitness   可选：达到这个适应度就算「收敛」，用来统计收敛代数
#   seed_base        第 r 次重复用的种子是 seed_base + r（保证可复现）
#   create_engine    可选：引擎工厂函数，默认用 ga_core.create_engine
#                    （测试会注入别的函数，所以必须支持这个参数）
#
# 返回一个列表，每个取值一行，每行至少要有：
#   {
#     "value": 这个取值,
#     "runs": 实际跑了几次,
#     "best": 各次运行最终 stats()["best"] 的算术平均,
#     "mean": 各次最终 stats()["mean"] 的平均,
#     "worst": 各次最终 stats()["worst"] 的平均,
#     "diversity": 各次最终 stats()["diversity"] 的平均,
#     "generations_to_target": 见下,
#     "reached": 达到 target_fitness 的次数,
#   }
#
# generations_to_target 的定义（很容易写错，看清楚）：
#   - 每次运行都从第 0 代开始，用 step() 一代一代走；
#   - 第一次出现 stats()["best"] >= target_fitness 时，记下当时的代数；
#   - 最后取「达到过的那些次」的平均值；
#   - 如果没有任何一次达到，就是 None；
#   - 如果根本没传 target_fitness，也是 None（不统计）。
#
# 为什么要一代一代 step() 而不是直接 run_to()：只有一步步走，
# 你才知道目标是在第几代第一次被达到的。
#
# 循环结构大致是：
#     for value in values:
#         for r in range(runs):
#             cfg = dict(base_config)
#             cfg[param] = value
#             cfg["problem"] = problem
#             cfg["seed"] = seed_base + r
#             cfg["max_generations"] = max_generations
#             engine = create_engine(cfg)
#             engine.reset()
#             hit = None
#             while engine.generation < max_generations:
#                 engine.step()
#                 if hit is None and target_fitness is not None \
#                         and engine.stats()["best"] >= target_fitness:
#                     hit = engine.generation
#             s = engine.stats()
#             # 累加 s["best"] / s["mean"] / s["worst"] / s["diversity"]
#             # hit 不是 None 就记进收敛代数列表
#         # 算平均，组装成一行
#
# 注意：不要污染传进来的 base_config —— 用 dict(base_config) 拷一份。
# ====================================================================

def sweep(options):
    param = options["param"]
    values = list(options.get("values", []))
    runs = max(1, int(options.get("runs", 3)))
    base_config = dict(options.get("base_config") or {})
    problem = options["problem"]
    max_generations = int(options.get("max_generations", 100))
    target_fitness = options.get("target_fitness")
    seed_base = int(options.get("seed_base", 0))
    create_engine = options.get("create_engine", _default_create_engine)

    rows = []
    for value in values:
        bests, means, worsts, diversities, hits = [], [], [], [], []
        for r in range(runs):
            cfg = dict(base_config)
            cfg[param] = value
            cfg["problem"] = problem
            cfg["seed"] = seed_base + r
            cfg["max_generations"] = max_generations

            engine = create_engine(cfg)
            engine.reset()
            hit = None

            while engine.generation < max_generations:
                engine.step()
                if (hit is None and target_fitness is not None
                        and engine.stats()["best"] >= target_fitness):
                    hit = engine.generation

            stats = engine.stats()
            bests.append(stats["best"])
            means.append(stats["mean"])
            worsts.append(stats["worst"])
            diversities.append(stats["diversity"])
            if hit is not None:
                hits.append(hit)

        rows.append({
            "value": value,
            "runs": runs,
            "best": sum(bests) / runs,
            "mean": sum(means) / runs,
            "worst": sum(worsts) / runs,
            "diversity": sum(diversities) / runs,
            "generations_to_target": (sum(hits) / len(hits)) if hits else None,
            "reached": len(hits),
        })
    return rows


# ====================================================================
# TODO 2 / 2 —— summarize(rows)
# --------------------------------------------------------------------
# 把 sweep() 的结果行列表变成一段 markdown 表格字符串，直接贴进
# report.md 就能渲染。
#
# 要求：
#   - 第一行是表头，包含这些列：
#       参数值 | 运行次数 | 最优适应度 | 平均适应度 | 最差适应度 | 末代多样性 | 收敛代数
#   - 第二行是 markdown 的分隔行：| --- | --- | ... |
#   - 之后每个结果行占一行；
#   - generations_to_target 是 None 时显示成 "—"，不要显示 "None"；
#   - 数字不要抖得太长：适应度保留 3 位小数、多样性保留 3 位小数就够。
#
# 返回一个字符串（结尾有没有换行都行，测试不检查）。
# 提示：先拼一个 lines 列表，最后 "\n".join(lines)。
# ====================================================================

def summarize(rows):
    lines = [
        "| 参数值 | 运行次数 | 最优适应度 | 平均适应度 | 最差适应度 | 末代多样性 | 收敛代数 |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        generations = row.get("generations_to_target")
        if generations is None:
            generations_text = "—"
        elif isinstance(generations, float):
            generations_text = "%.1f" % generations
        else:
            generations_text = str(generations)
        lines.append(
            "| %s | %d | %.3f | %.3f | %.3f | %.3f | %s |" % (
                row["value"], row["runs"], row["best"], row["mean"],
                row["worst"], row["diversity"], generations_text,
            )
        )
    return "\n".join(lines)
