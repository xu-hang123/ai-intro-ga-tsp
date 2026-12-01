#!/usr/bin/env python3
"""跑作业测试。

用法（在 ga/lab/ 目录下执行）：

    uv run python homework/tests/run.py                  # 全部测试
    uv run python homework/tests/run.py hw1              # 只测作业一
    uv run python homework/tests/run.py hw1 hw3          # 只测作业一和作业三
    uv run python homework/tests/run.py --solution       # 测参考答案（用来验证测试本身）

每个作业的测试跑在**独立进程**里，互不干扰。
全部通过时退出码是 0，有任何失败退出码是 1。
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))          # ga/lab/

MODULES = {
    "hw1": "homework.tests.test_hw1",
    "hw2": "homework.tests.test_hw2",
    "hw3": "homework.tests.test_hw3",
}

TITLES = {
    "hw1": "作业一 · 遗传算法核心（6 个 TODO）",
    "hw2": "作业二 · 自己写一个问题（3 个 TODO）",
    "hw3": "作业三 · 参数对照实验（2 个 TODO）",
}


def main(argv):
    use_solution = "--solution" in argv
    names = [a.lower() for a in argv if not a.startswith("-")]
    if not names:
        names = ["hw1", "hw2", "hw3"]
    unknown = [n for n in names if n not in MODULES]
    if unknown:
        print("认不出的测试名：%s" % "、".join(unknown))
        print("可选：" + "、".join(sorted(MODULES)))
        return 2

    env = dict(os.environ)
    env["PYTHONPATH"] = ROOT + os.pathsep + env.get("PYTHONPATH", "")
    env["PYTHONIOENCODING"] = "utf-8"
    env["GA_LAB_USE_SOLUTION"] = "1" if use_solution else "0"

    print("=" * 68)
    print("遗传算法作业测试%s" % ("（参考答案模式）" if use_solution else ""))
    print("=" * 68)

    failed = []
    for name in names:
        print("")
        print("── %s " % TITLES[name] + "─" * max(0, 50 - len(TITLES[name])))
        code = subprocess.call(
            [sys.executable, "-m", "unittest", "-v", MODULES[name]],
            cwd=ROOT, env=env,
        )
        if code != 0:
            failed.append(name)

    print("")
    print("=" * 68)
    if failed:
        print("✗ 没通过：%s" % "、".join(failed))
        print("  提示：先看**第一个**失败项。后面的失败常常是它引起的连锁反应。")
        print("  完整的作业说明在 homework/README.md。")
    else:
        print("✓ 全部通过（%s）。" % "、".join(names))
        print("  现在可以跑一次真实的实验，把结果导出到可视化前端看：")
        print("      uv run python run.py --problem onemax --seed 42")
    print("=" * 68)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
