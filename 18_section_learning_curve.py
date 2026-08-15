# -*- coding: utf-8 -*-
"""第3.3 节：用户学习曲线（按 Session 序号追踪行为演变）"""

from pathlib import Path
import ast
import re
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

DATA_DIR = Path(__file__).parent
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


print("正在生成第 3.3 节：用户学习曲线...")

# ============================================================
# 读取数据
# ============================================================
df = pd.read_excel(DATA_DIR / "全量数据_ABCD_全类全量复核订正版_人工抽检订正合并版.xlsx")


def split_tags(raw):
    if pd.isna(raw):
        return []
    return [t.strip() for t in str(raw).split(",") if t.strip()]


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

# 按 session 聚合
sess = df.groupby("session_id").agg(
    short_uid=("short_uid", "first"),
    user_session_number=("user_session_number", "first"),
    round_count=("original_row_index", "count"),
    avg_prompt_len=("prompt_len", "mean"),
    avg_images=("image_count", "mean"),
    avg_sim=("prompt_similarity_to_previous", "mean"),
    avg_gen_time=("generation_time", "mean"),
).reset_index()

# 只分析有 >=5 个 session 的用户（否则看不出趋势）
user_sess_counts = sess["short_uid"].value_counts()
active_users = user_sess_counts[user_sess_counts >= 5].index
sess_active = sess[sess["short_uid"].isin(active_users)]
n_active_users = len(active_users)

# 将 user_session_number 分桶：1, 2-3, 4-6, 7-10, 11-20, 21+
def session_bin(n):
    if n == 1: return "第1次"
    elif n <= 3: return "第2-3次"
    elif n <= 6: return "第4-6次"
    elif n <= 10: return "第7-10次"
    elif n <= 20: return "第11-20次"
    else: return "第21+次"

bin_order = ["第1次", "第2-3次", "第4-6次", "第7-10次", "第11-20次", "第21+次"]
sess_active["session_bin"] = sess_active["user_session_number"].apply(session_bin)
sess_active["session_bin"] = pd.Categorical(sess_active["session_bin"], categories=bin_order, ordered=True)

charts = []

# ============================================================
# 3.3.1 轮次数随使用经验的变化
# ============================================================
bin_stats = sess_active.groupby("session_bin", observed=True).agg(
    avg_rounds=("round_count", "mean"),
    avg_prompt_len=("avg_prompt_len", "mean"),
    avg_images=("avg_images", "mean"),
    avg_sim=("avg_sim", "mean"),
    n_sessions=("session_id", "count"),
).reindex(bin_order)

charts.append(f'''<div class="analysis-text">
    <h3>3.3.1 行为指标随使用经验的演变</h3>
    <p>追踪 {n_active_users} 位活跃用户（≥5个Session）从第 1 个 Session 到后续 Session 的行为变化，观察是否存在"学习效应"。</p>
</div>''')

# 多指标趋势图
fig = make_subplots(rows=2, cols=2, subplot_titles=[
    "平均轮次", "平均Prompt长度（字）", "平均图片数", "平均相邻相似度"
])
x_labels = bin_order

fig.add_trace(go.Scatter(x=x_labels, y=bin_stats["avg_rounds"].values, mode="lines+markers",
                         line=dict(color="#3B82F6", width=2), marker=dict(size=8)), row=1, col=1)
fig.add_trace(go.Scatter(x=x_labels, y=bin_stats["avg_prompt_len"].values, mode="lines+markers",
                         line=dict(color="#10B981", width=2), marker=dict(size=8)), row=1, col=2)
fig.add_trace(go.Scatter(x=x_labels, y=bin_stats["avg_images"].values, mode="lines+markers",
                         line=dict(color="#F59E0B", width=2), marker=dict(size=8)), row=2, col=1)
fig.add_trace(go.Scatter(x=x_labels, y=bin_stats["avg_sim"].values, mode="lines+markers",
                         line=dict(color="#EF4444", width=2), marker=dict(size=8)), row=2, col=2)

fig.update_layout(
    title=dict(text="行为指标随使用经验（Session序号）的变化趋势", font=dict(size=FS_T, family=FF)),
    font=dict(family=FF, size=FS_K),
    height=550, showlegend=False,
    margin=dict(l=60, r=40, t=100, b=60),
)
charts.append(fig.to_html(full_html=False, include_plotlyjs=False))

# 变化趋势判断
first_rounds = bin_stats["avg_rounds"].iloc[0]
last_rounds = bin_stats["avg_rounds"].iloc[-1]
rounds_change = last_rounds - first_rounds
first_sim = bin_stats["avg_sim"].iloc[0]
last_sim = bin_stats["avg_sim"].iloc[-1]
sim_change = last_sim - first_sim

charts.append(f'''<div class="analysis-text">
    <p><strong>趋势解读：</strong></p>
    <ul>
        <li><strong>轮次数：</strong>从第1次Session均{first_rounds:.1f}轮 → 第21+次均{last_rounds:.1f}轮（{rounds_change:+.1f}轮）。{"轮次随经验增加而增加，说明用户学会了利用更多轮次来精细打磨。" if rounds_change > 2 else "轮次随经验增加而减少，说明用户逐步学会更精准地传达意图，减少无效迭代。" if rounds_change < -2 else "轮次变化不大，说明使用经验对迭代次数的影响有限。"}</li>
        <li><strong>相邻相似度：</strong>从{first_sim:.3f} → {last_sim:.3f}（{sim_change:+.3f}）。{"相似度升高，说明熟练用户更倾向于在同一方向上持续微调（策略更聚焦）。" if sim_change > 0.02 else "相似度降低，说明熟练用户每次指令变化更大（更自信地大幅调整）。" if sim_change < -0.02 else "相似度变化不明显。"}</li>
    </ul>
</div>''')

# ============================================================
# 3.3.2 标签使用随经验的变化
# ============================================================
charts.append('''<div class="analysis-text">
    <h3>3.3.2 标签使用策略随经验的变化</h3>
    <p>随着使用经验增加，用户的标签偏好是否发生变化？</p>
</div>''')

# A标签一级比例随经验变化
def get_a_l1_set(raw):
    tags = split_tags(raw)
    return set(t[:2] for t in tags if t.startswith("A"))

df_active = df[df["short_uid"].isin(active_users)].copy()
df_active["session_bin"] = df_active["user_session_number"].apply(session_bin)
df_active["session_bin"] = pd.Categorical(df_active["session_bin"], categories=bin_order, ordered=True)

# 每个bin内A标签分布
a_by_bin = []
for b in bin_order:
    sub = df_active[df_active["session_bin"] == b]
    a_tags = sub["任务阶段A"].apply(split_tags).explode()
    a_formal = a_tags[a_tags.str.match(r"^A\d")]
    if len(a_formal) > 0:
        def to_l1(t):
            if t.startswith("A1"): return "A1"
            elif t.startswith("A2"): return "A2"
            elif t.startswith("A3"): return "A3"
            return None
        l1_pct = a_formal.map(to_l1).value_counts(normalize=True) * 100
        a_by_bin.append({"bin": b, "A1": l1_pct.get("A1", 0), "A2": l1_pct.get("A2", 0), "A3": l1_pct.get("A3", 0)})

a_trend = pd.DataFrame(a_by_bin).set_index("bin").reindex(bin_order)

fig = go.Figure()
fig.add_trace(go.Scatter(x=bin_order, y=a_trend["A1"].values, mode="lines+markers",
                         name="A1 概念生成", line=dict(color="#F59E0B", width=2)))
fig.add_trace(go.Scatter(x=bin_order, y=a_trend["A2"].values, mode="lines+markers",
                         name="A2 方案深化", line=dict(color="#14B8A6", width=2)))
fig.add_trace(go.Scatter(x=bin_order, y=a_trend["A3"].values, mode="lines+markers",
                         name="A3 视觉后期", line=dict(color="#8B5CF6", width=2)))
layout(fig, "A标签一级分类占比随使用经验的变化", xl="Session序号（分桶）", yl="占比 (%)", h=400)
charts.append(fig.to_html(full_html=False, include_plotlyjs=False))

# B标签使用随经验
b_by_bin = []
for b in bin_order:
    sub = df_active[df_active["session_bin"] == b]
    b_tags = sub["干预通道B"].apply(split_tags).explode()
    b_formal = b_tags[b_tags.str.match(r"^[Bb]\d")]
    if len(b_formal) > 0:
        def to_bl1(t):
            if t.startswith("B1"): return "B1"
            elif t.startswith("B2"): return "B2"
            elif t.startswith("B3"): return "B3"
            elif t.upper() == "B4": return "B4"
            return None
        bl1_pct = b_formal.map(to_bl1).value_counts(normalize=True) * 100
        b_by_bin.append({"bin": b, "B1": bl1_pct.get("B1", 0), "B2": bl1_pct.get("B2", 0),
                         "B3": bl1_pct.get("B3", 0), "B4": bl1_pct.get("B4", 0)})

b_trend = pd.DataFrame(b_by_bin).set_index("bin").reindex(bin_order)

fig = go.Figure()
fig.add_trace(go.Scatter(x=bin_order, y=b_trend["B1"].values, mode="lines+markers",
                         name="B1 纯语义", line=dict(color="#3B82F6", width=2)))
fig.add_trace(go.Scatter(x=bin_order, y=b_trend["B2"].values, mode="lines+markers",
                         name="B2 风格迁移", line=dict(color="#F59E0B", width=2)))
fig.add_trace(go.Scatter(x=bin_order, y=b_trend["B3"].values, mode="lines+markers",
                         name="B3 空间结构", line=dict(color="#EF4444", width=2)))
fig.add_trace(go.Scatter(x=bin_order, y=b_trend["B4"].values, mode="lines+markers",
                         name="B4 局部重绘", line=dict(color="#10B981", width=2)))
layout(fig, "B标签一级分类占比随使用经验的变化", xl="Session序号（分桶）", yl="占比 (%)", h=400)
charts.append(fig.to_html(full_html=False, include_plotlyjs=False))

# 趋势解读
a1_first = a_trend["A1"].iloc[0] if not a_trend["A1"].isna().all() else 0
a1_last = a_trend["A1"].iloc[-1] if not a_trend["A1"].isna().all() else 0
b4_first = b_trend["B4"].iloc[0] if not b_trend["B4"].isna().all() else 0
b4_last = b_trend["B4"].iloc[-1] if not b_trend["B4"].isna().all() else 0

charts.append(f'''<div class="analysis-text">
    <p><strong>趋势解读：</strong></p>
    <ul>
        <li><strong>A1（概念生成）：</strong>{a1_first:.1f}% \u2192 {a1_last:.1f}%。{"占比下降——新用户初期更多做概念探索，熟练后转向具体的方案深化和视觉处理。" if a1_first - a1_last > 3 else "占比上升——熟练用户更敢于将 AI 用于创意生成阶段。" if a1_last - a1_first > 3 else "变化不大。"}</li>
        <li><strong>B4（局部重绘）：</strong>{b4_first:.1f}% \u2192 {b4_last:.1f}%。{"占比上升——用户逐步学会使用圈选+重绘这一高级交互方式，说明存在明确的学习曲线。" if b4_last - b4_first > 3 else "占比下降——新用户初期依赖局部重绘，后期更多转向语义驱动。" if b4_first - b4_last > 3 else "变化不大。"}</li>
    </ul>
</div>''')

charts.append(chart_note(f"仅分析有 ≥5 个 Session 的活跃用户（共 {n_active_users} 位），排除样本不足的低频用户。Session 序号按用户的第 N 个 Session 分桶统计。"))

# ============================================================
# 组装
# ============================================================
summary_html = f"""
<div class="section-summary">
    <div class="summary-insight">
        <p><strong>核心发现：</strong>追踪 {n_active_users} 位活跃用户的使用历程，发现随经验增加：Session 平均轮次从 {first_rounds:.1f} → {last_rounds:.1f}（{rounds_change:+.1f}），相邻相似度从 {first_sim:.3f} → {last_sim:.3f}（{sim_change:+.3f}）。标签使用策略也随经验演变，揭示了用户从"新手探索"到"熟练精修"的成长路径。</p>
    </div>
    <div class="summary-metrics">
        <div class="summary-metric">
            <div class="metric-value">{n_active_users}</div>
            <div class="metric-label">活跃用户数</div>
        </div>
        <div class="summary-metric">
            <div class="metric-value">{rounds_change:+.1f}</div>
            <div class="metric-label">轮次变化</div>
        </div>
    </div>
</div>"""

html_content = f'<section id="sec18">\n<h2>3.3 用户学习曲线</h2>\n{summary_html}\n' + "\n".join(charts) + '\n</section>'
(OUTPUT_DIR / "sec_18_learning_curve.html").write_text(html_content, encoding="utf-8")
print("  第 3.3 节已保存 → sections/sec_18_learning_curve.html")
