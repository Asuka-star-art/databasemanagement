import pandas as pd
from tqdm import tqdm

from task1_nql_to_sql import generate_sql
from utils import MODELS, call_model, execute_sql, get_db_schema, load_test_cases, save_results


def generate_result_direct(model_name, db_schema, nql):
    prompt = f"""你是一个数据库查询助手。

请根据数据库 Schema 和自然语言问题，直接给出最终查询结果。

数据库 Schema:
{db_schema}

自然语言问题:
{nql}

输出要求:
1. 只输出结果，不要解释，不要 SQL，不要 markdown
2. 如果结果为空，输出“无结果”
3. 尽量按表格形式输出

查询结果:"""
    return call_model(model_name, prompt)


def generate_result_via_sql(model_name, db_schema, nql, db_path):
    generated_sql, error = generate_sql(model_name, db_schema, nql)
    if error:
        return None, error

    result, exec_error = execute_sql(db_path, generated_sql)
    if exec_error:
        return None, exec_error

    result_df = pd.DataFrame(result)
    return result_df.to_string(index=False), None


def evaluate_task4():
    test_cases = load_test_cases()
    results = {}

    for model in MODELS:
        print(f"\n正在测评模型: {model}")
        model_results = []
        total = 0
        correct_direct = 0
        correct_via_sql = 0

        for db_name, cases in test_cases.items():
            db_path = f"databases/{db_name}.db"
            db_schema = get_db_schema(db_path)

            for case in tqdm(cases, desc=f"处理 {db_name} 数据库"):
                total += 1
                nql = case["nql"]
                expected_sql = case["sql"]
                difficulty = case["difficulty"]

                expected_result, _ = execute_sql(db_path, expected_sql)
                expected_table = pd.DataFrame(expected_result).to_string(index=False)

                direct_result, direct_error = generate_result_direct(model, db_schema, nql)
                via_sql_result, via_sql_error = generate_result_via_sql(model, db_schema, nql, db_path)

                direct_correct = direct_result is not None and direct_result.strip() == expected_table.strip()
                via_sql_correct = via_sql_result is not None and via_sql_result.strip() == expected_table.strip()

                if direct_correct:
                    correct_direct += 1
                if via_sql_correct:
                    correct_via_sql += 1

                model_results.append(
                    {
                        "nql": nql,
                        "expected_table": expected_table,
                        "direct_result": direct_result,
                        "direct_error": direct_error,
                        "direct_correct": direct_correct,
                        "via_sql_result": via_sql_result,
                        "via_sql_error": via_sql_error,
                        "via_sql_correct": via_sql_correct,
                        "difficulty": difficulty,
                    }
                )

        accuracy = {
            "total": total,
            "direct_accuracy": correct_direct / total,
            "via_sql_accuracy": correct_via_sql / total,
        }
        results[model] = {"accuracy": accuracy, "details": model_results}

        print(f"模型 {model} 测评完成:")
        print(f"  直接生成结果准确率: {accuracy['direct_accuracy']:.2%}")
        print(f"  通过SQL生成结果准确率: {accuracy['via_sql_accuracy']:.2%}")

    save_results(results, "task4_results.json")
    return results


if __name__ == "__main__":
    evaluate_task4()
