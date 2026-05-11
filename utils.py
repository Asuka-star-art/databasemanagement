import json
import os
import re
import sqlite3
import time

import pandas as pd
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    api_key=os.getenv("SILICONFLOW_API_KEY"),
    base_url=os.getenv("SILICONFLOW_BASE_URL", "https://api.siliconflow.cn/v1"),
)


def load_models():
    env_models = os.getenv("SILICONFLOW_MODELS", "").strip()
    if env_models:
        return [model.strip() for model in env_models.split(",") if model.strip()]

    # 速度优先、厂商分散的默认对比名单。
    # 这里直接混入少量付费模型，方便一次性横评。
    return [
        "Qwen/Qwen3-8B",                              # 阿里，免费，通常较快
        "THUDM/GLM-4-9B-Chat",                       # 智谱，免费
        "internlm/InternLM2_5-7B-Chat",              # 书生，免费
        "deepseek-ai/DeepSeek-R1-Distill-Qwen-7B",   # DeepSeek，免费
        "deepseek-ai/DeepSeek-V3",                   # DeepSeek，付费强基线
        "moonshotai/Kimi-K2.5",                      # 月之暗面，付费
    ]


MODELS = load_models()


def get_db_schema(db_path: str) -> str:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;")
    tables = cursor.fetchall()

    schema_parts = []
    for table in tables:
        table_name = table[0]
        cursor.execute(f"PRAGMA table_info({table_name});")
        columns = cursor.fetchall()

        lines = [f"表名: {table_name}", "列名 | 数据类型 | 是否主键", "------------------------"]
        for col in columns:
            col_name = col[1]
            col_type = col[2]
            is_pk = "是" if col[5] == 1 else "否"
            lines.append(f"{col_name} | {col_type} | {is_pk}")
        schema_parts.append("\n".join(lines))

    conn.close()
    return "\n\n".join(schema_parts)


def make_unique_columns(columns):
    seen = {}
    unique_columns = []
    for column in columns:
        count = seen.get(column, 0)
        if count == 0:
            unique_columns.append(column)
        else:
            unique_columns.append(f"{column}_{count}")
        seen[column] = count + 1
    return unique_columns


def execute_sql(db_path: str, sql: str):
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute(sql)
        rows = cursor.fetchall()
        columns = []
        if cursor.description:
            columns = make_unique_columns([item[0] for item in cursor.description])
        conn.close()
        return [dict(zip(columns, row)) for row in rows], None
    except Exception as exc:
        return None, str(exc)


def result_to_table(result):
    if result is None:
        return ""
    if not result:
        return "Empty result"
    return pd.DataFrame(result).to_string(index=False)


def clean_model_output(text: str) -> str:
    if text is None:
        return ""

    cleaned = text.strip()
    cleaned = cleaned.replace("\r\n", "\n")

    fence_match = re.search(r"```(?:sql)?\s*(.*?)```", cleaned, re.IGNORECASE | re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    cleaned = re.sub(r"^```(?:sql)?", "", cleaned, flags=re.IGNORECASE).strip()
    cleaned = re.sub(r"```$", "", cleaned).strip()

    lines = [line.strip() for line in cleaned.split("\n") if line.strip()]
    if not lines:
        return ""

    sql_keywords = (
        "SELECT",
        "WITH",
        "INSERT",
        "UPDATE",
        "DELETE",
        "EXPLAIN",
        "PRAGMA",
    )

    for idx, line in enumerate(lines):
        upper = line.upper()
        if upper.startswith(sql_keywords):
            return "\n".join(lines[idx:]).strip().rstrip(";") + ";"

    cleaned = "\n".join(lines).strip().rstrip(";")
    return cleaned + ";"


def call_model(model_name: str, prompt: str, temperature: float = 0.0, max_tokens: int = 1024):
    api_key = os.getenv("SILICONFLOW_API_KEY")
    if not api_key:
        return None, "Missing SILICONFLOW_API_KEY in .env"

    max_retries = 3
    retry_delay = 2

    for attempt in range(max_retries):
        try:
            response = client.chat.completions.create(
                model=model_name,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
                max_tokens=max_tokens,
                stream=False,
            )
            content = response.choices[0].message.content
            return (content or "").strip(), None
        except Exception as exc:
            if attempt < max_retries - 1:
                time.sleep(retry_delay)
                retry_delay *= 2
            else:
                return None, str(exc)


def repair_sql(model_name: str, db_schema: str, task_input: str, bad_sql: str, error: str):
    prompt = f"""你是一个 SQLite SQL 修复助手。

一条根据任务生成的 SQL 执行失败了。请根据数据库 Schema、任务描述和数据库报错，输出一条修复后的 SQLite SQL。

数据库 Schema:
{db_schema}

任务描述:
{task_input}

错误 SQL:
{bad_sql}

数据库报错:
{error}

输出要求:
1. 只输出 SQL，不要解释，不要 markdown
2. 只能使用 Schema 中存在的表名和列名
3. 去掉无意义 JOIN、乱码标识符、重复逗号、虚构列名
4. 若简单查询即可完成，不要引入子查询或复杂 JOIN

SQL:"""
    raw_output, repair_error = call_model(model_name, prompt)
    if repair_error:
        return None, repair_error
    return clean_model_output(raw_output), None


def load_test_cases():
    with open("test_cases.json", "r", encoding="utf-8") as f:
        return json.load(f)


def save_results(results, filename: str) -> None:
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
