# -*- coding: utf-8 -*-
"""
数据预处理脚本 —— 加载原始数据并生成 session 级和用户级聚合表。
将处理结果保存为 parquet 文件供后续分析脚本使用。
"""

import json
import ast
import re
import pickle
from pathlib import Path

import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).parent.parent
SESSION_DATA_PATH = DATA_DIR / "session_data.xlsx"
RAW_DATA_PATH = DATA_DIR / "原始表2026-04.xlsx"
OUTPUT_DIR = DATA_DIR / "processed_data"
OUTPUT_DIR.mkdir(exist_ok=True)

print("=" * 60)
print("数据预处理")
print("=" * 60)

# ============================================================
# 1. 加载数据
# ============================================================
print("[1/6] 加载 Excel 文件...")
df = pd.read_excel(SESSION_DATA_PATH)
raw_df = pd.read_excel(RAW_DATA_PATH)
raw_user_count = raw_df["user_id"].nunique()
print(f"  清洗后: {len(df)} 条交互, {df['short_uid'].nunique()} 用户, {df['session_id'].nunique()} session")
print(f"  原始: {len(raw_df)} 条交互, {raw_user_count} 用户")

# ============================================================
# 2. 解析图片数量
# ============================================================
print("[2/6] 解析上传图片数量...")


def count_images(path):
    if pd.isna(path):
        return 0
    path_str = str(path)
    if path_str.startswith("[") and path_str.endswith("]"):
        try:
            items = ast.literal_eval(path_str)
            return len(items)
        except (ValueError, SyntaxError):
            return max(1, path_str.count(",") + 1)
    return 1 if path_str.strip() else 0


df["image_count"] = df["uploaded_image_local_path"].apply(count_images)

# ============================================================
# 3. 解析 generation_params
# ============================================================
print("[3/6] 解析 generation_params JSON...")


def parse_generation_params(gp):
    if pd.isna(gp):
        return {"img_url_count": 0, "aspect_ratio": "", "image_size": "", "model": ""}
    try:
        data = json.loads(gp)
        img_urls = data.get("img_url", data.get("contents", []))
        if isinstance(img_urls, list):
            img_url_count = len(img_urls)
        else:
            img_url_count = 1 if img_urls else 0
        return {
            "img_url_count": img_url_count,
            "aspect_ratio": data.get("aspectRatio", data.get("size", "")),
            "image_size": data.get("imageSize", data.get("image_size", "")),
            "model": data.get("model", ""),
        }
    except (json.JSONDecodeError, TypeError):
        return {"img_url_count": 0, "aspect_ratio": "", "image_size": "", "model": ""}


params_df = df["generation_params"].apply(parse_generation_params).apply(pd.Series)
for col in params_df.columns:
    df[f"gp_{col}"] = params_df[col]

# ============================================================
# 4. 时间与文本特征
# ============================================================
print("[4/6] 计算时间和文本特征...")
# 中英文混合计数：汉字按字计，英文按单词计，数字按一个词计
def count_mixed_length(text):
    if pd.isna(text) or not isinstance(text, str) or not text.strip():
        return 0
    # 统计 CJK 统一汉字
    cjk_chars = len(re.findall(r'[一-鿿㐀-䶿]', text))
    # 去掉 CJK 字符后，匹配英文单词/数字
    residual = re.sub(r'[一-鿿㐀-䶿]', ' ', text)
    word_count = len(re.findall(r'[a-zA-Z0-9]+', residual))
    return cjk_chars + word_count

df["prompt_len"] = df["prompt_text"].apply(count_mixed_length)
df["timestamp_dt"] = pd.to_datetime(df["timestamp"])
df["hour"] = df["timestamp_dt"].dt.hour
df["weekday"] = df["timestamp_dt"].dt.dayofweek
df["date"] = df["timestamp_dt"].dt.date
df["is_weekend"] = df["weekday"] >= 5

# Prompt 长度分箱（固定阈值语义分档，5 档与 Session 分类对齐）
prompt_bins = [-1, 20, 60, 150, 400, float("inf")]
prompt_labels = ["极短 (≤20字)", "短 (21-60字)", "中 (61-150字)", "长 (151-400字)", "极长 (401+字)"]
df["prompt_len_bin"] = pd.cut(df["prompt_len"], bins=prompt_bins, labels=prompt_labels, right=True)

# ============================================================
# 5. Session 级聚合
# ============================================================
print("[5/6] 构建 Session 级聚合表...")
session_list = []
for sid, grp in df.groupby("session_id"):
    grp_sorted = grp.sort_values("timestamp_dt")
    start_time = grp_sorted["timestamp_dt"].min()
    end_time = grp_sorted["timestamp_dt"].max()
    duration_sec = (end_time - start_time).total_seconds()
    session_list.append({
        "session_id": sid,
        "user_id": grp["user_id"].iloc[0],
        "short_uid": grp["short_uid"].iloc[0],
        "round_count": int(grp["round_index_in_session"].max()),
        "total_prompt_len": int(grp["prompt_len"].sum()),
        "avg_prompt_len": float(grp["prompt_len"].mean()),
        "total_images": int(grp["image_count"].sum()),
        "avg_images": float(grp["image_count"].mean()),
        "start_time": start_time,
        "end_time": end_time,
        "duration_hours": duration_sec / 3600.0,
        "success_rate": float(grp["success"].mean()),
        "split_reason": grp["session_split_reason"].iloc[0],
        "data_from": grp["data_from"].iloc[0],
    })
sessions_df = pd.DataFrame(session_list)

# Session 轮次分箱（固定阈值语义分档）
round_bins = [0, 5, 15, 30, 60, 200]
round_labels = ["极短 (1-5轮)", "短 (6-15轮)", "中 (16-30轮)", "长 (31-60轮)", "超长 (61+轮)"]
sessions_df["round_bin"] = pd.cut(sessions_df["round_count"], bins=round_bins, labels=round_labels, right=True)

# ============================================================
# 6. 用户级聚合
# ============================================================
print("[6/6] 构建用户级聚合表...")
user_list = []
for uid, grp in df.groupby("short_uid"):
    user_list.append({
        "short_uid": uid,
        "user_id": grp["user_id"].iloc[0],
        "session_count": grp["session_id"].nunique(),
        "total_interactions": len(grp),
        "avg_rounds_per_session": float(grp["session_round_count"].mean()),
        "avg_prompt_len": float(grp["prompt_len"].mean()),
        "total_images": int(grp["image_count"].sum()),
        "avg_images_per_round": float(grp["image_count"].mean()),
        "success_rate": float(grp["success"].mean()),
        "first_seen": grp["timestamp_dt"].min(),
        "last_seen": grp["timestamp_dt"].max(),
    })
users_df = pd.DataFrame(user_list)

# ============================================================
# 保存
# ============================================================
print("\n保存预处理结果...")
# 只保留分析所需的核心列，减小文件体积
core_columns = [
    "id", "session_id", "user_id", "short_uid", "timestamp", "timestamp_dt",
    "hour", "weekday", "date", "is_weekend",
    "prompt_text", "prompt_len", "prompt_len_bin",
    "image_count", "uploaded_image_local_path",
    "round_index_in_session", "session_round_count",
    "time_gap_seconds", "time_gap_from_previous_round",
    "prompt_similarity_to_previous",
    "is_new_session", "user_session_number",
    "session_split_reason", "success",
    "generation_time", "data_from",
    "gp_img_url_count", "gp_aspect_ratio", "gp_image_size", "gp_model",
]
df_core = df[core_columns].copy()
df_core.to_pickle(OUTPUT_DIR / "interactions.pkl")
sessions_df.to_pickle(OUTPUT_DIR / "sessions.pkl")
users_df.to_pickle(OUTPUT_DIR / "users.pkl")

# 保存共享变量
with open(OUTPUT_DIR / "shared.pkl", "wb") as f:
    pickle.dump({"raw_user_count": raw_user_count, "raw_interactions": len(raw_df)}, f)

print(f"\n预处理完成，数据已保存至: {OUTPUT_DIR}")
print(f"  interactions.pkl: {len(df_core)} 行 × {len(df_core.columns)} 列")
print(f"  sessions.pkl:     {len(sessions_df)} 行")
print(f"  users.pkl:        {len(users_df)} 行")
