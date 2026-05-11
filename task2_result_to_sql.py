import pandas as pd
from tqdm import tqdm

from utils import (
    MODELS,
    call_model,
    clean_model_output,
    execute_sql,
    get_db_schema,
    load_test_cases,
    repair_sql,
    result_to_table,
    save_results,
)


def generate_sql_from_result(model_name, db_schema, result_table):
    prompt = f"""你是一个专业的 SQLite SQL 反向生成助手。

请根据数据库 Schema 和查询结果表格，反推出一条能够生成该结果的 SQLite SQL。

数据库 Schema:
{db_schema}

查询结果表格:
{result_table}

输出要求:
1. 只输出 SQL 语句本身，不要解释，不要 markdown，不要代码块
2. 严格使用 Schema 中存在的表名和列名
3. 必须符合 SQLite 语法
4. SQL 执行后的结果必须与给定结果一致

SQL:"""
    raw_output, error = call_model(model_name, prompt)
    if error:
        return None, error
    return clean_model_output(raw_output), None


def evaluate_task2():
    test_cases = load_test_cases()
    results = {}

    for model in MODELS:
        print(f"\n正在测评模型: {model}")
        model_results = []
        total = 0
        correct_syntax = 0
        correct_execution = 0
        correct_result = 0
        first_failure_logged = False

        for db_name, cases in test_cases.items():
            db_path = f"databases/{db_name}.db"
            db_schema = get_db_schema(db_path)

            for case in tqdm(cases, desc=f"处理 {db_name} 数据库"):
                total += 1
                expected_sql = case["sql"]
                difficulty = case["difficulty"]

                expected_result, _ = execute_sql(db_path, expected_sql)
                result_table = result_to_table(expected_result)

                generated_sql, error = generate_sql_from_result(model, db_schema, result_table)

                if error:
                    if not first_failure_logged:
                        print(f"\n[{model}] 首个调用失败样例")
                        print(f"Expected SQL: {expected_sql}")
                        print(f"Result Table:\n{result_table}")
                        print(f"Error: {error}")
                        first_failure_logged = True
                    model_results.append(
                        {
                            "result_table": result_table,
                            "expected_sql": expected_sql,
                            "generated_sql": None,
                            "error": error,
                            "syntax_correct": False,
                            "execution_correct": False,
                            "result_correct": False,
                            "difficulty": difficulty,
                        }
                    )
                    continue

                _, syntax_error = execute_sql(db_path, f"EXPLAIN {generated_sql}")
                syntax_correct = syntax_error is None

                if not syntax_correct:
                    task_input = f"根据这个结果表反推 SQL:\n{result_table}"
                    repaired_sql, repair_error = repair_sql(model, db_schema, task_input, generated_sql, syntax_error)
                    if repaired_sql and not repair_error:
                        generated_sql = repaired_sql
                        _, syntax_error = execute_sql(db_path, f"EXPLAIN {generated_sql}")
                        syntax_correct = syntax_error is None

                if not syntax_correct:
                    if not first_failure_logged:
                        print(f"\n[{model}] 首个语法失败样例")
                        print(f"Generated SQL: {generated_sql}")
                        print(f"Error: {syntax_error}")
                        first_failure_logged = True
                    model_results.append(
                        {
                            "result_table": result_table,
                            "expected_sql": expected_sql,
                            "generated_sql": generated_sql,
                            "error": syntax_error,
                            "syntax_correct": False,
                            "execution_correct": False,
                            "result_correct": False,
                            "difficulty": difficulty,
                        }
                    )
                    continue

                correct_syntax += 1
                generated_result, exec_error = execute_sql(db_path, generated_sql)

                if exec_error:
                    task_input = f"根据这个结果表反推 SQL:\n{result_table}"
                    repaired_sql, repair_error = repair_sql(model, db_schema, task_input, generated_sql, exec_error)
                    if repaired_sql and not repair_error:
                        generated_sql = repaired_sql
                        generated_result, exec_error = execute_sql(db_path, generated_sql)

                if exec_error:
                    if not first_failure_logged:
                        print(f"\n[{model}] 首个执行失败样例")
                        print(f"Generated SQL: {generated_sql}")
                        print(f"Error: {exec_error}")
                        first_failure_logged = True
                    model_results.append(
                        {
                            "result_table": result_table,
                            "expected_sql": expected_sql,
                            "generated_sql": generated_sql,
                            "error": exec_error,
                            "syntax_correct": True,
                            "execution_correct": False,
                            "result_correct": False,
                            "difficulty": difficulty,
                        }
                    )
                    continue

                correct_execution += 1
                result_correct = sorted(generated_result, key=lambda x: str(x)) == sorted(
                    expected_result, key=lambda x: str(x)
                )

                if result_correct:
                    correct_result += 1

                model_results.append(
                    {
                        "result_table": result_table,
                        "expected_sql": expected_sql,
                        "generated_sql": generated_sql,
                        "generated_result": generated_result,
                        "expected_result": expected_result,
                        "syntax_correct": True,
                        "execution_correct": True,
                        "result_correct": result_correct,
                        "difficulty": difficulty,
                    }
                )

        accuracy = {
            "total": total,
            "syntax_accuracy": correct_syntax / total,
            "execution_accuracy": correct_execution / total,
            "result_accuracy": correct_result / total,
        }
        results[model] = {"accuracy": accuracy, "details": model_results}

        print(f"模型 {model} 测评完成:")
        print(f"  语法准确率: {accuracy['syntax_accuracy']:.2%}")
        print(f"  执行准确率: {accuracy['execution_accuracy']:.2%}")
        print(f"  结果准确率: {accuracy['result_accuracy']:.2%}")

    save_results(results, "task2_results.json")
    return results


if __name__ == "__main__":
    evaluate_task2()
