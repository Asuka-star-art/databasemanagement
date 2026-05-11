import json

import matplotlib.pyplot as plt
import numpy as np

plt.rcParams["font.sans-serif"] = ["SimHei"]
plt.rcParams["axes.unicode_minus"] = False


def load_results():
    with open("task1_results.json", "r", encoding="utf-8") as f:
        task1 = json.load(f)
    with open("task2_results.json", "r", encoding="utf-8") as f:
        task2 = json.load(f)
    with open("task4_results.json", "r", encoding="utf-8") as f:
        task4 = json.load(f)
    return task1, task2, task4


def plot_task_comparison(task1, task2, task4):
    models = list(task1.keys())
    x = np.arange(len(models))
    width = 0.25

    task1_acc = [task1[model]["accuracy"]["result_accuracy"] for model in models]
    task2_acc = [task2[model]["accuracy"]["result_accuracy"] for model in models]
    task4_acc = [task4[model]["accuracy"]["via_sql_accuracy"] for model in models]

    fig, ax = plt.subplots(figsize=(12, 6))
    rects1 = ax.bar(x - width, task1_acc, width, label="任务1：NQL→SQL")
    rects2 = ax.bar(x, task2_acc, width, label="任务2：结果→SQL")
    rects3 = ax.bar(x + width, task4_acc, width, label="任务4：NQL→结果(通过SQL)")

    ax.set_ylabel("结果准确率")
    ax.set_title("不同模型在三个任务上的准确率对比")
    ax.set_xticks(x)
    ax.set_xticklabels([model.split("/")[-1] for model in models], rotation=45, ha="right")
    ax.legend()
    ax.set_ylim(0, 1)

    def autolabel(rects):
        for rect in rects:
            height = rect.get_height()
            ax.annotate(
                f"{height:.2%}",
                xy=(rect.get_x() + rect.get_width() / 2, height),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
            )

    autolabel(rects1)
    autolabel(rects2)
    autolabel(rects3)
    plt.tight_layout()
    plt.savefig("task_comparison.png", dpi=300)
    print("任务对比图已保存为 task_comparison.png")


def plot_difficulty_analysis(task1):
    models = list(task1.keys())
    difficulties = ["easy", "medium", "hard"]

    fig, axes = plt.subplots(1, 3, figsize=(18, 6))
    fig.suptitle("不同难度题目准确率分析（任务1）", fontsize=16)

    for i, diff in enumerate(difficulties):
        accs = []
        for model in models:
            details = task1[model]["details"]
            diff_cases = [c for c in details if c["difficulty"] == diff]
            correct = sum(1 for c in diff_cases if c["result_correct"])
            acc = correct / len(diff_cases) if len(diff_cases) > 0 else 0
            accs.append(acc)

        axes[i].bar([model.split("/")[-1] for model in models], accs)
        axes[i].set_title(f"{diff}难度")
        axes[i].set_ylim(0, 1)
        axes[i].tick_params(axis="x", rotation=45)

        for j, value in enumerate(accs):
            axes[i].text(j, value + 0.02, f"{value:.2%}", ha="center")

    plt.tight_layout()
    plt.savefig("difficulty_analysis.png", dpi=300)
    print("难度分析图已保存为 difficulty_analysis.png")


def analyze_errors(task1):
    error_types = {
        "语法错误": 0,
        "表/列名错误": 0,
        "逻辑错误": 0,
        "聚合函数错误": 0,
        "连接错误": 0,
        "子查询错误": 0,
        "其他错误": 0,
    }

    total_errors = 0
    for model in task1.values():
        for case in model["details"]:
            if not case["result_correct"]:
                total_errors += 1
                error = case.get("error", "") or ""
                generated_sql = case.get("generated_sql", "") or ""

                if not case["syntax_correct"]:
                    error_types["语法错误"] += 1
                elif "no such table" in error or "no such column" in error:
                    error_types["表/列名错误"] += 1
                elif any(token in generated_sql for token in ["GROUP BY", "AVG", "COUNT", "SUM"]):
                    error_types["聚合函数错误"] += 1
                elif "JOIN" in generated_sql:
                    error_types["连接错误"] += 1
                elif "SELECT" in generated_sql and "FROM" in generated_sql and "(" in generated_sql:
                    error_types["子查询错误"] += 1
                else:
                    error_types["逻辑错误"] += 1

    fig, ax = plt.subplots(figsize=(10, 8))
    labels = list(error_types.keys())
    sizes = list(error_types.values())

    if sum(sizes) == 0:
        sizes = [1]
        labels = ["无错误"]

    ax.pie(sizes, labels=labels, autopct="%1.1f%%", startangle=90)
    ax.axis("equal")
    ax.set_title(f"错误类型分布（总错误数：{total_errors}）")

    plt.tight_layout()
    plt.savefig("error_analysis.png", dpi=300)
    print("错误分析图已保存为 error_analysis.png")

    print("\n错误类型统计:")
    if total_errors == 0:
        print("  无错误")
        return

    for error_type, count in error_types.items():
        percentage = count / total_errors * 100
        print(f"  {error_type}: {count} ({percentage:.1f}%)")


def main():
    task1, task2, task4 = load_results()
    plot_task_comparison(task1, task2, task4)
    plot_difficulty_analysis(task1)
    analyze_errors(task1)
    print("\n所有分析完成！")
    print("生成的文件:")
    print("  - task_comparison.png: 不同任务准确率对比")
    print("  - difficulty_analysis.png: 不同难度题目准确率分析")
    print("  - error_analysis.png: 错误类型分布")


if __name__ == "__main__":
    main()
