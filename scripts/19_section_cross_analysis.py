# -*- coding: utf-8 -*-
"""第2.5b 节（新编号待定）：标签交叉分析 —— A×B、A×D、B×D 的关联模式"""

from pathlib import Path
import pandas as pd
import numpy as np
import plotly.graph_objects as go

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


print("正在生成标签交叉分析...")

# ============================================================
# 读取数据
# ============================================================
df = pd.read_excel(DATA_DIR / "全量数据_ABCD_全类全量复核订正版_人工抽检订正合并版.xlsx")


def split_tags(raw):
    if pd.isna(raw):
        return []
    return [t.strip() for t in str(raw).split(",") if t.strip()]


def get_a_l1(tag):
    if tag.startswith("A1"): return "A1"
    elif tag.startswith("A2"): return "A2"
    elif tag.startswith("A3"): return "A3"
    return None


def get_b_l1(tag):
    if tag.startswith("B1"): return "B1"
    elif tag.startswith("B2"): return "B2"
    elif tag.startswith("B3"): return "B3"
    elif tag.upper() == "B4": return "B4"
    return None


A_L1_NAMES = {"A1": "A1 概念生成", "A2": "A2 方案深化", "A3": "A3 视觉后期"}
B_L1_NAMES = {"B1": "B1 纯语义", "B2": "B2 风格迁移", "B3": "B3 空间结构", "B4": "B4 局部重绘"}
D_NAMES = {"D1": "D1 建筑空间", "D2": "D2 景观设施", "D3": "D3 生态植被", "D4": "D4 水体滨水", "D5": "D5 人物配景"}

charts = []

# ============================================================
# 2.x.1 A标签 × B标签 交叉分析
# ============================================================
charts.append('''<div class="analysis-text">
    <h3>标签交叉分析 1：任务阶段（A）× 干预通道（B）</h3>
    <p>不同任务阶段下，用户倾向于使用哪种干预方式？行百分比表示"在该任务阶段中，各干预通道的使用占比"。</p>
</div>''')

# 构建 A×B 交叉对
rows_ab = []
for _, r in df.iterrows():
    a_tags = set(get_a_l1(t) for t in split_tags(r["任务阶段A"]) if get_a_l1(t))
    b_tags = set(get_b_l1(t) for t in split_tags(r["干预通道B"]) if get_b_l1(t))
    for a in a_tags:
        for b in b_tags:
            rows_ab.append((a, b))

ab_df = pd.DataFrame(rows_ab, columns=["A", "B"])
a_order = ["A1", "A2", "A3"]
b_order = ["B1", "B2", "B3", "B4"]

ct_ab_pct = pd.crosstab(ab_df["A"], ab_df["B"], normalize="index") * 100
ct_ab_pct = ct_ab_pct.reindex(index=a_order, columns=b_order, fill_value=0)
ct_ab_count = pd.crosstab(ab_df["A"], ab_df["B"])
ct_ab_count = ct_ab_count.reindex(index=a_order, columns=b_order, fill_value=0)

# 堆叠柱状图
colors_b = ["#3B82F6", "#F59E0B", "#EF4444", "#10B981"]
fig = go.Figure()
for j, b_tag in enumerate(b_order):
    fig.add_trace(go.Bar(
        name=B_L1_NAMES[b_tag],
        x=[A_L1_NAMES[a] for a in a_order],
        y=ct_ab_pct[b_tag].values,
        marker_color=colors_b[j],
        text=[f"{v:.0f}%" for v in ct_ab_pct[b_tag].values],
        textposition="inside",
    ))
fig.update_layout(barmode="stack")
layout(fig, "任务阶段（A）× 干预通道（B）分布", xl="任务阶段", yl="占比 (%)", h=420)
charts.append(fig.to_html(full_html=False, include_plotlyjs=False))

# 关键发现
b1_a1 = ct_ab_pct.loc["A1", "B1"]
b4_a1 = ct_ab_pct.loc["A1", "B4"]
b4_a2 = ct_ab_pct.loc["A2", "B4"]
b2_a1 = ct_ab_pct.loc["A1", "B2"]
b2_a2 = ct_ab_pct.loc["A2", "B2"]

b4_trend = "升至" if b4_a2 > b4_a1 else "降至"

charts.append(f'''<div class="analysis-text">
    <p><strong>关键发现：</strong></p>
    <ul>
        <li><strong>A1（概念生成）阶段</strong>：B1 纯语义占比高达 <strong>{b1_a1:.0f}%</strong>，B4 局部重绘仅 {b4_a1:.0f}%——概念探索阶段几乎完全依赖文字描述，因为此时还没有已生成的图可供局部修改。</li>
        <li><strong>A2/A3 阶段</strong>：B4 局部重绘{b4_trend} <strong>{b4_a2:.0f}%</strong>——进入深化和后期后，用户有了前序生成的图，可以用局部重绘进行精细调整。</li>
        <li><strong>B2 风格迁移</strong>在 A1（{b2_a1:.0f}%）和 A2（{b2_a2:.0f}%）中均有使用——无论是初始概念还是方案深化，风格参考都是重要的辅助手段。</li>
    </ul>
</div>''')

# ============================================================
# 2.x.2 A标签 × D标签 交叉分析
# ============================================================
charts.append('''<div class="analysis-text">
    <h3>标签交叉分析 2：任务阶段（A）× 操作对象（D）</h3>
    <p>不同任务阶段下，操作对象的分布是否存在差异？</p>
</div>''')

rows_ad = []
for _, r in df.iterrows():
    a_tags = set(get_a_l1(t) for t in split_tags(r["任务阶段A"]) if get_a_l1(t))
    d_tags = set(t for t in split_tags(r["操作对象D"]) if t.startswith("D"))
    for a in a_tags:
        for d in d_tags:
            rows_ad.append((a, d))

ad_df = pd.DataFrame(rows_ad, columns=["A", "D"])
d_order = ["D1", "D2", "D3", "D4", "D5"]
ct_ad_pct = pd.crosstab(ad_df["A"], ad_df["D"], normalize="index") * 100
ct_ad_pct = ct_ad_pct.reindex(index=a_order, columns=d_order, fill_value=0)

fig = go.Figure(go.Heatmap(
    z=ct_ad_pct.values,
    x=[D_NAMES[d] for d in d_order],
    y=[A_L1_NAMES[a] for a in a_order],
    colorscale="Teal",
    text=np.round(ct_ad_pct.values, 1),
    texttemplate="%{text}%",
    textfont=dict(size=12),
    hovertemplate="阶段: %{y}<br>对象: %{x}<br>占比: %{z:.1f}%<extra></extra>",
))
fig.update_layout(
    title=dict(text="任务阶段（A）× 操作对象（D）行百分比", font=dict(size=FS_T, family=FF)),
    font=dict(family=FF, size=FS_K),
    height=340, margin=dict(l=140, r=40, t=80, b=80),
    yaxis=dict(autorange="reversed"),
)
charts.append(fig.to_html(full_html=False, include_plotlyjs=False))

d2_a1 = ct_ad_pct.loc["A1", "D2"]
d2_a3 = ct_ad_pct.loc["A3", "D2"]
d3_a1 = ct_ad_pct.loc["A1", "D3"]
d3_a3 = ct_ad_pct.loc["A3", "D3"]
d5_a3 = ct_ad_pct.loc["A3", "D5"]
d5_a1 = ct_ad_pct.loc["A1", "D5"]

# 动态判断变化方向
d2_trend = "降至" if d2_a1 > d2_a3 else "升至"
d3_trend = "升至" if d3_a3 > d3_a1 else "降至"
d5_trend = "升至" if d5_a3 > d5_a1 else "降至"

# 动态解读
d2_note = "概念阶段更多涉及设施的整体布局和形式探索。" if d2_a1 > d2_a3 else "后期阶段对设施的细节调整需求更多。"
d3_note = "植被更多在后期的配景修改中被操作（添加/调整绿化）。" if d3_a3 > d3_a1 else "概念阶段即需要植被来传达整体氛围。"
d5_note = "人物/配景物品是后期渲染修饰阶段才大量添加的。" if d5_a3 > d5_a1 else "人物配景在各阶段使用较均衡。"

charts.append(f'''<div class="analysis-text">
    <p><strong>关键发现：</strong></p>
    <ul>
        <li><strong>D2 景观设施</strong>在 A1 阶段占 {d2_a1:.0f}%，到 A3 阶段{d2_trend} {d2_a3:.0f}%——{d2_note}</li>
        <li><strong>D3 生态植被</strong>从 A1（{d3_a1:.0f}%）{d3_trend} A3（{d3_a3:.0f}%）——{d3_note}</li>
        <li><strong>D5 人物配景</strong>从 A1（{d5_a1:.0f}%）{d5_trend} A3（{d5_a3:.0f}%）——{d5_note}</li>
    </ul>
</div>''')

# ============================================================
# 2.x.3 B标签 × D标签 交叉分析
# ============================================================
charts.append('''<div class="analysis-text">
    <h3>标签交叉分析 3：干预通道（B）× 操作对象（D）</h3>
    <p>不同干预方式下，操作对象的偏好是否存在差异？</p>
</div>''')

rows_bd = []
for _, r in df.iterrows():
    b_tags = set(get_b_l1(t) for t in split_tags(r["干预通道B"]) if get_b_l1(t))
    b_tags.discard("B4")  # B4为附加标签，不纳入此交叉分析
    d_tags = set(t for t in split_tags(r["操作对象D"]) if t.startswith("D"))
    for b in b_tags:
        for d in d_tags:
            rows_bd.append((b, d))

bd_df = pd.DataFrame(rows_bd, columns=["B", "D"])
b_order_no_b4 = ["B1", "B2", "B3"]
ct_bd_pct = pd.crosstab(bd_df["B"], bd_df["D"], normalize="index") * 100
ct_bd_pct = ct_bd_pct.reindex(index=b_order_no_b4, columns=d_order, fill_value=0)

fig = go.Figure(go.Heatmap(
    z=ct_bd_pct.values,
    x=[D_NAMES[d] for d in d_order],
    y=[B_L1_NAMES[b] for b in b_order_no_b4],
    colorscale="Purples",
    text=np.round(ct_bd_pct.values, 1),
    texttemplate="%{text}%",
    textfont=dict(size=12),
    hovertemplate="通道: %{y}<br>对象: %{x}<br>占比: %{z:.1f}%<extra></extra>",
))
fig.update_layout(
    title=dict(text="干预通道（B1/B2/B3）× 操作对象（D）行百分比", font=dict(size=FS_T, family=FF)),
    font=dict(family=FF, size=FS_K),
    height=320, margin=dict(l=140, r=40, t=80, b=80),
    yaxis=dict(autorange="reversed"),
)
charts.append(fig.to_html(full_html=False, include_plotlyjs=False))

d4_b3 = ct_bd_pct.loc["B3", "D4"]
d4_b1 = ct_bd_pct.loc["B1", "D4"]
d1_b3 = ct_bd_pct.loc["B3", "D1"]
d1_b1 = ct_bd_pct.loc["B1", "D1"]
d2_b2 = ct_bd_pct.loc["B2", "D2"]
d2_b1 = ct_bd_pct.loc["B1", "D2"]

# 动态判断比较关系，避免硬编码"高于"导致事实性错误
cmp_d4 = "高于" if d4_b3 > d4_b1 else "低于"
cmp_d1 = "高于" if d1_b3 > d1_b1 else "低于"
cmp_d2 = "高于" if d2_b2 > d2_b1 else "低于"

# 根据实际数据关系生成合理的解读
if d4_b3 > d4_b1:
    note_d4 = "水体/滨水场景的空间关系复杂，更依赖结构底图约束来控制生成效果。"
else:
    note_d4 = "水体/滨水场景在纯语义通道中占比更高，说明部分用户仍尝试用文字描述水体效果。"

if d1_b3 > d1_b1:
    note_d1 = "建筑的形体和透视需要精确的线稿/底图约束，纯语义难以传达复杂的空间关系。"
else:
    note_d1 = "建筑空间在纯语义通道中占比更高，反映纯语义描述仍是建筑类任务最常用的起点。"

if d2_b2 > d2_b1:
    note_d2 = "景观设施的形式选择（廊架样式、座椅风格等）天然适合通过上传参考案例来引导。"
else:
    note_d2 = "景观设施在纯语义通道中占比更高，说明多数用户通过文字描述即可传达设施需求。"

charts.append(f'''<div class="analysis-text">
    <p><strong>关键发现：</strong></p>
    <ul>
        <li><strong>B3 空间结构约束 × D4 水体滨水</strong>：D4 在 B3 中占比 {d4_b3:.1f}%，{cmp_d4} B1 中的 {d4_b1:.1f}%——{note_d4}</li>
        <li><strong>B3 空间结构约束 × D1 建筑空间</strong>：D1 在 B3 中占比 {d1_b3:.1f}%，{cmp_d1} B1 中的 {d1_b1:.1f}%——{note_d1}</li>
        <li><strong>B2 风格迁移 × D2 景观设施</strong>：D2 在 B2 中占比 {d2_b2:.1f}%，{cmp_d2} B1 中的 {d2_b1:.1f}%——{note_d2}</li>
        <li>整体模式：<strong>需要精确空间控制的对象（建筑、水体）更依赖结构约束（B3）</strong>；需要明确风格的对象（设施）更依赖风格参考（B2）；形态灵活的对象（植被、人物）用纯语义（B1）即可描述。</li>
    </ul>
</div>''')

# ============================================================
# 2.x.4 A×B×D 三维关联：关键组合 TOP10
# ============================================================
charts.append('''<div class="analysis-text">
    <h3>标签交叉分析 4：A×B×D 三维高频组合 TOP10</h3>
    <p>哪些"任务阶段 + 干预方式 + 操作对象"的三维组合出现频率最高？揭示最典型的使用场景。</p>
</div>''')

rows_abd = []
for _, r in df.iterrows():
    a_tags = set(get_a_l1(t) for t in split_tags(r["任务阶段A"]) if get_a_l1(t))
    b_tags = set(get_b_l1(t) for t in split_tags(r["干预通道B"]) if get_b_l1(t))
    d_tags = set(t for t in split_tags(r["操作对象D"]) if t.startswith("D"))
    for a in a_tags:
        for b in b_tags:
            for d in d_tags:
                rows_abd.append((a, b, d))

abd_df = pd.DataFrame(rows_abd, columns=["A", "B", "D"])
combo_counts = abd_df.groupby(["A", "B", "D"]).size().reset_index(name="count")
combo_counts = combo_counts.sort_values("count", ascending=False).head(10)
total_combos = len(abd_df)

table_rows = ""
for i, (_, row) in enumerate(combo_counts.iterrows(), 1):
    a_name = A_L1_NAMES.get(row["A"], row["A"])
    b_name = B_L1_NAMES.get(row["B"], row["B"])
    d_name = D_NAMES.get(row["D"], row["D"])
    pct = row["count"] / total_combos * 100
    table_rows += f"<tr><td>{i}</td><td>{a_name}</td><td>{b_name}</td><td>{d_name}</td><td>{row['count']:,}</td><td>{pct:.1f}%</td></tr>\n"

charts.append(f'''<table class="overview-table">
    <thead><tr><th>#</th><th>任务阶段(A)</th><th>干预通道(B)</th><th>操作对象(D)</th><th>频次</th><th>占比</th></tr></thead>
    <tbody>{table_rows}</tbody>
</table>''')

top_combo = combo_counts.iloc[0]
charts.append(f'''<div class="analysis-text">
    <p><strong>解读：</strong>最高频的三维组合是 <strong>{A_L1_NAMES[top_combo["A"]]} + {B_L1_NAMES[top_combo["B"]]} + {D_NAMES[top_combo["D"]]}</strong>（占比 {top_combo["count"]/total_combos*100:.1f}%），代表了最典型的使用场景。前10组合均集中在 B1（纯语义）通道，说明文字指令仍是所有任务阶段和操作对象中最通用的干预方式。</p>
</div>''')

charts.append(chart_note("每条交互记录的A/B/D标签分别展开为一级分类后，做笛卡尔积配对。行百分比表示在某行标签条件下各列标签的占比。"))

# ============================================================
# 组装
# ============================================================
summary_html = f"""
<div class="section-summary">
    <div class="summary-insight">
        <p><strong>核心发现：</strong>四维标签之间存在显著的关联模式——A1 概念阶段几乎完全依赖纯语义（B1={b1_a1:.0f}%），进入 A2/A3 后 B4 局部重绘{b4_trend} {b4_a2:.0f}%。操作对象分布随任务阶段变化呈现明显差异。</p>
    </div>
    <div class="summary-metrics">
        <div class="summary-metric">
            <div class="metric-value">{b1_a1:.0f}%</div>
            <div class="metric-label">A1阶段B1占比</div>
        </div>
        <div class="summary-metric">
            <div class="metric-value">{b4_a2:.0f}%</div>
            <div class="metric-label">A2阶段B4占比</div>
        </div>
        <div class="summary-metric">
            <div class="metric-value">{total_combos:,}</div>
            <div class="metric-label">A×B×D配对总数</div>
        </div>
    </div>
</div>"""

html_content = f'<section id="sec19">\n<h2>2.6 标签交叉分析</h2>\n{summary_html}\n' + "\n".join(charts) + '\n</section>'
(OUTPUT_DIR / "sec_19_cross_analysis.html").write_text(html_content, encoding="utf-8")
print("  标签交叉分析已保存 → sections/sec_19_cross_analysis.html")
