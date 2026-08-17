# -*- coding: utf-8 -*-
"""第3.2 节：Session 聚类画像（K-Means）"""

from pathlib import Path
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans

DATA_DIR = Path(__file__).parent.parent
OUTPUT_DIR = DATA_DIR / "sections"
OUTPUT_DIR.mkdir(exist_ok=True)

FF = "Microsoft YaHei, SimHei, PingFang SC, sans-serif"
FS_T = 18; FS_A = 13; FS_K = 11


def layout(fig, title, xl="", yl="", h=500):
    fig.update_layout(
        title=dict(text=title, font=dict(size=FS_T, family=FF)),
        xaxis_title=dict(text=xl, font=dict(size=FS_A, family=FF)),
        yaxis_title=dict(text=yl, font=dict(size=FS_A, family=FF)),
        font=dict(family=FF, size=FS_K), template="plotly_white",
        height=h, margin=dict(l=80, r=40, t=80, b=60),
    )
    return fig


def chart_note(text):
    return f'<div class="chart-note"><p><strong>数据处理：</strong>{text}</p></div>'


print("正在生成第 3.2 节：Session 聚类画像...")

# ============================================================
# 读取数据
# ============================================================
df = pd.read_excel(DATA_DIR / "全量数据_ABCD_全类全量复核订正版_人工抽检订正合并版.xlsx")


def split_tags(raw):
    if pd.isna(raw):
        return []
    return [t.strip() for t in str(raw).split(",") if t.strip()]


def get_a_level1(tag):
    if tag.startswith("A1"): return "A1"
    elif tag.startswith("A2"): return "A2"
    elif tag.startswith("A3"): return "A3"
    return None


def get_b_level1(tag):
    if tag.startswith("B1"): return "B1"
    elif tag.startswith("B2"): return "B2"
    elif tag.startswith("B3"): return "B3"
    elif tag.upper() == "B4": return "B4"
    return None


# ============================================================
# 构建 Session 特征矩阵
# ============================================================
import ast
import re


def count_images(path):
    if pd.isna(path): return 0
    path_str = str(path)
    if path_str.startswith("[") and path_str.endswith("]"):
        try: return len(ast.literal_eval(path_str))
        except: return max(1, path_str.count(",") + 1)
    return 1 if path_str.strip() else 0


def count_mixed_length(text):
    if pd.isna(text) or not isinstance(text, str) or not text.strip(): return 0
    cjk = len(re.findall(r'[一-鿿㐀-䶿]', text))
    residual = re.sub(r'[一-鿿㐀-䶿]', ' ', text)
    return cjk + len(re.findall(r'[a-zA-Z0-9]+', residual))


df["image_count"] = df["uploaded_image_local_path"].apply(count_images)
df["prompt_len"] = df["prompt_text"].apply(count_mixed_length)

# Session级特征
sess_features = df.groupby("session_id").agg(
    round_count=("original_row_index", "count"),
    avg_prompt_len=("prompt_len", "mean"),
    avg_images=("image_count", "mean"),
    avg_sim=("prompt_similarity_to_previous", "mean"),
    avg_gen_time=("generation_time", "mean"),
).reset_index()

# A标签渗透率（一级）
for l1 in ["A1", "A2", "A3"]:
    sess_features[f"has_{l1}"] = df.groupby("session_id")["任务阶段A"].apply(
        lambda s: any(get_a_level1(t) == l1 for raw in s.dropna() for t in split_tags(raw))
    ).astype(int).values

# B标签渗透率（一级）
for l1 in ["B1", "B2", "B3", "B4"]:
    sess_features[f"has_{l1}"] = df.groupby("session_id")["干预通道B"].apply(
        lambda s: any(get_b_level1(t) == l1 for raw in s.dropna() for t in split_tags(raw))
    ).astype(int).values

# 特征列
feature_cols = ["round_count", "avg_prompt_len", "avg_images", "avg_sim", "avg_gen_time",
                "has_A1", "has_A2", "has_A3", "has_B1", "has_B2", "has_B3", "has_B4"]

X = sess_features[feature_cols].fillna(0).values
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

# ============================================================
# K-Means 聚类（K=4）
# ============================================================
K = 4
kmeans = KMeans(n_clusters=K, random_state=42, n_init=10)
sess_features["cluster"] = kmeans.fit_predict(X_scaled)

charts = []

# ============================================================
# 3.2.1 聚类分布
# ============================================================
cluster_counts = sess_features["cluster"].value_counts().sort_index()
cluster_pcts = cluster_counts / cluster_counts.sum() * 100

charts.append('''<div class="analysis-text">
    <h3>3.2.1 Session 聚类分布</h3>
    <p>将每个 Session 的行为特征（轮次数、Prompt长度、图片数、相似度、生成耗时、A/B标签渗透率）向量化后，使用 K-Means 聚类为 4 种典型使用模式。</p>
</div>''')

fig = go.Figure(go.Bar(
    x=[f"类型 {i}" for i in range(K)],
    y=cluster_counts.values,
    text=[f"{v}<br>({p:.1f}%)" for v, p in zip(cluster_counts.values, cluster_pcts.values)],
    textposition="outside",
    marker_color=["#3B82F6", "#10B981", "#F59E0B", "#EF4444"],
))
layout(fig, "Session 聚类分布", xl="聚类类型", yl="Session数", h=380)
charts.append(fig.to_html(full_html=False, include_plotlyjs=False))

# ============================================================
# 3.2.2 各聚类特征对比（雷达图/表格）
# ============================================================
charts.append('''<div class="analysis-text">
    <h3>3.2.2 各聚类特征画像</h3>
    <p>各类型 Session 在关键维度上的特征对比。</p>
</div>''')

# 特征均值表
cluster_profiles = sess_features.groupby("cluster")[feature_cols].mean()

# 构建表格
display_cols = {
    "round_count": "平均轮次",
    "avg_prompt_len": "平均Prompt长度",
    "avg_images": "平均图片数",
    "avg_sim": "平均相邻相似度",
    "avg_gen_time": "平均生成耗时(s)",
    "has_A1": "A1渗透率",
    "has_A2": "A2渗透率",
    "has_A3": "A3渗透率",
    "has_B1": "B1渗透率",
    "has_B2": "B2渗透率",
    "has_B3": "B3渗透率",
    "has_B4": "B4渗透率",
}

header = "<tr><th>特征</th>" + "".join(f"<th>类型 {i}</th>" for i in range(K)) + "</tr>"
rows = ""
for col, label in display_cols.items():
    vals = cluster_profiles[col].values
    if col.startswith("has_"):
        cells = "".join(f"<td>{v*100:.0f}%</td>" for v in vals)
    elif col == "avg_sim":
        cells = "".join(f"<td>{v:.3f}</td>" for v in vals)
    else:
        cells = "".join(f"<td>{v:.1f}</td>" for v in vals)
    rows += f"<tr><td><strong>{label}</strong></td>{cells}</tr>\n"

charts.append(f'''<table class="overview-table">
    <thead>{header}</thead>
    <tbody>{rows}</tbody>
</table>''')

# 雷达图
radar_cols = ["round_count", "avg_prompt_len", "avg_images", "avg_sim", "has_B2", "has_B4"]
radar_labels = ["轮次", "Prompt长", "图片数", "相似度", "B2风格参考", "B4局部重绘"]

# 归一化到0-1
radar_data = cluster_profiles[radar_cols].values
radar_min = radar_data.min(axis=0)
radar_max = radar_data.max(axis=0)
radar_range = radar_max - radar_min
radar_range[radar_range == 0] = 1
radar_norm = (radar_data - radar_min) / radar_range

colors_radar = ["#3B82F6", "#10B981", "#F59E0B", "#EF4444"]
fig = go.Figure()
for i in range(K):
    fig.add_trace(go.Scatterpolar(
        r=list(radar_norm[i]) + [radar_norm[i][0]],
        theta=radar_labels + [radar_labels[0]],
        fill="toself",
        name=f"类型 {i}",
        line_color=colors_radar[i],
        opacity=0.6,
    ))
fig.update_layout(
    title=dict(text="各聚类类型特征雷达图（归一化）", font=dict(size=FS_T, family=FF)),
    font=dict(family=FF, size=FS_K),
    height=450,
    polar=dict(radialaxis=dict(visible=True, range=[0, 1])),
)
charts.append(fig.to_html(full_html=False, include_plotlyjs=False))

# ============================================================
# 3.2.3 聚类命名与解读
# ============================================================
# 自动命名：根据特征特点
cluster_names = {}
profiles_dict = cluster_profiles.to_dict(orient="index")
for i in range(K):
    p = profiles_dict[i]
    if p["round_count"] > 20 and p["avg_sim"] > 0.6:
        cluster_names[i] = "深度打磨型"
    elif p["round_count"] <= 5 and p["avg_prompt_len"] > 60:
        cluster_names[i] = "精准指令型"
    elif p["has_B2"] > 0.5 or p["has_B3"] > 0.5:
        cluster_names[i] = "参考驱动型"
    elif p["round_count"] <= 5:
        cluster_names[i] = "快速出图型"
    elif p["avg_sim"] > 0.55:
        cluster_names[i] = "反复微调型"
    elif p["has_B4"] > 0.5:
        cluster_names[i] = "局部精修型"
    else:
        cluster_names[i] = "综合探索型"

# 确保不重名
used_names = set()
for i in range(K):
    if cluster_names[i] in used_names:
        cluster_names[i] = f"混合模式{i}"
    used_names.add(cluster_names[i])

name_rows = ""
for i in range(K):
    p = profiles_dict[i]
    cnt = int(cluster_counts.get(i, 0))
    pct = cnt / cluster_counts.sum() * 100
    name_rows += f"<tr><td><strong>类型 {i}</strong></td><td><strong>{cluster_names[i]}</strong></td><td>{cnt} ({pct:.0f}%)</td><td>均{p['round_count']:.0f}轮, 相似度{p['avg_sim']:.2f}, Prompt均{p['avg_prompt_len']:.0f}字</td></tr>\n"

charts.append(f'''<div class="analysis-text">
    <h3>3.2.3 聚类命名与解读</h3>
</div>
<table class="overview-table">
    <thead><tr><th>编号</th><th>命名</th><th>数量</th><th>核心特征</th></tr></thead>
    <tbody>{name_rows}</tbody>
</table>''')

# 为每种可能的聚类命名准备对应的解读文字
cluster_descriptions = {
    "快速出图型": '轮次少、相似度低——用户发一两条明确指令即获得满意结果，代表 AI 生图"一击即中"的理想场景。',
    "深度打磨型": '轮次多、相似度高——用户在同一方向上反复微调，Session 拉长但意图不变，反映对细节的高要求和 AI 精度的不足。',
    "参考驱动型": '图片数高、B2/B3 渗透率高——用户通过上传参考图来引导生成，是设计师"找灵感→AI落地"的典型模式。',
    "综合探索型": '各维度均衡、无明显偏向——用户在一个 Session 中尝试多种操作，可能处于"不确定AI能做什么"的探索阶段。',
    "精准指令型": '轮次少但 Prompt 较长——用户通过详细的文字描述精确传达需求，一次性给出充分信息以减少迭代。',
    "反复微调型": '相似度高、轮次中等——用户在相近方向上持续调整细节参数，体现对生成结果的精细打磨。',
    "局部精修型": 'B4 渗透率高——用户频繁使用局部编辑功能，对生成结果进行针对性的区域修改。',
    "混合模式0": '综合运用多种操作方式，无单一突出特征。',
    "混合模式1": '综合运用多种操作方式，无单一突出特征。',
    "混合模式2": '综合运用多种操作方式，无单一突出特征。',
    "混合模式3": '综合运用多种操作方式，无单一突出特征。',
}

# 根据实际命名结果动态生成解读列表
interpret_items = ""
for i in range(K):
    name = cluster_names[i]
    desc = cluster_descriptions.get(name, "该类型用户呈现出独特的使用模式组合。")
    interpret_items += f'        <li><strong>{name}</strong>：{desc}</li>\n'

charts.append(f'''<div class="analysis-text">
    <p><strong>解读：</strong></p>
    <ul>
{interpret_items}    </ul>
</div>''')
charts.append(chart_note("聚类特征：轮次数、平均Prompt长度（混合字数）、平均图片数、相邻Prompt相似度均值、生成耗时、A1-A3/B1-B4渗透率共12维。使用StandardScaler标准化后K-Means(K=4)聚类。"))

# ============================================================
# 组装
# ============================================================
summary_html = f"""
<div class="section-summary">
    <div class="summary-insight">
        <p><strong>核心发现：</strong>411 个 Session 聚为 4 种典型使用模式——{', '.join(f'{cluster_names[i]}({int(cluster_counts.get(i,0))}个)' for i in range(K))}。不同模式反映了用户在"效率"与"精度"之间的不同取舍策略。</p>
    </div>
    <div class="summary-metrics">
        <div class="summary-metric">
            <div class="metric-value">{K}</div>
            <div class="metric-label">聚类数</div>
        </div>
        <div class="summary-metric">
            <div class="metric-value">12</div>
            <div class="metric-label">特征维度</div>
        </div>
    </div>
</div>"""

html_content = f'<section id="sec17">\n<h2>3.2 Session 聚类画像</h2>\n{summary_html}\n' + "\n".join(charts) + '\n</section>'
(OUTPUT_DIR / "sec_17_clustering.html").write_text(html_content, encoding="utf-8")
print("  第 3.2 节已保存 → sections/sec_17_clustering.html")
