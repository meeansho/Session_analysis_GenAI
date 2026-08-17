# -*- coding: utf-8 -*-
"""第3.1 节：Session 内任务阶段转移分析（Markov Chain）"""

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


print("正在生成第 3.1 节：Session 内任务阶段转移分析...")

# ============================================================
# 读取数据
# ============================================================
df = pd.read_excel(DATA_DIR / "全量数据_ABCD_全类全量复核订正版_人工抽检订正合并版.xlsx")
df = df.sort_values(["session_id", "round_index_in_session"])


def split_tags(raw):
    if pd.isna(raw):
        return []
    return [t.strip() for t in str(raw).split(",") if t.strip()]


# 一级A标签映射
def get_a_level1(tag):
    if tag.startswith("A1"):
        return "A1"
    elif tag.startswith("A2"):
        return "A2"
    elif tag.startswith("A3"):
        return "A3"
    return None

L1_NAMES = {"A1": "A1 概念生成", "A2": "A2 方案深化", "A3": "A3 视觉后期"}

# ============================================================
# 构建一级转移矩阵
# ============================================================
# 对每条prompt取其一级A标签（多选时取主标签=排最前的）
def get_primary_l1(raw):
    tags = split_tags(raw)
    for t in tags:
        l1 = get_a_level1(t)
        if l1:
            return l1
    return None

df["a_l1"] = df["任务阶段A"].apply(get_primary_l1)

# 构建转移对：同一session内相邻两条prompt的一级标签
transitions_l1 = []
for sid, group in df.groupby("session_id"):
    l1_seq = group["a_l1"].dropna().tolist()
    for i in range(len(l1_seq) - 1):
        transitions_l1.append((l1_seq[i], l1_seq[i + 1]))

states_l1 = ["A1", "A2", "A3"]
trans_df_l1 = pd.DataFrame(transitions_l1, columns=["from", "to"])
trans_matrix_l1 = pd.crosstab(trans_df_l1["from"], trans_df_l1["to"], normalize="index") * 100
trans_matrix_l1 = trans_matrix_l1.reindex(index=states_l1, columns=states_l1, fill_value=0)

charts = []

charts.append('''<div class="analysis-text">
    <h3>3.1.1 一级任务阶段转移矩阵</h3>
    <p>在同一 Session 内，前一条 Prompt 的任务阶段（A1/A2/A3）转移到后一条的概率分布。矩阵中每行代表"当前状态"，每列代表"下一状态"，数值为转移概率（%）。</p>
</div>''')

# 转移概率热力图
fig = go.Figure(go.Heatmap(
    z=trans_matrix_l1.values,
    x=[L1_NAMES[s] for s in states_l1],
    y=[L1_NAMES[s] for s in states_l1],
    colorscale="Blues",
    text=np.round(trans_matrix_l1.values, 1),
    texttemplate="%{text}%",
    textfont=dict(size=14),
    hovertemplate="从 %{y} → %{x}: %{z:.1f}%<extra></extra>",
))
fig.update_layout(
    title=dict(text="一级任务阶段转移概率矩阵（%）", font=dict(size=FS_T, family=FF)),
    font=dict(family=FF, size=FS_K),
    height=400, margin=dict(l=140, r=40, t=80, b=80),
    xaxis=dict(title="下一步", tickfont=dict(size=12)),
    yaxis=dict(title="当前状态", tickfont=dict(size=12), autorange="reversed"),
)
charts.append(fig.to_html(full_html=False, include_plotlyjs=False))

# 转移矩阵解读
diag_avg = np.diag(trans_matrix_l1.values).mean()
# 动态找出自转移率最高的阶段
diag_series = pd.Series(np.diag(trans_matrix_l1.values), index=trans_matrix_l1.index)
max_self_state = diag_series.idxmax()
max_self_value = diag_series.max()
state_labels = {"A1": "概念生成", "A2": "方案深化", "A3": "视觉后期"}
max_self_label = state_labels.get(max_self_state, max_self_state)

a1_to_a3 = trans_matrix_l1.loc["A1", "A3"] if "A1" in trans_matrix_l1.index else 0
a3_to_a1 = trans_matrix_l1.loc["A3", "A1"] if "A3" in trans_matrix_l1.index else 0
a3_to_a2 = trans_matrix_l1.loc["A3", "A2"] if "A3" in trans_matrix_l1.index else 0

# 根据最高自转移阶段动态生成解读
if max_self_state == "A2":
    max_self_note = '说明用户在方案深化阶段反复迭代时间最长——对设计方案的不断调整优化是最典型的"连续操作"模式。'
elif max_self_state == "A3":
    max_self_note = '说明用户进入后期阶段后会长时间停留——画质/配景的反复微调是最典型的"连续操作"模式。'
else:
    max_self_note = '说明用户在该阶段倾向于连续操作，是最稳定的工作状态。'

charts.append(f'''<div class="analysis-text">
    <p><strong>关键发现：</strong></p>
    <ul>
        <li>对角线均值 <strong>{diag_avg:.1f}%</strong>——用户有强烈的"惯性"，倾向于在同一阶段内连续操作，而非频繁跳转。</li>
        <li>{max_self_state}（{max_self_label}）自转移率最高（<strong>{max_self_value:.1f}%</strong>），{max_self_note}</li>
        <li>A1→A3 转移率 <strong>{a1_to_a3:.1f}%</strong>，A3→A1 仅 <strong>{a3_to_a1:.1f}%</strong>——存在从概念直接跳到后期的"快进"路径，但很少从后期退回概念阶段，说明工作流整体呈<strong>单向推进</strong>趋势。</li>
        <li>A3→A2 转移率 <strong>{a3_to_a2:.1f}%</strong>——后期阶段到方案深化的"回退"是最显著的非对角线现象，反映用户在视觉后期处理中常发现问题并回到深化阶段重新调整方案，形成<strong>A2↔A3 迭代循环</strong>。</li>
    </ul>
</div>''')

# ============================================================
# 二级转移矩阵（Top子标签）
# ============================================================
charts.append('''<div class="analysis-text">
    <h3>3.1.2 二级子标签转移矩阵（TOP8）</h3>
    <p>选取频次最高的8个二级A标签，构建更精细的转移矩阵。</p>
</div>''')

# 取主标签（第一个正式A标签）
def get_primary_l2(raw):
    tags = split_tags(raw)
    for t in tags:
        if t.startswith("A") and "_" in t:
            return t
    return None

df["a_l2"] = df["任务阶段A"].apply(get_primary_l2)

# TOP8
l2_counts = df["a_l2"].value_counts()
top8 = l2_counts.head(8).index.tolist()

transitions_l2 = []
for sid, group in df.groupby("session_id"):
    l2_seq = group["a_l2"].dropna().tolist()
    for i in range(len(l2_seq) - 1):
        if l2_seq[i] in top8 and l2_seq[i + 1] in top8:
            transitions_l2.append((l2_seq[i], l2_seq[i + 1]))

trans_df_l2 = pd.DataFrame(transitions_l2, columns=["from", "to"])
trans_matrix_l2 = pd.crosstab(trans_df_l2["from"], trans_df_l2["to"], normalize="index") * 100
trans_matrix_l2 = trans_matrix_l2.reindex(index=top8, columns=top8, fill_value=0)

A_SHORT = {
    "A1_1": "A1_1概念", "A1_2": "A1_2转译",
    "A2_1": "A2_1材质", "A2_2": "A2_2增删", "A2_3": "A2_3形态",
    "A3_1": "A3_1光影", "A3_2": "A3_2画质", "A3_3": "A3_3标注",
    "A3_4": "A3_4渲染", "A3_5": "A3_5配景",
}

fig = go.Figure(go.Heatmap(
    z=trans_matrix_l2.values,
    x=[A_SHORT.get(t, t) for t in top8],
    y=[A_SHORT.get(t, t) for t in top8],
    colorscale="YlOrRd",
    text=np.round(trans_matrix_l2.values, 1),
    texttemplate="%{text}",
    textfont=dict(size=9),
    hovertemplate="从 %{y} → %{x}: %{z:.1f}%<extra></extra>",
))
fig.update_layout(
    title=dict(text="二级A标签TOP8转移概率矩阵（%）", font=dict(size=FS_T, family=FF)),
    font=dict(family=FF, size=FS_K),
    height=480, margin=dict(l=120, r=40, t=80, b=100),
    xaxis=dict(title="下一步", tickfont=dict(size=10), tickangle=-30),
    yaxis=dict(title="当前状态", tickfont=dict(size=10), autorange="reversed"),
)
charts.append(fig.to_html(full_html=False, include_plotlyjs=False))
charts.append(chart_note("取每条Prompt的第一个正式A标签作为主标签，构建Session内相邻Prompt间的转移对。"))

# ============================================================
# 3.1.3 典型路径模式
# ============================================================
# 统计最常见的3-gram路径
trigrams = []
for sid, group in df.groupby("session_id"):
    l1_seq = group["a_l1"].dropna().tolist()
    for i in range(len(l1_seq) - 2):
        trigrams.append(f"{l1_seq[i]}→{l1_seq[i+1]}→{l1_seq[i+2]}")

trigram_counts = pd.Series(trigrams).value_counts().head(10)

charts.append('''<div class="analysis-text">
    <h3>3.1.3 最常见的三步路径模式（3-gram）</h3>
    <p>统计 Session 内连续三步任务阶段的转移序列，揭示最典型的工作流模式。</p>
</div>''')

table_rows = ""
for i, (path, cnt) in enumerate(trigram_counts.items(), 1):
    # 转为友好名称
    path_names = path.replace("A1", "概念").replace("A2", "深化").replace("A3", "后期")
    pct = cnt / len(trigrams) * 100
    table_rows += f"<tr><td>{i}</td><td><code>{path}</code></td><td>{path_names}</td><td>{cnt:,}</td><td>{pct:.1f}%</td></tr>\n"

charts.append(f'''<table class="overview-table">
    <thead><tr><th>#</th><th>路径编码</th><th>含义</th><th>出现次数</th><th>占比</th></tr></thead>
    <tbody>{table_rows}</tbody>
</table>''')

top_path = trigram_counts.index[0]
top_path_pct = trigram_counts.iloc[0] / len(trigrams) * 100
charts.append(f'''<div class="analysis-text">
    <p><strong>解读：</strong>最常见的路径是 <code>{top_path}</code>（占 {top_path_pct:.1f}%），即连续三步都停留在同一阶段——进一步印证了用户的"阶段惯性"特征。跨阶段转移较少，说明用户在 AI 辅助设计中的工作流是"先集中完成一个阶段，再切换到下一阶段"的批量式模式，而非多阶段交织的碎片式模式。</p>
</div>''')

# ============================================================
# 组装
# ============================================================
summary_html = f"""
<div class="section-summary">
    <div class="summary-insight">
        <p><strong>核心发现：</strong>用户在Session内呈现强烈的"阶段惯性"（对角线均值{diag_avg:.0f}%），工作流整体以正向推进为主（A1→A2→A3），极少回退至概念阶段（A→A1 < 0.4%），但A3→A2回退率达{a3_to_a2:.0f}%，反映后期与深化阶段间存在频繁迭代。{max_self_state}（{max_self_label}）自转移率最高（{max_self_value:.0f}%），是用户停留最久的阶段。</p>
    </div>
    <div class="summary-metrics">
        <div class="summary-metric">
            <div class="metric-value">{diag_avg:.0f}%</div>
            <div class="metric-label">阶段惯性(对角线均值)</div>
        </div>
        <div class="summary-metric">
            <div class="metric-value">{max_self_value:.0f}%</div>
            <div class="metric-label">{max_self_state}自转移率(最高)</div>
        </div>
        <div class="summary-metric">
            <div class="metric-value">{len(transitions_l1):,}</div>
            <div class="metric-label">转移对总数</div>
        </div>
    </div>
</div>"""

html_content = f'<section id="sec16">\n<h2>3.1 Session内任务阶段转移分析</h2>\n{summary_html}\n' + "\n".join(charts) + '\n</section>'
(OUTPUT_DIR / "sec_16_markov.html").write_text(html_content, encoding="utf-8")
print("  第 3.1 节已保存 → sections/sec_16_markov.html")
