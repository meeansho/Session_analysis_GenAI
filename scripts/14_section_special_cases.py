# -*- coding: utf-8 -*-
"""第2.6 节（新）：特殊类别分析 —— 极端/特殊 Session 与 Prompt 的标签画像对比"""

from pathlib import Path
import re
import ast
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

DATA_DIR = Path(__file__).parent.parent
OUTPUT_DIR = DATA_DIR / "sections"
OUTPUT_DIR.mkdir(exist_ok=True)

FF = "Microsoft YaHei, SimHei, PingFang SC, sans-serif"
FS_T = 18; FS_A = 13; FS_K = 11; FS_N = 12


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


print("正在生成第 2.6 节：特殊类别分析...")

# ============================================================
# 读取数据
# ============================================================
df = pd.read_excel(DATA_DIR / "全量数据_ABCD_全类全量复核订正版_人工抽检订正合并版.xlsx")

# 计算辅助列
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


def count_mixed_length(text):
    if pd.isna(text) or not isinstance(text, str) or not text.strip():
        return 0
    cjk_chars = len(re.findall(r'[一-鿿㐀-䶿]', text))
    residual = re.sub(r'[一-鿿㐀-䶿]', ' ', text)
    word_count = len(re.findall(r'[a-zA-Z0-9]+', residual))
    return cjk_chars + word_count


df["image_count"] = df["uploaded_image_local_path"].apply(count_images)
df["prompt_len"] = df["prompt_text"].apply(count_mixed_length)

# Session 级聚合
sess_agg = df.groupby("session_id").agg(
    round_count=("original_row_index", "count"),
    short_uid=("short_uid", "first"),
).reset_index()

# 标签展开工具函数
def split_tags(raw):
    if pd.isna(raw):
        return []
    return [t.strip() for t in str(raw).split(",") if t.strip()]


def get_tag_profile(subset, total_n, tag_col, prefix_filter=None):
    """计算subset中各标签的出现率（Prompt级）"""
    tags = subset[tag_col].apply(split_tags).explode()
    if prefix_filter:
        tags = tags[tags.str.match(prefix_filter)]
    tag_counts = tags.value_counts()
    return tag_counts


# 定义特殊类别
# 1. 极短Session (1-2轮)
short_sessions = sess_agg[sess_agg["round_count"] <= 2]["session_id"]
# 2. 超长Session (30+轮)
long_sessions = sess_agg[sess_agg["round_count"] >= 30]["session_id"]
# 3. 极短Prompt (<=20字)
short_prompts_mask = df["prompt_len"] <= 20
# 4. 极长Prompt (401+字) —— 与1.4.2的5类分箱"极长"类对齐
long_prompts_mask = df["prompt_len"] >= 401
# 5. 纯文本交互 (0图片)
no_img_mask = df["image_count"] == 0
# 6. 多图交互 (3+图片)
multi_img_mask = df["image_count"] >= 3

categories = {
    "极短Session (1-2轮)": df[df["session_id"].isin(short_sessions)],
    "超长Session (30+轮)": df[df["session_id"].isin(long_sessions)],
    "极短Prompt (≤20字)": df[short_prompts_mask],
    "极长Prompt (401+字)": df[long_prompts_mask],
    "纯文本交互 (0图)": df[no_img_mask],
    "多图交互 (3+图)": df[multi_img_mask],
}

total_prompts = len(df)
total_sessions_n = df["session_id"].nunique()

charts = []

# ============================================================
# 2.7.1 特殊类别概览
# ============================================================
charts.append('''<div class="analysis-text">
    <h3>2.7.1 特殊类别概览</h3>
    <p>将 Part 1 中发现的极端/特殊交互行为与 Part 2 的标签数据关联，分析不同行为模式下的标签分布差异。研究问题：<strong>极端使用行为是否对应特定的任务类型或干预方式？</strong></p>
</div>''')

# 概览表格
overview_rows = ""
for name, subset in categories.items():
    n_prompts = len(subset)
    n_sessions = subset["session_id"].nunique()
    pct_prompts = n_prompts / total_prompts * 100
    pct_sessions = n_sessions / total_sessions_n * 100
    overview_rows += f"<tr><td><strong>{name}</strong></td><td>{n_prompts:,}</td><td>{pct_prompts:.1f}%</td><td>{n_sessions}</td><td>{pct_sessions:.1f}%</td></tr>\n"

charts.append(f'''<table class="overview-table">
    <thead><tr><th>特殊类别</th><th>Prompt数</th><th>占比</th><th>Session数</th><th>Session占比</th></tr></thead>
    <tbody>{overview_rows}</tbody>
</table>''')

# ============================================================
# 2.7.2 A标签（任务阶段）在各特殊类别中的分布对比
# ============================================================
A_NAMES = {
    "A1_1": "A1_1 概念意象探索", "A1_2": "A1_2 初步方案转译",
    "A2_1": "A2_1 材质铺装替换", "A2_2": "A2_2 局部对象增删", "A2_3": "A2_3 形态空间调整",
    "A3_1": "A3_1 光影氛围", "A3_2": "A3_2 画质排版", "A3_3": "A3_3 标注信息",
    "A3_4": "A3_4 图纸渲染转换", "A3_5": "A3_5 配景要素修改",
}

# 计算全局基准和各类别的A标签分布
all_a_tags = df["任务阶段A"].apply(split_tags).explode()
all_a_formal = all_a_tags[all_a_tags.str.match(r"^A\d")]
baseline_a = all_a_formal.value_counts(normalize=True) * 100

charts.append('''<div class="analysis-text">
    <h3>2.7.2 任务阶段（A标签）分布对比</h3>
    <p>对比各特殊类别与全局基准的 A 标签分布差异，识别特定行为模式下的任务偏好。</p>
</div>''')

# 热力图：行=特殊类别+基准，列=A标签
a_tag_order = [k for k in baseline_a.index if k.startswith("A")]
cat_names = list(categories.keys())
heatmap_a = np.zeros((len(cat_names) + 1, len(a_tag_order)))

# 第一行为全局基准
for j, tag in enumerate(a_tag_order):
    heatmap_a[0, j] = baseline_a.get(tag, 0)

for i, (name, subset) in enumerate(categories.items()):
    sub_tags = subset["任务阶段A"].apply(split_tags).explode()
    sub_formal = sub_tags[sub_tags.str.match(r"^A\d")]
    if len(sub_formal) > 0:
        sub_pct = sub_formal.value_counts(normalize=True) * 100
        for j, tag in enumerate(a_tag_order):
            heatmap_a[i + 1, j] = sub_pct.get(tag, 0)

heatmap_a_rows = ["▶ 全局基准"] + cat_names
fig = go.Figure(go.Heatmap(
    z=heatmap_a,
    x=[A_NAMES.get(t, t) for t in a_tag_order],
    y=heatmap_a_rows,
    colorscale="YlOrRd",
    text=np.round(heatmap_a, 1),
    texttemplate="%{text}%",
    textfont=dict(size=10),
    hovertemplate="类别: %{y}<br>标签: %{x}<br>占比: %{z:.1f}%<extra></extra>",
))
fig.update_layout(
    title=dict(text="各特殊类别的 A 标签分布热力图（%）", font=dict(size=FS_T, family=FF)),
    font=dict(family=FF, size=FS_K),
    height=440, margin=dict(l=180, r=40, t=80, b=100),
    xaxis=dict(tickangle=-30, tickfont=dict(size=10)),
    yaxis=dict(tickfont=dict(size=11)),
)
charts.append(fig.to_html(full_html=False, include_plotlyjs=False))

# 找出显著偏差（每个类别只保留最大偏差的一条，不重复）
a_insights = []
for i, (name, subset) in enumerate(categories.items()):
    cat_diffs = []
    for j, tag in enumerate(a_tag_order):
        diff = heatmap_a[i + 1, j] - baseline_a.get(tag, 0)
        if abs(diff) > 5:
            cat_diffs.append((tag, diff))
    if cat_diffs:
        cat_diffs.sort(key=lambda x: abs(x[1]), reverse=True)
        # 取该类别偏差最大的标签
        top_tag, top_diff = cat_diffs[0]
        direction = "偏高" if top_diff > 0 else "偏低"
        a_insights.append((name, A_NAMES.get(top_tag, top_tag), top_diff, direction))

insight_items = ""
for name, tag, diff, direction in a_insights:
    insight_items += f"<li><strong>{name}</strong>：{tag} {direction}（{diff:+.1f}pp）</li>\n"

# 逐类别解读（基于实际数据动态生成）
a_interpret_items = []
for i, (name, subset) in enumerate(categories.items()):
    cat_diffs_all = []
    for j, tag in enumerate(a_tag_order):
        diff = heatmap_a[i + 1, j] - baseline_a.get(tag, 0)
        cat_diffs_all.append((tag, diff))
    cat_diffs_all.sort(key=lambda x: x[1], reverse=True)
    max_pos = cat_diffs_all[0] if cat_diffs_all[0][1] > 3 else None
    max_neg = cat_diffs_all[-1] if cat_diffs_all[-1][1] < -3 else None
    max_abs_diff = max(abs(cat_diffs_all[0][1]), abs(cat_diffs_all[-1][1]))
    
    if max_abs_diff < 3:
        a_interpret_items.append(f"<li><strong>{name}</strong>：各 A 标签偏差均较小，任务阶段分布与全局基准接近。</li>")
    else:
        parts = []
        if max_pos:
            parts.append(f"{A_NAMES.get(max_pos[0], max_pos[0])}偏高（{max_pos[1]:+.1f}pp）")
        if max_neg:
            parts.append(f"{A_NAMES.get(max_neg[0], max_neg[0])}偏低（{max_neg[1]:+.1f}pp）")
        a_interpret_items.append(f"<li><strong>{name}</strong>：{'，'.join(parts)}。</li>")

a_interpret = "<ol>\n" + "\n".join(f"    {item}" for item in a_interpret_items) + "\n</ol>"

charts.append(f'''<div class="analysis-text">
    <p><strong>（1）显著偏差（与全局基准差异 &gt; 5pp，每类取最大偏差项）：</strong></p>
    <ul>{insight_items}</ul>
    <p><strong>（2）解读：</strong></p>
    {a_interpret}
</div>''')

# ============================================================
# 2.7.3 B标签（干预通道）在各特殊类别中的分布对比
# ============================================================
B_NAMES = {
    "B1_1": "B1_1 无图语义", "B1_2": "B1_2 局部增删", "B1_3": "B1_3 风格氛围",
    "B1_4": "B1_4 材质色彩", "B1_5": "B1_5 视角空间", "B1_6": "B1_6 图幅比例",
    "B2_1": "B2_1 色彩参考", "B2_2": "B2_2 画风参考", "B2_3": "B2_3 元素融合",
    "B3_1": "B3_1 透视约束", "B3_2": "B3_2 轮廓约束", "B3_3": "B3_3 空间约束",
    "B4": "B4 局部重绘",
}

all_b_tags = df["干预通道B"].apply(split_tags).explode()
all_b_formal = all_b_tags[all_b_tags.str.match(r"^[Bb]\d")]
baseline_b = all_b_formal.value_counts(normalize=True) * 100

charts.append('''<div class="analysis-text">
    <h3>2.7.3 干预通道（B标签）分布对比</h3>
    <p>对比各特殊类别与全局基准的 B 标签分布差异。</p>
</div>''')

b_tag_order = [k for k in baseline_b.index if k[0].upper() == "B" and len(k) > 1]
heatmap_b = np.zeros((len(cat_names) + 1, len(b_tag_order)))

# 第一行为全局基准
for j, tag in enumerate(b_tag_order):
    heatmap_b[0, j] = baseline_b.get(tag, 0)

for i, (name, subset) in enumerate(categories.items()):
    sub_tags = subset["干预通道B"].apply(split_tags).explode()
    sub_formal = sub_tags[sub_tags.str.match(r"^[Bb]\d")]
    if len(sub_formal) > 0:
        sub_pct = sub_formal.value_counts(normalize=True) * 100
        for j, tag in enumerate(b_tag_order):
            heatmap_b[i + 1, j] = sub_pct.get(tag, 0)

heatmap_b_rows = ["▶ 全局基准"] + cat_names
fig = go.Figure(go.Heatmap(
    z=heatmap_b,
    x=[B_NAMES.get(t, t) for t in b_tag_order],
    y=heatmap_b_rows,
    colorscale="YlGnBu",
    text=np.round(heatmap_b, 1),
    texttemplate="%{text}%",
    textfont=dict(size=10),
    hovertemplate="类别: %{y}<br>标签: %{x}<br>占比: %{z:.1f}%<extra></extra>",
))
fig.update_layout(
    title=dict(text="各特殊类别的 B 标签分布热力图（%）", font=dict(size=FS_T, family=FF)),
    font=dict(family=FF, size=FS_K),
    height=440, margin=dict(l=180, r=40, t=80, b=100),
    xaxis=dict(tickangle=-30, tickfont=dict(size=10)),
    yaxis=dict(tickfont=dict(size=11)),
)
charts.append(fig.to_html(full_html=False, include_plotlyjs=False))

# B标签显著偏差（每类取最大偏差项，不重复）
b_insights = []
for i, (name, subset) in enumerate(categories.items()):
    cat_diffs = []
    for j, tag in enumerate(b_tag_order):
        diff = heatmap_b[i + 1, j] - baseline_b.get(tag, 0)
        if abs(diff) > 5:
            cat_diffs.append((tag, diff))
    if cat_diffs:
        cat_diffs.sort(key=lambda x: abs(x[1]), reverse=True)
        top_tag, top_diff = cat_diffs[0]
        direction = "偏高" if top_diff > 0 else "偏低"
        b_insights.append((name, B_NAMES.get(top_tag, top_tag), top_diff, direction))

b_insight_items = ""
for name, tag, diff, direction in b_insights:
    b_insight_items += f"<li><strong>{name}</strong>：{tag} {direction}（{diff:+.1f}pp）</li>\n"

# 逐类别解读（基于实际数据动态生成）
b_interpret_items = []
for i, (name, subset) in enumerate(categories.items()):
    cat_diffs_all = []
    for j, tag in enumerate(b_tag_order):
        diff = heatmap_b[i + 1, j] - baseline_b.get(tag, 0)
        cat_diffs_all.append((tag, diff))
    cat_diffs_all.sort(key=lambda x: x[1], reverse=True)
    max_pos = cat_diffs_all[0] if cat_diffs_all[0][1] > 3 else None
    max_neg = cat_diffs_all[-1] if cat_diffs_all[-1][1] < -3 else None
    max_abs_diff = max(abs(cat_diffs_all[0][1]), abs(cat_diffs_all[-1][1]))
    
    if max_abs_diff < 3:
        b_interpret_items.append(f"<li><strong>{name}</strong>：各 B 标签偏差均较小，干预方式分布与全局基准接近。</li>")
    else:
        parts = []
        if max_pos:
            parts.append(f"{B_NAMES.get(max_pos[0], max_pos[0])}偏高（{max_pos[1]:+.1f}pp）")
        if max_neg:
            parts.append(f"{B_NAMES.get(max_neg[0], max_neg[0])}偏低（{max_neg[1]:+.1f}pp）")
        b_interpret_items.append(f"<li><strong>{name}</strong>：{'，'.join(parts)}。</li>")

b_interpret = "<ol>\n" + "\n".join(f"    {item}" for item in b_interpret_items) + "\n</ol>"

charts.append(f'''<div class="analysis-text">
    <p><strong>（1）显著偏差（与全局基准差异 &gt; 5pp，每类取最大偏差项）：</strong></p>
    <ul>{b_insight_items}</ul>
    <p><strong>（2）解读：</strong></p>
    {b_interpret}
</div>''')

# ============================================================
# 2.7.4 C标签（设计领域）×特殊类别分布
# ============================================================
charts.append('''<div class="analysis-text">
    <h3>2.7.4 设计领域（C标签）×特殊类别分布</h3>
    <p>各特殊类别中 C1/C2/C3 的比例是否与全局不同？C 标签为 Session 级标签，统计时按 Session 去重（每个 Session 只计一次）。</p>
</div>''')

C_NAMES = {"C1": "C1 建筑设计", "C2": "C2 景观设计", "C3": "C3 规划设计"}
# C标签是Session级标签，必须按Session去重后统计
sess_c = df.groupby("session_id")["方案类型C"].first()
baseline_c = sess_c.value_counts(normalize=True) * 100

c_data = []
for name, subset in categories.items():
    # 对每个特殊类别，按session去重后统计C标签
    sub_sess_c = subset.groupby("session_id")["方案类型C"].first()
    c_pct = sub_sess_c.value_counts(normalize=True) * 100
    c_data.append([c_pct.get("C1", 0), c_pct.get("C2", 0), c_pct.get("C3", 0)])

c_data_arr = np.array(c_data)
# 在x轴首位加入全局基准
c_baseline_vals = [baseline_c.get("C1", 0), baseline_c.get("C2", 0), baseline_c.get("C3", 0)]
c_x_labels = ["▶ 全局基准"] + cat_names
c_data_with_baseline = np.vstack([[c_baseline_vals], c_data_arr])

fig = go.Figure()
colors_c = ["#3B82F6", "#10B981", "#F59E0B"]
for j, c_tag in enumerate(["C1", "C2", "C3"]):
    fig.add_trace(go.Bar(
        name=C_NAMES[c_tag],
        x=c_x_labels,
        y=c_data_with_baseline[:, j],
        marker_color=colors_c[j],
        text=[f"{v:.0f}%" for v in c_data_with_baseline[:, j]],
        textposition="inside",
    ))
fig.update_layout(barmode="stack")
layout(fig, "各特殊类别中设计领域（C标签）占比", xl="", yl="占比 (%)", h=440)
fig.update_layout(xaxis_tickangle=-20)
charts.append(fig.to_html(full_html=False, include_plotlyjs=False))

# C标签文字解读
# 计算各类别的C1占比差异
c1_baseline = baseline_c.get("C1", 0)
c_interpretation_items = []
for i, name in enumerate(cat_names):
    c1_val = c_data_arr[i, 0]
    diff_c1 = c1_val - c1_baseline
    if abs(diff_c1) > 8:
        direction = "偏高" if diff_c1 > 0 else "偏低"
        c_interpretation_items.append((name, c1_val, diff_c1, direction))

c_interp_html = ""
if c_interpretation_items:
    for name, val, diff, direction in c_interpretation_items:
        c_interp_html += f"<li><strong>{name}</strong>中 C1 建筑设计占比 {val:.0f}%（比全局{direction} {abs(diff):.0f}pp）</li>\n"

charts.append(f'''<div class="analysis-text">
    <p><strong>解读：</strong></p>
    <ul>
        {c_interp_html}
        <li>整体来看，各特殊类别的设计领域分布与全局基准差异不大（均以 C2 景观设计为主），说明<strong>极端行为模式并非由设计领域驱动</strong>——无论是建筑还是景观项目，都会出现超长/极短 Session、超长/极短 Prompt 等行为模式，这些极端行为更多取决于具体任务的复杂度和用户的交互策略，而非设计领域本身。</li>
        <li>纯文本交互和多图交互在 C1 建筑设计中的占比可能略有不同，因为建筑项目更依赖精确的结构图/线稿作为参考输入。</li>
    </ul>
</div>''')

# ============================================================
# 2.7.5 操作对象（D标签）×特殊类别分布
# ============================================================
D_NAMES_FULL = {
    "D1": "D1 建筑空间", "D2": "D2 景观设施", "D3": "D3 生态植被",
    "D4": "D4 水体与滨水", "D5": "D5 人物配景",
}

all_d_tags = df["操作对象D"].apply(split_tags).explode()
all_d_tags = all_d_tags.dropna()
all_d_formal = all_d_tags[all_d_tags.str.match(r"^D\d")]
baseline_d = all_d_formal.value_counts(normalize=True) * 100

charts.append('''<div class="analysis-text">
    <h3>2.7.5 操作对象（D标签）分布对比</h3>
    <p>对比各特殊类别与全局基准的 D 标签分布差异，揭示不同行为模式下操作对象的偏好。</p>
</div>''')

d_tag_order = [k for k in ["D1", "D2", "D3", "D4", "D5"] if k in baseline_d.index]
heatmap_d = np.zeros((len(cat_names) + 1, len(d_tag_order)))

# 第一行为全局基准
for j, tag in enumerate(d_tag_order):
    heatmap_d[0, j] = baseline_d.get(tag, 0)

for i, (name, subset) in enumerate(categories.items()):
    sub_tags = subset["操作对象D"].apply(split_tags).explode().dropna()
    sub_formal = sub_tags[sub_tags.str.match(r"^D\d")]
    if len(sub_formal) > 0:
        sub_pct = sub_formal.value_counts(normalize=True) * 100
        for j, tag in enumerate(d_tag_order):
            heatmap_d[i + 1, j] = sub_pct.get(tag, 0)

heatmap_d_rows = ["▶ 全局基准"] + cat_names
fig = go.Figure(go.Heatmap(
    z=heatmap_d,
    x=[D_NAMES_FULL.get(t, t) for t in d_tag_order],
    y=heatmap_d_rows,
    colorscale="Purples",
    text=np.round(heatmap_d, 1),
    texttemplate="%{text}%",
    textfont=dict(size=11),
    hovertemplate="类别: %{y}<br>标签: %{x}<br>占比: %{z:.1f}%<extra></extra>",
))
fig.update_layout(
    title=dict(text="各特殊类别的 D 标签分布热力图（%）", font=dict(size=FS_T, family=FF)),
    font=dict(family=FF, size=FS_K),
    height=420, margin=dict(l=180, r=40, t=80, b=80),
    xaxis=dict(tickfont=dict(size=11)),
    yaxis=dict(tickfont=dict(size=11)),
)
charts.append(fig.to_html(full_html=False, include_plotlyjs=False))

# D标签偏差
d_insights = []
for i, (name, subset) in enumerate(categories.items()):
    cat_diffs = []
    for j, tag in enumerate(d_tag_order):
        diff = heatmap_d[i + 1, j] - baseline_d.get(tag, 0)
        if abs(diff) > 5:
            cat_diffs.append((tag, diff))
    if cat_diffs:
        cat_diffs.sort(key=lambda x: abs(x[1]), reverse=True)
        top_tag, top_diff = cat_diffs[0]
        direction = "偏高" if top_diff > 0 else "偏低"
        d_insights.append((name, D_NAMES_FULL.get(top_tag, top_tag), top_diff, direction))

d_insight_items = ""
for name, tag, diff, direction in d_insights:
    d_insight_items += f"<li><strong>{name}</strong>：{tag} {direction}（{diff:+.1f}pp）</li>\n"

# 动态生成每种类别的D标签解读
d_interpret_items = []
for i, (name, subset) in enumerate(categories.items()):
    cat_diffs_all = []
    for j, tag in enumerate(d_tag_order):
        diff = heatmap_d[i + 1, j] - baseline_d.get(tag, 0)
        cat_diffs_all.append((tag, diff))
    # 找最大正偏差和最大负偏差
    cat_diffs_all.sort(key=lambda x: x[1], reverse=True)
    max_pos = cat_diffs_all[0] if cat_diffs_all[0][1] > 3 else None
    max_neg = cat_diffs_all[-1] if cat_diffs_all[-1][1] < -3 else None
    max_abs_diff = max(abs(cat_diffs_all[0][1]), abs(cat_diffs_all[-1][1]))
    
    if max_abs_diff < 5:
        d_interpret_items.append(f"<li><strong>{name}</strong>：各 D 标签偏差均 &lt; 5pp，操作对象分布与全局基准接近——该行为模式并不偏好某类特定操作对象。</li>")
    else:
        parts = []
        if max_pos:
            parts.append(f"{D_NAMES_FULL.get(max_pos[0], max_pos[0])}偏高（{max_pos[1]:+.1f}pp）")
        if max_neg:
            parts.append(f"{D_NAMES_FULL.get(max_neg[0], max_neg[0])}偏低（{max_neg[1]:+.1f}pp）")
        d_interpret_items.append(f"<li><strong>{name}</strong>：{'，'.join(parts)}。</li>")

d_interpret = "<ol>\n" + "\n".join(f"    {item}" for item in d_interpret_items) + "\n</ol>"

charts.append(f'''<div class="analysis-text">
    <p><strong>（1）显著偏差（与全局基准差异 &gt; 5pp，每类取最大偏差项）：</strong></p>
    <ul>{d_insight_items}</ul>
    <p><strong>（2）解读：</strong></p>
    {d_interpret}
</div>''')

# ============================================================
# 2.7.6 综合洞察
# ============================================================
# 计算各类别的平均置信度
conf_summary = []
for name, subset in categories.items():
    avg_conf = subset["置信度"].mean()
    conf_summary.append((name, avg_conf))

charts.append('''<div class="analysis-text">
    <h3>2.7.6 综合洞察</h3>
</div>''')

# 各类别平均置信度表
conf_rows = ""
for name, avg_c in conf_summary:
    conf_rows += f"<tr><td>{name}</td><td>{avg_c:.3f}</td></tr>\n"

charts.append(f'''<table class="overview-table">
    <thead><tr><th>特殊类别</th><th>平均置信度</th></tr></thead>
    <tbody>{conf_rows}</tbody>
</table>''')

# 综合结论（动态生成每个类别的核心特征）
conclusion_items = ""
for i, (name, subset) in enumerate(categories.items()):
    # A标签最大正偏差
    a_diffs = [(a_tag_order[j], heatmap_a[i+1, j] - baseline_a.get(a_tag_order[j], 0)) for j in range(len(a_tag_order))]
    a_diffs.sort(key=lambda x: abs(x[1]), reverse=True)
    a_top = a_diffs[0] if abs(a_diffs[0][1]) > 3 else None
    
    # B标签最大正偏差
    b_diffs = [(b_tag_order[j], heatmap_b[i+1, j] - baseline_b.get(b_tag_order[j], 0)) for j in range(len(b_tag_order))]
    b_diffs.sort(key=lambda x: abs(x[1]), reverse=True)
    b_top = b_diffs[0] if abs(b_diffs[0][1]) > 3 else None
    
    parts = []
    if a_top:
        a_dir = "偏高" if a_top[1] > 0 else "偏低"
        parts.append(f"{A_NAMES.get(a_top[0], a_top[0])}{a_dir}（{a_top[1]:+.1f}pp）")
    if b_top:
        b_dir = "偏高" if b_top[1] > 0 else "偏低"
        parts.append(f"{B_NAMES.get(b_top[0], b_top[0])}{b_dir}（{b_top[1]:+.1f}pp）")
    
    if parts:
        conclusion_items += f'        <li><strong>{name}</strong>：{"，".join(parts)}。</li>\n'
    else:
        conclusion_items += f'        <li><strong>{name}</strong>：各维度分布均与全局基准接近，无显著偏差特征。</li>\n'

charts.append(f'''<div class="analysis-text">
    <p><strong>综合结论：</strong></p>
    <ul>
{conclusion_items}    </ul>
</div>''')

# ============================================================
# 组装 section HTML
# ============================================================
summary_html = f"""
<div class="section-summary">
    <div class="summary-insight">
        <p><strong>核心发现：</strong>极端使用行为与标签分布存在显著关联。极短 Session 偏好一次性渲染转换，超长 Session 集中于反复微调局部对象；纯文本交互以无图语义引导为主，多图交互则显著依赖风格参考与结构约束——不同行为模式对应了截然不同的 AI 辅助设计策略。</p>
    </div>
    <div class="summary-metrics">
        <div class="summary-metric">
            <div class="metric-value">6</div>
            <div class="metric-label">特殊类别</div>
        </div>
        <div class="summary-metric">
            <div class="metric-value">A/B/C</div>
            <div class="metric-label">对比维度</div>
        </div>
    </div>
</div>"""

html_content = f'<section id="sec14">\n<h2>2.7 特殊类别分析（统计意义）</h2>\n{summary_html}\n' + "\n".join(charts) + '\n</section>'
(OUTPUT_DIR / "sec_14_special_cases.html").write_text(html_content, encoding="utf-8")
print("  第 2.6 节（特殊类别分析-统计意义）已保存 → sections/sec_14_special_cases.html")
