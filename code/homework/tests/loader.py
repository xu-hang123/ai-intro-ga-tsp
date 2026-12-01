"""作业测试的模块加载器。

为什么要单独抽一层：测试既要在「你的作业代码」上跑，也要能在
「参考答案」上跑（用来验证测试本身没写错）。

    uv run python homework/tests/run.py               # 测你的作业
    uv run python homework/tests/run.py --solution    # 测参考答案

设置环境变量 GA_LAB_USE_SOLUTION=1 就切到参考答案。
"""
import importlib
import os

USE_SOLUTION = os.environ.get("GA_LAB_USE_SOLUTION") == "1"


def _load(name):
    return importlib.import_module(name)


def ga_core():
    """作业一：遗传算法核心。"""
    if USE_SOLUTION:
        return _load("solutions.ga_core")
    return _load("homework.hw1_ga_core.ga_core")


def problems():
    """作业二：自己写一个问题。"""
    if USE_SOLUTION:
        return _load("solutions.problems")
    return _load("homework.hw2_problem.problems")


def experiment():
    """作业三：参数对照实验。"""
    if USE_SOLUTION:
        return _load("solutions.experiment")
    return _load("homework.hw3_analysis.experiment")
