# -*- coding: utf-8 -*-
"""第2.7 节：特殊类别分析（行为意义）—— 附注a/附注b/B4/频繁重复 的标签画像"""

from pathlib import Path
import html as html_mod
import pandas as pd
import numpy as np
import plotly.graph_objects as go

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


print("正在生成第 2.7 节：特殊类别分析（行为意义）...")

# ============================================================
# 读取数据
# ============================================================
df = pd.read_excel(DATA_DIR / "全量数据_ABCD_全类全量复核订正版_人工抽检订正合并版.xlsx")


def split_tags(raw):
    if pd.isna(raw):
        return []
    return [t.strip() for t in str(raw).split(",") if t.strip()]


df["a_list"] = df["任务阶段A"].apply(split_tags)
df["b_list"] = df["干预通道B"].apply(split_tags)

# ============================================================
# 定义四种行为特殊类别
# ============================================================
# 附注a（含存疑）：在效果图上改方案 / 任务阶段存疑
annot_a_mask = df["a_list"].apply(lambda l: "a" in l or "a-存疑" in l)
# 附注b：设计形式与做法参考
annot_b_mask = df["b_list"].apply(lambda l: "b" in l)
# B4：局部重绘
b4_mask = df["b_list"].apply(lambda l: "B4" in l)
# 频繁重复：session 内 >80% 的 prompt 与前一条相似度 > 0.8
sess_high_sim_ratio = df.groupby("session_id")["prompt_similarity_to_previous"].apply(
    lambda s: (s > 0.8).mean()
)
freq_repeat_sessions = sess_high_sim_ratio[sess_high_sim_ratio > 0.8].index
freq_repeat_mask = df["session_id"].isin(freq_repeat_sessions)

categories = {
    "附注a（在效果图上改方案，含存疑）": df[annot_a_mask],
    "附注b（设计形式与做法参考）": df[annot_b_mask],
    "B4（局部重绘）": df[b4_mask],
    "频繁重复（Session内高重复度）": df[freq_repeat_mask],
}

total_prompts = len(df)
total_sessions_n = df["session_id"].nunique()

charts = []

# ============================================================
# 2.8.1 特殊类别概览
# ============================================================
charts.append(f'''<div class="analysis-text">
    <h3>2.8.1 行为特殊类别概览</h3>
    <p>本节聚焦四类具有<strong>行为意义</strong>的特殊交互模式：前三类来自附注标签体系（附注a 含存疑、附注b、B4 局部重绘），第四类"频繁重复"通过计算 Session 内前后 Prompt 的文本相似度识别。</p>
    <p><strong>频繁重复的定义：</strong>若某 Session 内超过 80% 的 Prompt 与其前一条的文本相似度 &gt; 0.8，则该 Session 被标记为"频繁重复"型——反映用户通过反复发送近似指令来微调 AI 输出的交互策略。</p>
</div>''')

# 概览表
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
# 全局基准
# ============================================================
A_NAMES = {
    "A1_1": "A1_1 概念意象", "A1_2": "A1_2 方案转译",
    "A2_1": "A2_1 材质铺装", "A2_2": "A2_2 局部增删", "A2_3": "A2_3 形态调整",
    "A3_1": "A3_1 光影氛围", "A3_2": "A3_2 画质排版", "A3_3": "A3_3 标注信息",
    "A3_4": "A3_4 图纸渲染", "A3_5": "A3_5 配景修改",
}
B_NAMES = {
    "B1_1": "B1_1 无图语义", "B1_2": "B1_2 局部增删", "B1_3": "B1_3 风格氛围",
    "B1_4": "B1_4 材质色彩", "B1_5": "B1_5 视角空间", "B1_6": "B1_6 图幅比例",
    "B2_1": "B2_1 色彩参考", "B2_2": "B2_2 画风参考", "B2_3": "B2_3 元素融合",
    "B3_1": "B3_1 透视约束", "B3_2": "B3_2 轮廓约束", "B3_3": "B3_3 空间约束",
    "B4": "B4 局部重绘",
}
D_NAMES = {
    "D1": "D1 建筑空间", "D2": "D2 景观设施", "D3": "D3 生态植被",
    "D4": "D4 水体滨水", "D5": "D5 人物配景",
}

all_a = df["任务阶段A"].apply(split_tags).explode().dropna()
all_a_formal = all_a[all_a.str.match(r"^A\d")]
baseline_a = all_a_formal.value_counts(normalize=True) * 100

all_b = df["干预通道B"].apply(split_tags).explode().dropna()
all_b_formal = all_b[all_b.str.match(r"^[Bb]\d")]
baseline_b = all_b_formal.value_counts(normalize=True) * 100

all_d = df["操作对象D"].apply(split_tags).explode().dropna()
all_d_formal = all_d[all_d.str.match(r"^D\d")]
baseline_d = all_d_formal.value_counts(normalize=True) * 100

cat_names = list(categories.keys())

# ============================================================
# 2.8.2 A标签分布对比
# ============================================================
a_tag_order = [k for k in baseline_a.index if k.startswith("A")]
heatmap_a = np.zeros((len(cat_names) + 1, len(a_tag_order)))
for j, tag in enumerate(a_tag_order):
    heatmap_a[0, j] = baseline_a.get(tag, 0)

for i, (name, subset) in enumerate(categories.items()):
    sub_tags = subset["任务阶段A"].apply(split_tags).explode().dropna()
    sub_formal = sub_tags[sub_tags.str.match(r"^A\d")]
    if len(sub_formal) > 0:
        sub_pct = sub_formal.value_counts(normalize=True) * 100
        for j, tag in enumerate(a_tag_order):
            heatmap_a[i + 1, j] = sub_pct.get(tag, 0)

charts.append('''<div class="analysis-text">
    <h3>2.8.2 任务阶段（A标签）分布对比</h3>
    <p>各行为特殊类别与全局基准的 A 标签分布差异。</p>
</div>''')

fig = go.Figure(go.Heatmap(
    z=heatmap_a,
    x=[A_NAMES.get(t, t) for t in a_tag_order],
    y=["▶ 全局基准"] + cat_names,
    colorscale="YlOrRd",
    text=np.round(heatmap_a, 1),
    texttemplate="%{text}%",
    textfont=dict(size=10),
    hovertemplate="类别: %{y}<br>标签: %{x}<br>占比: %{z:.1f}%<extra></extra>",
))
fig.update_layout(
    title=dict(text="行为特殊类别 A 标签分布热力图（%）", font=dict(size=FS_T, family=FF)),
    font=dict(family=FF, size=FS_K),
    height=360, margin=dict(l=260, r=40, t=80, b=100),
    xaxis=dict(tickangle=-30, tickfont=dict(size=10)),
    yaxis=dict(tickfont=dict(size=11)),
)
charts.append(fig.to_html(full_html=False, include_plotlyjs=False))

# A标签偏差与解读
a_insights = []
for i, (name, subset) in enumerate(categories.items()):
    cat_diffs = []
    for j, tag in enumerate(a_tag_order):
        diff = heatmap_a[i + 1, j] - baseline_a.get(tag, 0)
        if abs(diff) > 3:
            cat_diffs.append((tag, diff))
    if cat_diffs:
        cat_diffs.sort(key=lambda x: abs(x[1]), reverse=True)
        top_tag, top_diff = cat_diffs[0]
        direction = "偏高" if top_diff > 0 else "偏低"
        a_insights.append((name, A_NAMES.get(top_tag, top_tag), top_diff, direction))

a_insight_items = "".join(
    f"<li><strong>{n}</strong>：{t} {d}（{v:+.1f}pp）</li>\n" for n, t, v, d in a_insights
)

a_insight_display = a_insight_items if a_insight_items else '<li>各类别与基准偏差均 &lt; 3pp，分布接近。</li>'

charts.append(f'''<div class="analysis-text">
    <p><strong>（1）显著偏差（与全局基准差异 &gt; 3pp，每类取最大偏差项）：</strong></p>
    <ul>{a_insight_display}</ul>
    <p><strong>（2）解读：</strong></p>
    <ol>''')

# 动态生成A标签解读
a_interp_items = ""
for i, (name, subset) in enumerate(categories.items()):
    cat_diffs_all = [(a_tag_order[j], heatmap_a[i+1, j] - baseline_a.get(a_tag_order[j], 0)) for j in range(len(a_tag_order))]
    cat_diffs_all.sort(key=lambda x: abs(x[1]), reverse=True)
    significant = [(t, d) for t, d in cat_diffs_all if abs(d) > 3]
    if significant:
        parts = ", ".join([f"{A_NAMES.get(t, t)}{'偏高' if d > 0 else '偏低'}（{d:+.1f}pp）" for t, d in significant[:2]])
        a_interp_items += f"        <li><strong>{name}</strong>：{parts}。</li>\n"
    else:
        a_interp_items += f"        <li><strong>{name}</strong>：分布与全局基准接近，无显著偏差。</li>\n"

charts.append(f'''{a_interp_items}    </ol>
</div>''')

# ============================================================
# 2.8.3 B标签分布对比
# ============================================================
b_tag_order = [k for k in baseline_b.index if k[0].upper() == "B" and len(k) > 1]
heatmap_b = np.zeros((len(cat_names) + 1, len(b_tag_order)))
for j, tag in enumerate(b_tag_order):
    heatmap_b[0, j] = baseline_b.get(tag, 0)

for i, (name, subset) in enumerate(categories.items()):
    sub_tags = subset["干预通道B"].apply(split_tags).explode().dropna()
    sub_formal = sub_tags[sub_tags.str.match(r"^[Bb]\d")]
    if len(sub_formal) > 0:
        sub_pct = sub_formal.value_counts(normalize=True) * 100
        for j, tag in enumerate(b_tag_order):
            heatmap_b[i + 1, j] = sub_pct.get(tag, 0)

charts.append('''<div class="analysis-text">
    <h3>2.8.3 干预通道（B标签）分布对比</h3>
    <p>各行为特殊类别与全局基准的 B 标签分布差异。</p>
</div>''')

fig = go.Figure(go.Heatmap(
    z=heatmap_b,
    x=[B_NAMES.get(t, t) for t in b_tag_order],
    y=["▶ 全局基准"] + cat_names,
    colorscale="YlGnBu",
    text=np.round(heatmap_b, 1),
    texttemplate="%{text}%",
    textfont=dict(size=10),
    hovertemplate="类别: %{y}<br>标签: %{x}<br>占比: %{z:.1f}%<extra></extra>",
))
fig.update_layout(
    title=dict(text="行为特殊类别 B 标签分布热力图（%）", font=dict(size=FS_T, family=FF)),
    font=dict(family=FF, size=FS_K),
    height=360, margin=dict(l=260, r=40, t=80, b=100),
    xaxis=dict(tickangle=-30, tickfont=dict(size=10)),
    yaxis=dict(tickfont=dict(size=11)),
)
charts.append(fig.to_html(full_html=False, include_plotlyjs=False))

# B标签偏差与解读
b_insights = []
for i, (name, subset) in enumerate(categories.items()):
    cat_diffs = []
    for j, tag in enumerate(b_tag_order):
        diff = heatmap_b[i + 1, j] - baseline_b.get(tag, 0)
        if abs(diff) > 3:
            cat_diffs.append((tag, diff))
    if cat_diffs:
        cat_diffs.sort(key=lambda x: abs(x[1]), reverse=True)
        top_tag, top_diff = cat_diffs[0]
        direction = "偏高" if top_diff > 0 else "偏低"
        b_insights.append((name, B_NAMES.get(top_tag, top_tag), top_diff, direction))

b_insight_items = "".join(
    f"<li><strong>{n}</strong>：{t} {d}（{v:+.1f}pp）</li>\n" for n, t, v, d in b_insights
)

b_insight_display = b_insight_items if b_insight_items else '<li>各类别与基准偏差均 &lt; 3pp，分布接近。</li>'

charts.append(f'''<div class="analysis-text">
    <p><strong>（1）显著偏差（与全局基准差异 &gt; 3pp，每类取最大偏差项）：</strong></p>
    <ul>{b_insight_display}</ul>
    <p><strong>（2）解读：</strong></p>
    <ol>''')

# 动态生成B标签解读
b_interp_items = ""
for i, (name, subset) in enumerate(categories.items()):
    cat_diffs_all = [(b_tag_order[j], heatmap_b[i+1, j] - baseline_b.get(b_tag_order[j], 0)) for j in range(len(b_tag_order))]
    cat_diffs_all.sort(key=lambda x: abs(x[1]), reverse=True)
    significant = [(t, d) for t, d in cat_diffs_all if abs(d) > 3]
    if significant:
        parts = ", ".join([f"{B_NAMES.get(t, t)}{'偏高' if d > 0 else '偏低'}（{d:+.1f}pp）" for t, d in significant[:2]])
        b_interp_items += f"        <li><strong>{name}</strong>：{parts}。</li>\n"
    else:
        b_interp_items += f"        <li><strong>{name}</strong>：分布与全局基准接近，无显著偏差。</li>\n"

charts.append(f'''{b_interp_items}    </ol>
</div>''')

# ============================================================
# 2.8.4 D标签分布对比
# ============================================================
d_tag_order = [k for k in ["D1", "D2", "D3", "D4", "D5"] if k in baseline_d.index]
heatmap_d = np.zeros((len(cat_names) + 1, len(d_tag_order)))
for j, tag in enumerate(d_tag_order):
    heatmap_d[0, j] = baseline_d.get(tag, 0)

for i, (name, subset) in enumerate(categories.items()):
    sub_tags = subset["操作对象D"].apply(split_tags).explode().dropna()
    sub_formal = sub_tags[sub_tags.str.match(r"^D\d")]
    if len(sub_formal) > 0:
        sub_pct = sub_formal.value_counts(normalize=True) * 100
        for j, tag in enumerate(d_tag_order):
            heatmap_d[i + 1, j] = sub_pct.get(tag, 0)

charts.append('''<div class="analysis-text">
    <h3>2.8.4 操作对象（D标签）分布对比</h3>
    <p>各行为特殊类别与全局基准的 D 标签分布差异。</p>
</div>''')

fig = go.Figure(go.Heatmap(
    z=heatmap_d,
    x=[D_NAMES.get(t, t) for t in d_tag_order],
    y=["▶ 全局基准"] + cat_names,
    colorscale="Purples",
    text=np.round(heatmap_d, 1),
    texttemplate="%{text}%",
    textfont=dict(size=11),
    hovertemplate="类别: %{y}<br>标签: %{x}<br>占比: %{z:.1f}%<extra></extra>",
))
fig.update_layout(
    title=dict(text="行为特殊类别 D 标签分布热力图（%）", font=dict(size=FS_T, family=FF)),
    font=dict(family=FF, size=FS_K),
    height=360, margin=dict(l=260, r=40, t=80, b=80),
    xaxis=dict(tickfont=dict(size=11)),
    yaxis=dict(tickfont=dict(size=11)),
)
charts.append(fig.to_html(full_html=False, include_plotlyjs=False))

# D标签偏差与解读
d_insights = []
for i, (name, subset) in enumerate(categories.items()):
    cat_diffs = []
    for j, tag in enumerate(d_tag_order):
        diff = heatmap_d[i + 1, j] - baseline_d.get(tag, 0)
        if abs(diff) > 3:
            cat_diffs.append((tag, diff))
    if cat_diffs:
        cat_diffs.sort(key=lambda x: abs(x[1]), reverse=True)
        top_tag, top_diff = cat_diffs[0]
        direction = "偏高" if top_diff > 0 else "偏低"
        d_insights.append((name, D_NAMES.get(top_tag, top_tag), top_diff, direction))

d_insight_items = "".join(
    f"<li><strong>{n}</strong>：{t} {d}（{v:+.1f}pp）</li>\n" for n, t, v, d in d_insights
)

d_insight_display = d_insight_items if d_insight_items else '<li>各类别与基准偏差均 &lt; 3pp，分布接近。</li>'

charts.append(f'''<div class="analysis-text">
    <p><strong>（1）显著偏差（与全局基准差异 &gt; 3pp，每类取最大偏差项）：</strong></p>
    <ul>{d_insight_display}</ul>
    <p><strong>（2）解读：</strong></p>
    <ol>''')

# 动态生成D标签解读
d_interp_items = ""
for i, (name, subset) in enumerate(categories.items()):
    cat_diffs_all = [(d_tag_order[j], heatmap_d[i+1, j] - baseline_d.get(d_tag_order[j], 0)) for j in range(len(d_tag_order))]
    cat_diffs_all.sort(key=lambda x: abs(x[1]), reverse=True)
    significant = [(t, d) for t, d in cat_diffs_all if abs(d) > 3]
    if significant:
        parts = ", ".join([f"{D_NAMES.get(t, t)}{'偏高' if d > 0 else '偏低'}（{d:+.1f}pp）" for t, d in significant[:2]])
        d_interp_items += f"        <li><strong>{name}</strong>：{parts}。</li>\n"
    else:
        d_interp_items += f"        <li><strong>{name}</strong>：操作对象分布与全局基准接近，无显著偏差。</li>\n"

charts.append(f'''{d_interp_items}    </ol>
</div>''')

# ============================================================
# 2.8.5 "频繁重复" Session 深度剖析
# ============================================================
# 频繁重复 session 的更多统计
freq_df = df[freq_repeat_mask]
freq_sessions = freq_df.groupby("session_id").agg(
    round_count=("original_row_index", "count"),
    avg_sim=("prompt_similarity_to_previous", "mean"),
    short_uid=("short_uid", "first"),
)
avg_rounds_freq = freq_sessions["round_count"].mean()
avg_sim_freq = freq_sessions["avg_sim"].mean()

# 对比非频繁重复
non_freq_mask = ~freq_repeat_mask
non_freq_sessions = df[non_freq_mask].groupby("session_id").agg(
    round_count=("original_row_index", "count"),
    avg_sim=("prompt_similarity_to_previous", "mean"),
)
avg_rounds_non = non_freq_sessions["round_count"].mean()
avg_sim_non = non_freq_sessions["avg_sim"].mean()

charts.append(f'''<div class="analysis-text">
    <h3>2.8.5 "频繁重复" Session 深度剖析</h3>
    <p>"频繁重复" Session 与普通 Session 的对比：</p>
</div>''')

charts.append(f'''<table class="overview-table">
    <thead><tr><th>指标</th><th>频繁重复 Session</th><th>普通 Session</th></tr></thead>
    <tbody>
        <tr><td>Session 数量</td><td>{len(freq_sessions)}</td><td>{len(non_freq_sessions)}</td></tr>
        <tr><td>平均轮次</td><td><strong>{avg_rounds_freq:.1f}</strong></td><td>{avg_rounds_non:.1f}</td></tr>
        <tr><td>平均相邻Prompt相似度</td><td><strong>{avg_sim_freq:.3f}</strong></td><td>{avg_sim_non:.3f}</td></tr>
    </tbody>
</table>''')

# 相似度分布对比
fig = go.Figure()
sim_freq = freq_df["prompt_similarity_to_previous"].dropna()
sim_non = df[non_freq_mask]["prompt_similarity_to_previous"].dropna()
fig.add_trace(go.Histogram(x=sim_freq, name="频繁重复", opacity=0.7, marker_color="#EF4444", nbinsx=25))
fig.add_trace(go.Histogram(x=sim_non, name="普通Session", opacity=0.7, marker_color="#3B82F6", nbinsx=25))
fig.update_layout(barmode="overlay")
layout(fig, "前后Prompt相似度分布对比", xl="与前一条Prompt的相似度", yl="Prompt数", h=380)
charts.append(fig.to_html(full_html=False, include_plotlyjs=False))

charts.append(f'''<div class="analysis-text">
    <p><strong>关键发现：</strong></p>
    <ul>
        <li>频繁重复 Session 平均轮次为 <strong>{avg_rounds_freq:.1f}</strong> 轮，显著高于普通 Session（{avg_rounds_non:.1f} 轮）——反复发送近似指令直接拉长了对话长度。</li>
        <li>频繁重复 Session 的相邻 Prompt 平均相似度 <strong>{avg_sim_freq:.3f}</strong>（普通为 {avg_sim_non:.3f}），峰值集中在 0.9-1.0 区间——用户主要通过极小幅度的措辞调整（如加一个词、改一个数字）来尝试不同的生成结果。</li>
        <li>这种"微调循环"行为本质上反映了 <strong>AI 对细粒度控制的响应不够稳定</strong>——用户不得不反复尝试几乎相同的指令，期望获得不同的（或更满意的）结果。提升模型对微小指令差异的敏感度和输出一致性，有望显著缩短此类 Session 的长度。</li>
    </ul>
</div>''')
charts.append(chart_note(f"频繁重复的定义：Session 内 >80% 的 Prompt 与前一条相似度 >0.8。共 {len(freq_sessions)} 个 Session（{len(freq_sessions)/total_sessions_n*100:.1f}%）符合条件。"))

# ============================================================
# 2.8.6 综合洞察
# ============================================================
charts.append(f'''<div class="analysis-text">
    <h3>2.8.6 综合洞察</h3>
    <p><strong>四类行为特殊类别揭示了三种核心交互模式：</strong></p>
    <ol>
        <li><strong>"改图"模式（附注a，含存疑）</strong>：用户已有一张 AI 生成的效果图，在其上做局部修改。标签特征为 B4 + A2_2/A3_5 偏高，操作对象以植被（D3）为主。这是 AI 辅助设计中最典型的迭代模式。其中"存疑"部分反映了改图与生成之间的模糊边界。</li>
        <li><strong>"参考"模式（附注b）</strong>：用户上传设计案例作为做法/形式参考，让 AI 融合参考来生成。标签特征为 B2 偏高、D2 偏高。这类操作更接近"设计师找灵感 \u2192 AI 落地"的工作流。</li>
        <li><strong>"局部精修"模式（B4）</strong>：用户通过圈选局部区域进行精细重绘。与附注a高度关联但不完全重叠——B4 更强调"空间定位+重绘"的技术手段，而附注a强调"在已有效果图上改方案"的设计意图。</li>
        <li><strong>"微调循环"模式（频繁重复）</strong>：用户对同一意图反复发送近似指令，每次仅做微小调整。覆盖 {len(freq_sessions)/total_sessions_n*100:.0f}% 的 Session，平均轮次 {avg_rounds_freq:.0f} 轮，是普通 Session 的 {avg_rounds_freq/avg_rounds_non:.1f} 倍。<strong>这是 AI 生图工具体验优化的最大痛点</strong>——说明当前模型对细粒度指令的响应稳定性不足。</li>
    </ol>
</div>''')

# ============================================================
# 组装 section HTML
# ============================================================
summary_html = f"""
<div class="section-summary">
    <div class="summary-insight">
        <p><strong>核心发现：</strong>四类行为特殊模式揭示了三种核心交互策略——"改图"（附注a，B4+局部增删）、"参考"（附注b，风格迁移）、"微调循环"（频繁重复，覆盖{len(freq_sessions)/total_sessions_n*100:.0f}%的Session）。频繁重复 Session 平均{avg_rounds_freq:.0f}轮，是普通的{avg_rounds_freq/avg_rounds_non:.1f}倍，反映AI对细粒度控制的响应稳定性不足。</p>
    </div>
    <div class="summary-metrics">
        <div class="summary-metric">
            <div class="metric-value">{len(freq_sessions)}</div>
            <div class="metric-label">频繁重复Session</div>
        </div>
        <div class="summary-metric">
            <div class="metric-value">{avg_rounds_freq:.0f}</div>
            <div class="metric-label">均轮次(重复型)</div>
        </div>
        <div class="summary-metric">
            <div class="metric-value">{avg_sim_freq:.2f}</div>
            <div class="metric-label">均相似度(重复型)</div>
        </div>
    </div>
</div>"""

html_content = f'<section id="sec15">\n<h2>2.8 特殊类别分析（行为意义）</h2>\n{summary_html}\n' + "\n".join(charts) + '\n</section>'
(OUTPUT_DIR / "sec_15_special_behavioral.html").write_text(html_content, encoding="utf-8")
print("  第 2.7 节（特殊类别分析-行为意义）已保存 → sections/sec_15_special_behavioral.html")
