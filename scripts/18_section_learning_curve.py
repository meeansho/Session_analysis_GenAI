# -*- coding: utf-8 -*-
"""第3.3 节：用户学习曲线（按 Session 序号追踪行为演变）
修正生存偏差：选取 ≥12 Session 的固定队列用户，分5个等宽区间，
前4个区间所有用户完整覆盖，第5个区间标注实际人数。
"""

from pathlib import Path
import ast
import re
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

DATA_DIR = Path(__file__).parent.parent
OUTPUT_DIR = DATA_DIR / "sections"
OUTPUT_DIR.mkdir(exist_ok=True)

FF = "Microsoft YaHei, SimHei, PingFang SC, sans-serif"
FS_T = 18; FS_A = 13; FS_K = 11

# ============ 固定队列参数 ============
MIN_SESSIONS = 12  # 筛选阈值：用户至少有12个Session
BIN_LABELS = ["第1-3次", "第4-6次", "第7-9次", "第10-12次", "第13+次"]


def session_bin(n):
    """将session序号分入5个区间"""
    if n <= 3: return "第1-3次"
    elif n <= 6: return "第4-6次"
    elif n <= 9: return "第7-9次"
    elif n <= 12: return "第10-12次"
    else: return "第13+次"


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

# ============================================================
# 固定队列筛选：只分析有 ≥12 个 session 的用户
# ============================================================
user_sess_counts = sess.groupby("short_uid")["user_session_number"].max()
active_users = user_sess_counts[user_sess_counts >= MIN_SESSIONS].index
sess_active = sess[sess["short_uid"].isin(active_users)]
n_active_users = len(active_users)

print(f"  固定队列：{n_active_users} 位用户（≥{MIN_SESSIONS} Session）")

# 分桶
sess_active = sess_active.copy()
sess_active["session_bin"] = sess_active["user_session_number"].apply(session_bin)
sess_active["session_bin"] = pd.Categorical(sess_active["session_bin"], categories=BIN_LABELS, ordered=True)

# 每个 bin 的实际参与人数
bin_user_counts = sess_active.groupby("session_bin", observed=True)["short_uid"].nunique().reindex(BIN_LABELS).fillna(0).astype(int)

charts = []

# ============================================================
# 3.3.1 行为指标随使用经验的演变
# ============================================================
bin_stats = sess_active.groupby("session_bin", observed=True).agg(
    avg_rounds=("round_count", "mean"),
    avg_prompt_len=("avg_prompt_len", "mean"),
    avg_images=("avg_images", "mean"),
    avg_sim=("avg_sim", "mean"),
    n_sessions=("session_id", "count"),
).reindex(BIN_LABELS)

# 带人数的x轴标签
x_labels_with_n = [f"{b}\n(n={bin_user_counts[b]}人)" for b in BIN_LABELS]

charts.append(f'''<div class="analysis-text">
    <h3>3.3.1 行为指标随使用经验的演变</h3>
    <p>追踪 <strong>{n_active_users} 位固定队列用户</strong>（≥{MIN_SESSIONS}个Session）从第 1 个 Session 到后续 Session 的行为变化。
    分桶方案为每3次一个区间（1-3、4-6、7-9、10-12、13+），前4个区间（第1-12次）所有 {n_active_users} 位用户均完整覆盖，
    第5个区间（第13+次）仅含实际达到该序号的用户（{bin_user_counts.iloc[-1]}人），以消除生存偏差对趋势判断的干扰。</p>
</div>''')

# 多指标趋势图
fig = make_subplots(rows=2, cols=2, subplot_titles=[
    "平均轮次", "平均Prompt长度（字）", "平均图片数", "平均相邻相似度"
])

fig.add_trace(go.Scatter(x=x_labels_with_n, y=bin_stats["avg_rounds"].values, mode="lines+markers",
                         line=dict(color="#3B82F6", width=2), marker=dict(size=8)), row=1, col=1)
fig.add_trace(go.Scatter(x=x_labels_with_n, y=bin_stats["avg_prompt_len"].values, mode="lines+markers",
                         line=dict(color="#10B981", width=2), marker=dict(size=8)), row=1, col=2)
fig.add_trace(go.Scatter(x=x_labels_with_n, y=bin_stats["avg_images"].values, mode="lines+markers",
                         line=dict(color="#F59E0B", width=2), marker=dict(size=8)), row=2, col=1)
fig.add_trace(go.Scatter(x=x_labels_with_n, y=bin_stats["avg_sim"].values, mode="lines+markers",
                         line=dict(color="#EF4444", width=2), marker=dict(size=8)), row=2, col=2)

fig.update_layout(
    title=dict(text=f"行为指标随使用经验的变化趋势（固定队列 {n_active_users} 人）", font=dict(size=FS_T, family=FF)),
    font=dict(family=FF, size=FS_K),
    height=550, showlegend=False,
    margin=dict(l=60, r=40, t=100, b=60),
)
charts.append(fig.to_html(full_html=False, include_plotlyjs=False))

# 变化趋势判断 —— 仅基于前4个区间（所有人完整覆盖）
first_rounds = bin_stats["avg_rounds"].iloc[0]
fourth_rounds = bin_stats["avg_rounds"].iloc[3]  # 第10-12次
rounds_change = fourth_rounds - first_rounds
first_sim = bin_stats["avg_sim"].iloc[0]
fourth_sim = bin_stats["avg_sim"].iloc[3]
sim_change = fourth_sim - first_sim

charts.append(f'''<div class="analysis-text">
    <p><strong>趋势解读（基于前4个区间，{n_active_users}人完整覆盖）：</strong></p>
    <ul>
        <li><strong>轮次数：</strong>从第1-3次均{first_rounds:.1f}轮 → 第10-12次均{fourth_rounds:.1f}轮（{rounds_change:+.1f}轮）。{"轮次随经验增加而增加，说明用户学会了利用更多轮次来精细打磨。" if rounds_change > 2 else "轮次随经验增加而减少，说明用户逐步学会更精准地传达意图，减少无效迭代。" if rounds_change < -2 else "轮次变化不大，说明使用经验对迭代次数的影响有限。"}</li>
        <li><strong>相邻相似度：</strong>从{first_sim:.3f} → {fourth_sim:.3f}（{sim_change:+.3f}）。{"相似度升高，说明熟练用户更倾向于在同一方向上持续微调（策略更聚焦）。" if sim_change > 0.02 else "相似度降低，说明熟练用户每次指令变化更大（更自信地大幅调整）。" if sim_change < -0.02 else "相似度变化不明显。"}</li>
    </ul>
    <p style="color:#6b7280;font-size:12px;">注：第5个区间（第13+次，{bin_user_counts.iloc[-1]}人）因仅含部分用户的数据，图中展示但不纳入趋势结论。</p>
</div>''')

# ============================================================
# 3.3.2 标签使用随经验的变化
# ============================================================
charts.append(f'''<div class="analysis-text">
    <h3>3.3.2 标签使用策略随经验的变化</h3>
    <p>随着使用经验增加，用户的标签偏好是否发生变化？（同一固定队列 {n_active_users} 人）</p>
</div>''')

# A标签一级比例随经验变化
df_active = df[df["short_uid"].isin(active_users)].copy()
df_active["session_bin"] = df_active["user_session_number"].apply(session_bin)
df_active["session_bin"] = pd.Categorical(df_active["session_bin"], categories=BIN_LABELS, ordered=True)

# 每个bin内A标签分布
a_by_bin = []
for b in BIN_LABELS:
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

a_trend = pd.DataFrame(a_by_bin).set_index("bin").reindex(BIN_LABELS)

fig = go.Figure()
fig.add_trace(go.Scatter(x=x_labels_with_n, y=a_trend["A1"].values, mode="lines+markers",
                         name="A1 概念生成", line=dict(color="#F59E0B", width=2)))
fig.add_trace(go.Scatter(x=x_labels_with_n, y=a_trend["A2"].values, mode="lines+markers",
                         name="A2 方案深化", line=dict(color="#14B8A6", width=2)))
fig.add_trace(go.Scatter(x=x_labels_with_n, y=a_trend["A3"].values, mode="lines+markers",
                         name="A3 视觉后期", line=dict(color="#8B5CF6", width=2)))
layout(fig, f"A标签一级分类占比随使用经验的变化（固定队列 {n_active_users} 人）", xl="Session序号（分桶）", yl="占比 (%)", h=400)
charts.append(fig.to_html(full_html=False, include_plotlyjs=False))

# B标签使用随经验
b_by_bin = []
for b in BIN_LABELS:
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

b_trend = pd.DataFrame(b_by_bin).set_index("bin").reindex(BIN_LABELS)

fig = go.Figure()
fig.add_trace(go.Scatter(x=x_labels_with_n, y=b_trend["B1"].values, mode="lines+markers",
                         name="B1 纯语义", line=dict(color="#3B82F6", width=2)))
fig.add_trace(go.Scatter(x=x_labels_with_n, y=b_trend["B2"].values, mode="lines+markers",
                         name="B2 风格迁移", line=dict(color="#F59E0B", width=2)))
fig.add_trace(go.Scatter(x=x_labels_with_n, y=b_trend["B3"].values, mode="lines+markers",
                         name="B3 空间结构", line=dict(color="#EF4444", width=2)))
fig.add_trace(go.Scatter(x=x_labels_with_n, y=b_trend["B4"].values, mode="lines+markers",
                         name="B4 局部重绘", line=dict(color="#10B981", width=2)))
layout(fig, f"B标签一级分类占比随使用经验的变化（固定队列 {n_active_users} 人）", xl="Session序号（分桶）", yl="占比 (%)", h=400)
charts.append(fig.to_html(full_html=False, include_plotlyjs=False))

# 趋势解读 —— 基于前4个区间
a1_first = a_trend["A1"].iloc[0] if not a_trend["A1"].isna().all() else 0
a1_fourth = a_trend["A1"].iloc[3] if not a_trend["A1"].isna().all() else 0
b4_first = b_trend["B4"].iloc[0] if not b_trend["B4"].isna().all() else 0
b4_fourth = b_trend["B4"].iloc[3] if not b_trend["B4"].isna().all() else 0

charts.append(f'''<div class="analysis-text">
    <p><strong>趋势解读（基于前4个区间，{n_active_users}人完整覆盖）：</strong></p>
    <ul>
        <li><strong>A1（概念生成）：</strong>{a1_first:.1f}% → {a1_fourth:.1f}%（第1-3次 → 第10-12次）。{"占比下降——新用户初期更多做概念探索，熟练后转向具体的方案深化和视觉处理。" if a1_first - a1_fourth > 3 else "占比上升——熟练用户更敢于将 AI 用于创意生成阶段。" if a1_fourth - a1_first > 3 else "变化不大。"}</li>
        <li><strong>B4（局部重绘）：</strong>{b4_first:.1f}% → {b4_fourth:.1f}%（第1-3次 → 第10-12次）。{"占比上升——用户逐步学会使用圈选+重绘这一高级交互方式，说明存在明确的学习曲线。" if b4_fourth - b4_first > 3 else "占比下降——新用户初期依赖局部重绘，后期更多转向语义驱动。" if b4_first - b4_fourth > 3 else "变化不大。"}</li>
    </ul>
    <p style="color:#6b7280;font-size:12px;">注：第5个区间（第13+次，{bin_user_counts.iloc[-1]}人）因仅含部分用户数据，图中展示但不纳入趋势结论。</p>
</div>''')

charts.append(chart_note(
    f"固定队列法：选取有 ≥{MIN_SESSIONS} 个 Session 的用户（共 {n_active_users} 位），"
    f"前4个区间（第1-12次）所有用户均完整覆盖，确保分析主体一致。"
    f"各区间实际人数：" + "、".join([f"{b}={bin_user_counts[b]}人" for b in BIN_LABELS]) + "。"
))

# ============================================================
# 组装
# ============================================================
summary_html = f"""
<div class="section-summary">
    <div class="summary-insight">
        <p><strong>核心发现：</strong>追踪 {n_active_users} 位固定队列用户（≥{MIN_SESSIONS} Session）的使用历程，
        在前4个区间（第1-12次，分析主体一致）中发现：Session 平均轮次从 {first_rounds:.1f} → {fourth_rounds:.1f}（{rounds_change:+.1f}），
        相邻相似度从 {first_sim:.3f} → {fourth_sim:.3f}（{sim_change:+.3f}）。
        标签使用策略也随经验演变，揭示了用户从"新手探索"到"熟练精修"的成长路径。</p>
    </div>
    <div class="summary-metrics">
        <div class="summary-metric">
            <div class="metric-value">{n_active_users}</div>
            <div class="metric-label">固定队列人数</div>
        </div>
        <div class="summary-metric">
            <div class="metric-value">{rounds_change:+.1f}</div>
            <div class="metric-label">轮次变化(1-3→10-12)</div>
        </div>
    </div>
</div>"""

html_content = f'<section id="sec18">\n<h2>3.3 用户学习曲线</h2>\n{summary_html}\n' + "\n".join(charts) + '\n</section>'
(OUTPUT_DIR / "sec_18_learning_curve.html").write_text(html_content, encoding="utf-8")
print(f"  第 3.3 节已保存 → sections/sec_18_learning_curve.html")
print(f"  固定队列：{n_active_users}人，各区间人数：{dict(bin_user_counts)}")
