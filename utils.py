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

    # Default to a currently documented free chat model.
    # Use SILICONFLOW_MODELS to override, for example:
    # SILICONFLOW_MODELS=Qwen/Qwen2.5-7B-Instruct,deepseek-ai/DeepSeek-V2.5
    return [
        "Qwen/Qwen2.5-7B-Instruct",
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


def execute_sql(db_path: str, sql: str):
    try:
        conn = sqlite3.connect(db_path)
        df = pd.read_sql_query(sql, conn)
        conn.close()
        return df.to_dict("records"), None
    except Exception as exc:
        return None, str(exc)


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


def load_test_cases():
    with open("test_cases.json", "r", encoding="utf-8") as f:
        return json.load(f)


def save_results(results, filename: str) -> None:
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
