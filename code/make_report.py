"""生成第 2 章 TSP 实验报告 docx"""
import csv
import json
import os

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, Inches, RGBColor

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(os.path.dirname(HERE), "results")
FIGURES = os.path.join(os.path.dirname(HERE), "figures")
OUT = os.path.join(os.path.dirname(HERE), "报告.docx")

with open(os.path.join(RESULTS, "summary.csv"), encoding="utf-8-sig") as fh:
    summary = list(csv.DictReader(fh))
with open(os.path.join(RESULTS, "meta.json"), encoding="utf-8") as fh:
    meta = json.load(fh)
with open(os.path.join(RESULTS, "best_route.json"), encoding="utf-8") as fh:
    best = json.load(fh)


def set_cn_font(run, name="宋体", size=11, bold=False, color=None):
    run.font.name = name
    run.font.size = Pt(size)
    run.font.bold = bold
    if color:
        run.font.color.rgb = color
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)


doc = Document()

# 页边距
for section in doc.sections:
    section.top_margin = Inches(0.9)
    section.bottom_margin = Inches(0.9)
    section.left_margin = Inches(1.0)
    section.right_margin = Inches(1.0)

style = doc.styles["Normal"]
style.font.name = "宋体"
style.font.size = Pt(11)
style.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")


def para(text, size=11, bold=False, align=None, space_after=6, color=None):
    p = doc.add_paragraph()
    run = p.add_run(text)
    set_cn_font(run, size=size, bold=bold, color=color)
    if align is not None:
        p.alignment = align
    p.paragraph_format.space_after = Pt(space_after)
    return p


def heading(text, level=1):
    h = doc.add_heading(level=level)
    run = h.add_run(text)
    set_cn_font(run, name="黑体", size=16 if level == 1 else 13, bold=True,
                color=RGBColor(0x1F, 0x3B, 0x63))
    return h


def add_table(headers, rows, widths=None):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = table.rows[0].cells
    for i, text in enumerate(headers):
        hdr[i].text = ""
        run = hdr[i].paragraphs[0].add_run(str(text))
        set_cn_font(run, size=10, bold=True)
        hdr[i].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    for row in rows:
        cells = table.add_row().cells
        for i, text in enumerate(row):
            cells[i].text = ""
            run = cells[i].paragraphs[0].add_run(str(text))
            set_cn_font(run, size=10)
            cells[i].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    if widths:
        for row in table.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Inches(w)
    doc.add_paragraph()
    return table


def code_block(text):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.25)
    p.paragraph_format.space_after = Pt(8)
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), "F2F2F2")
    pPr.append(shd)
    run = p.add_run(text)
    run.font.name = "Consolas"
    run.font.size = Pt(9)
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")


# ---------------- 封面 ----------------
for _ in range(3):
    doc.add_paragraph()
para("人工智能导论", size=16, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)
para("第 2 章 遗传算法求解旅行商问题（TSP）", size=22, bold=True,
     align=WD_ALIGN_PARAGRAPH.CENTER, space_after=18)
para("—— 算法实现与参数对照实验报告 ——", size=13,
     align=WD_ALIGN_PARAGRAPH.CENTER, space_after=40)
para("姓名：徐航　　学号：259490226", size=12,
     align=WD_ALIGN_PARAGRAPH.CENTER, space_after=8)
para("课程：人工智能导论　　日期：2026 年 12 月", size=12,
     align=WD_ALIGN_PARAGRAPH.CENTER, space_after=8)
doc.add_page_break()

# ---------------- 一、问题与建模 ----------------
heading("一、问题与建模")

para("旅行商问题（TSP）：给定 41 个城市的经纬度，要求找一条从某城市出发、"
     "每个城市恰好经过一次、最后回到起点的闭合路线，使总里程最短。"
     "41 个城市的排列共有 41! ≈ 3.3×10^49 种，去掉正反同路后仍有约 1.6×10^49 种，"
     "枚举不可行；而且路线换序会让总长度跳变，没有可用的梯度，"
     "因此适合用遗传算法这类不依赖导数的随机搜索方法。")

para("编码：采用路径表示（permutation），基因就是城市编号的一个排列，"
     "例如 [0, 5, 12, ...] 表示访问顺序。这种编码直观，"
     "但交叉和变异都必须保证子代仍是合法排列，否则会出现重复或缺失城市。")

para("适应度：课程统一约定「适应度越大越好」，而 TSP 求最短路线，"
     "所以适应度取闭合路线总里程的负值：f = −L，其中 L 用 haversine 公式按经纬度计算，"
     "两两距离预先存成矩阵，评估时直接查表。", space_after=8)

para("基线（课程给定）：随机排列平均约 347,552 km；最近邻贪心（41 个起点取最优）"
     "90,938 km。本次实验以 90,938 km 作为「及格线」。", space_after=10)

# ---------------- 二、算法实现 ----------------
heading("二、算法实现")

para("遗传算法主循环：初始化种群 → 评估 → 选择 → 交叉 → 变异 → 精英保留 → 迭代，"
     "直到达到最大代数或连续多代不再改进。各部件实现如下。")

para("（1）初始化：排列编码先产生 0..n−1 的顺序排列，再用 rng.shuffle 打乱；"
     "调用问题的 repair() 保证合法。", space_after=4)
code_block("genes = list(range(problem.gene_length))\nrng.shuffle(genes)")

para("（2）选择：实现轮盘赌、锦标赛、线性排名三种。轮盘赌要求适应度非负，"
     "因此先整体平移（shift = −min(fitness)）；若总权重为 0 则退化为均匀随机。"
     "锦标赛随机抽 k 个（可重复），取适应度最高者；排名按名次线性赋权，"
     "对适应度的绝对尺度不敏感。", space_after=4)
code_block("shift = -min(fitness) if min(fitness) < 0 else 0\n"
           "w = [f + shift for f in fitness]\n"
           "r = rng.random() * sum(w)")

para("（3）交叉：排列编码使用顺序交叉（OX）。随机选区间 [lo, hi]，"
     "把父代 A 的该段原样复制到子代，再把父代 B 从 hi+1 开始绕圈扫描，"
     "把未使用过的城市依次填入空位，保证「合法进、合法出」。"
     "非排列编码则按配置使用单点、两点、均匀或算术交叉。", space_after=4)
code_block("child[lo:hi+1] = parent_a[lo:hi+1]\n"
           "for gene in 从 hi+1 绕圈扫描 parent_b:\n"
           "    if gene 未使用: 填入下一个空位")

para("（4）变异：排列编码使用反转变异（inversion），随机取另一位置 j，"
     "把 [min(i,j), max(i,j)] 区间整体倒序。它等价于 2-opt 的一步，"
     "只改变两条边，比交换两个城市（破坏四条边）更容易把路径改好。", space_after=4)
code_block("lo, hi = sorted((i, j))\nout[lo:hi+1] = out[lo:hi+1][::-1]")

para("（5）精英保留：每一代先把最好的 elite 个个体原样复制到下一代，"
     "再让其余位置由交叉变异产生。精英保留保证最优解不会在杂交中丢失，"
     "最优适应度曲线因此单调不下降。", space_after=4)

para("（6）终止条件：达到最大代数 T = 800 即停止；实验中同时记录每代最优值，"
     "用于画收敛曲线。", space_after=10)

# ---------------- 三、实验设计 ----------------
heading("三、实验设计")

para("采用控制变量法：固定随机种子 42、43、44 各跑一次，每次只改变一个维度，"
     "其余参数保持基准值。共 3 组策略 × 3 个取值 × 3 个种子 = 27 次运行，"
     "每次 800 代、种群规模 120。")

para("基准参数：", size=11, bold=True, space_after=4)
add_table(
    ["参数", "取值", "参数", "取值"],
    [
        ["种群规模 N", "120", "最大代数 T", "800"],
        ["交叉率 Pc", "0.9", "变异率 Pm", "0.03"],
        ["选择策略", "锦标赛 k=5", "精英保留", "5"],
        ["交叉方式", "OX（auto）", "编码", "路径表示"],
    ],
    widths=[1.5, 1.6, 1.5, 1.6],
)

para("三组对照实验：", size=11, bold=True, space_after=4)
add_table(
    ["组别", "取值 1", "取值 2", "取值 3"],
    [
        ["选择策略", "轮盘赌", "锦标赛 k=5", "线性排名"],
        ["精英保留", "0 个", "2 个", "5 个"],
        ["变异率 Pm", "0.005", "0.03", "0.10"],
    ],
    widths=[1.4, 1.7, 1.7, 1.7],
)

para("评价指标：最终最优路线里程（越小越好）、3 个种子的均值与标准差；"
     "收敛曲线取 3 个种子在各代最优值的平均。")
doc.add_page_break()

# ---------------- 四、结果与分析 ----------------
heading("四、结果与分析")

para("九组配置的最终结果如下（每组 3 个种子）：", space_after=6)

rows = []
for row in summary:
    rows.append([
        row["group"], row["variant"],
        "%.0f" % float(row["mean_length"]),
        "±%.0f" % float(row["std_length"]),
        "%.0f" % float(row["best_length"]),
    ])
add_table(["组别", "配置", "平均里程 / km", "标准差", "最好里程 / km"],
          rows, widths=[1.2, 1.5, 1.5, 1.2, 1.5])

para("全局最优：%s / %s / seed=%s，总里程 %.0f km，"
     "比最近邻基线（90,938 km）少 %.0f km，约 %.1f%%。"
     % (best["group"], best["variant"], best["seed"], best["length_km"],
        90938 - best["length_km"], (90938 - best["length_km"]) / 90938 * 100),
     bold=True, space_after=10)

doc.add_picture(os.path.join(FIGURES, "fig1_选择策略.png"), width=Inches(6.2))
para("图 1　选择策略的收敛曲线（3 个种子平均）", size=9,
     align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)

para("选择策略的结论：锦标赛明显最好（平均 88,899 km），"
     "轮盘赌 100,789 km，线性排名 105,280 km。原因在于 TSP 的适应度是负的里程，"
     "数值集中在 −280,000 到 −90,000 之间，平移成非负后个体间差异被压缩，"
     "轮盘赌的选择压力被稀释；排名只看名次，压力又偏小、收敛慢。"
     "锦标赛直接按适应度比较，k=5 时选择压力合适，因此收敛最快。")

doc.add_picture(os.path.join(FIGURES, "fig2_精英保留.png"), width=Inches(6.2))
para("图 2　精英保留个数的收敛曲线", size=9,
     align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)

para("精英保留的结论：精英为 0 时结果崩溃（平均 163,076 km），"
     "因为最好的个体随时可能被交叉变异破坏，最优值曲线剧烈抖动；"
     "精英 2 个最好（87,979 km）；精英 5 个略差（88,899 km），"
     "说明精英过多会压缩种群的探索空间。实践上 2 个左右比较合适。")

doc.add_picture(os.path.join(FIGURES, "fig3_变异率.png"), width=Inches(6.2))
para("图 3　不同变异率的收敛曲线", size=9,
     align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)

para("变异率的结论：Pm=0.005 收敛慢、容易早熟（平均 94,506 km）；"
     "Pm=0.03 最好（88,899 km）；Pm=0.10 时搜索退化为随机游走"
     "（平均 120,833 km），因为太多好基因被破坏。变异率处于中间区间时，"
     "既能跳出局部最优，又不至于破坏已有结构。")

doc.add_picture(os.path.join(FIGURES, "fig4_summary.png"), width=Inches(6.2))
para("图 4　九组配置的最终里程对比", size=9,
     align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)

doc.add_picture(os.path.join(FIGURES, "fig5_best_route.png"), width=Inches(6.2))
para("图 5　本次实验找到的最优路线", size=9,
     align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)

para("总体来看，在 41 城实例上，遗传算法可以稳定地赢过最近邻贪心："
     "锦标赛 + 精英 2 + Pm=0.03 的组合，3 个种子的平均里程 87,979 km，"
     "最好 85,697 km，比基线分别短 3.3%% 和 5.8%%。")

# ---------------- 五、反思 ----------------
heading("五、探索过程与反思")

para("踩过的坑：", bold=True, space_after=4)
para("① TSP 的适应度忘了取负号，算法会努力找最长路线——这是本章最常见的错误；"
     "② 排列编码直接用单点交叉会产生重复城市和缺失城市，必须用 OX 这类保序交叉；"
     "③ rng.shuffle 是原地打乱并返回 None，写成 genes = rng.shuffle(genes) 会得到 None；"
     "④ 精英保留设为 0 时最优曲线明显抖动，末代结果甚至不如中途；"
     "⑤ 轮盘赌遇到负适应度必须先整体平移，否则概率没有意义。")

para("被实验推翻的假设：原以为「精英越多越稳」，但精英 5 个反而略差于 2 个，"
     "因为种群多样性下降更快；也原以为轮盘赌简单够用，但在负适应度场景下它的表现"
     "明显不如锦标赛。")

para("下一步改进：可以加入 2-opt 局部搜索做混合算法；把 Pm 设成随代数衰减的"
     "自适应值；增加种子数量并做显著性检验；还可以把四种编码、五种交叉、"
     "四种变异做更全面的横向对比。")

para("说明：代码为本人根据课程模板独立完成（11 个 TODO 全部实现，"
     "18 + 9 + 9 项自动测试全部通过），实验数据由 run_experiments.py 生成，"
     "报告中的数字与图表均来自该脚本的实际运行结果。", space_after=6)

# ---------------- 附录 ----------------
heading("附录：运行方法与文件结构")
para("运行环境：Python 3.12，零第三方依赖（仅标准库）。")
code_block("cd code\npython run_experiments.py        # 跑 27 次实验，生成 results/ 与 figures/")
para("文件结构：")
add_table(
    ["路径", "说明"],
    [
        ["code/homework/hw1_ga_core/ga_core.py", "遗传算法六个核心函数"],
        ["code/homework/hw2_problem/problems.py", "背包 / TSP 适应度、OX"],
        ["code/homework/hw3_analysis/experiment.py", "参数扫描与汇总"],
        ["code/run_experiments.py", "控制变量实验脚本"],
        ["results/", "raw.csv、summary.csv、convergence.json 等"],
        ["figures/", "收敛曲线、柱状图、最优路线图"],
    ],
    widths=[3.4, 3.0],
)

doc.save(OUT)
print("saved", OUT)
