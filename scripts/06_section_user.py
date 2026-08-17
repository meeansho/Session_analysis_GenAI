# -*- coding: utf-8 -*-
"""
第 6 节：用户层面的 Session 分布
2 张图表：每用户 Session 数、每用户 Session 轮次；2 张深度统计表
"""

from pathlib import Path
import pandas as pd
import numpy as np
import plotly.graph_objects as go

DATA_DIR = Path(__file__).parent.parent
PROCESSED_DIR = DATA_DIR / "processed_data"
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

print("生成第 6 节: 用户层面的 Session 分布...")

df = pd.read_pickle(PROCESSED_DIR / "interactions.pkl")
users_df = pd.read_pickle(PROCESSED_DIR / "users.pkl")

def chart_note(text):
    return f'<div class="chart-note"><p><strong>数据处理：</strong>{text}</p></div>'

charts = []

# --- 6-1: 每用户 Session 数 ---
sess_per_user = users_df["session_count"]
mean_s, med_s = sess_per_user.mean(), sess_per_user.median()
max_s = int(sess_per_user.max())
charts.append(f'''<div class="analysis-text">
    <h3>1.6.1 用户 Session 分布</h3>
    <p>对 {len(users_df)} 位用户的 Session 数量和 Session 总轮次数进行描述性统计：</p>
    <ul>
        <li>每用户 Session 数：均值 {mean_s:.0f} 个，中位数 {med_s:.0f} 个，范围 {int(sess_per_user.min())}-{max_s} 个。</li>
    </ul>
    <p><strong>图6.1.1 结论：</strong>用户 Session 数呈明显的右偏和长尾分布，中位数仅 {med_s:.0f} 个，均值 {mean_s:.0f} 个。少数高频用户贡献了大部分 Session，多数用户活跃度较低。</p>
</div>''')
f1 = go.Figure()
f1.add_trace(go.Histogram(x=sess_per_user, xbins=dict(start=0, end=max_s, size=2),
    marker_color="#D97706", opacity=0.8))
f1.add_vline(x=mean_s, line_dash="dash", line_color="red", annotation_text=f"均值={mean_s:.0f}")
f1.add_vline(x=med_s, line_dash="dot", line_color="green", annotation_text=f"中位数={med_s:.0f}")
layout(f1, "图6.1.1: 每用户 Session 数量分布", "Session 数（个）", "用户数（人）")
f1.add_annotation(x=0.95, y=0.95, xref="paper", yref="paper", showarrow=False,
    text=f"均值={mean_s:.0f}<br>中位数={med_s:.0f}<br>最大={max_s}",
    font=dict(size=FS_N, family=FF), bgcolor="rgba(255,255,255,0.92)", bordercolor="#D4D4D4")
charts.append(f1.to_html(full_html=False, include_plotlyjs=False))
charts.append(chart_note(f"从 users 表提取 session_count 字段，按用户聚合统计每个用户参与的 Session 总数。共 {len(users_df)} 位用户。直方图分箱步长为 2 个 Session。"))

# --- 6-2: 每用户 Session 轮次 ---
inter_per_user = users_df["total_interactions"]
mean_i, med_i = inter_per_user.mean(), inter_per_user.median()
max_i = int(inter_per_user.max())
charts.append(f'''<div class="analysis-text">
    <p>每用户 Session 轮次（即用户在全部 Session 中的交互记录总数）：均值 {mean_i:.0f} 条，中位数 {med_i:.0f} 条，范围 {int(inter_per_user.min())}-{max_i} 条。</p>
    <p><strong>图6.1.2 结论：</strong>用户 Session 轮次同样呈显著右偏分布，均值 {mean_i:.0f} 条约为中位数 {med_i:.0f} 条的 {mean_i/med_i:.1f} 倍。少量高活跃用户拉高了整体均值，与 Session 数量的分布模式一致。</p>
</div>''')
f2 = go.Figure()
f2.add_trace(go.Histogram(x=inter_per_user, xbins=dict(start=0, end=max_i, size=10),
    marker_color="#FCD34D", opacity=0.8))
f2.add_vline(x=mean_i, line_dash="dash", line_color="red", annotation_text=f"均值={mean_i:.0f}")
f2.add_vline(x=med_i, line_dash="dot", line_color="green", annotation_text=f"中位数={med_i:.0f}")
layout(f2, "图6.1.2: 每用户 Session 轮次分布", "Session 轮次（次）", "用户数（人）")
f2.add_annotation(x=0.95, y=0.95, xref="paper", yref="paper", showarrow=False,
    text=f"均值={mean_i:.0f}<br>中位数={med_i:.0f}<br>最大={max_i}",
    font=dict(size=FS_N, family=FF), bgcolor="rgba(255,255,255,0.92)", bordercolor="#D4D4D4")
charts.append(f2.to_html(full_html=False, include_plotlyjs=False))
charts.append(chart_note(f"从 users 表提取 total_interactions 字段，即用户在所有 Session 中的交互记录总数（Session 总轮次）。直方图分箱步长为 10 次。"))

# --- 6.2 用户交互深度统计 ---
user_depth = df.groupby("short_uid").agg(
    total_chars=("prompt_len", "sum"),
    avg_prompt_len=("prompt_len", "mean"),
).reset_index()
user_depth = user_depth.merge(users_df[["short_uid", "session_count"]], on="short_uid")
user_depth["avg_chars_per_session"] = user_depth["total_chars"] / user_depth["session_count"]

# 用户每 Session 平均字数 —— 分箱
session_depth_bins = [0, 200, 500, 1000, 2000, 5000, 100000]
session_depth_labels = ["≤200", "201-500", "501-1K", "1K-2K", "2K-5K", "5K+"]
sd_binned = pd.cut(user_depth["avg_chars_per_session"], bins=session_depth_bins, labels=session_depth_labels, right=True, include_lowest=True)
sd_counts = sd_binned.value_counts().sort_index()
sd_table_rows = ""
for label in session_depth_labels:
    cnt = sd_counts.get(label, 0)
    pct = cnt / len(user_depth) * 100
    sd_table_rows += f"<tr><td>{label} 字</td><td>{cnt}</td><td>{pct:.1f}%</td></tr>\n"
sd_mean_val = user_depth["avg_chars_per_session"].mean()
sd_med_val = user_depth["avg_chars_per_session"].median()

# 用户每 Prompt 平均字数 —— 分箱
prompt_depth_bins = [0, 50, 80, 120, 200, 1000]
prompt_depth_labels = ["≤50", "51-80", "81-120", "121-200", "200+"]
pd_binned = pd.cut(user_depth["avg_prompt_len"], bins=prompt_depth_bins, labels=prompt_depth_labels, right=True, include_lowest=True)
pd_counts = pd_binned.value_counts().sort_index()
pd_table_rows = ""
for label in prompt_depth_labels:
    cnt = pd_counts.get(label, 0)
    pct = cnt / len(user_depth) * 100
    pd_table_rows += f"<tr><td>{label} 字</td><td>{cnt}</td><td>{pct:.1f}%</td></tr>\n"
pd_mean_val = user_depth["avg_prompt_len"].mean()
pd_med_val = user_depth["avg_prompt_len"].median()

charts.append(f'''<div class="analysis-text">
    <h3>1.6.2 用户交互深度分布</h3>
    <p>交互深度从两个维度衡量用户文本交互量：<strong>每 Session 平均字数</strong>（用户总 Prompt 字数 / Session 数）和<strong>每 Prompt 平均字数</strong>（用户所有 Prompt 字数的均值）。前者反映用户在每个 Session 中的文本投入强度，后者反映用户单次 Prompt 的精细程度。</p>
    <p>分箱采用对数等距原则，与 Prompt 及 Session 章节的阈值体系保持一致，确保各区间在分布形态上的可比性。</p>

    <h4>用户每 Session 平均字数</h4>
    <p>均值 {sd_mean_val:.0f} 字，中位数 {sd_med_val:.0f} 字，范围 {int(user_depth["avg_chars_per_session"].min())}-{int(user_depth["avg_chars_per_session"].max()):,} 字。</p>
    <table class="overview-table">
        <thead><tr><th>区间</th><th>用户数</th><th>占比</th></tr></thead>
        <tbody>{sd_table_rows}</tbody>
    </table>

    <h4>用户每 Prompt 平均字数</h4>
    <p>均值 {pd_mean_val:.0f} 字，中位数 {pd_med_val:.0f} 字，范围 {int(user_depth["avg_prompt_len"].min())}-{int(user_depth["avg_prompt_len"].max())} 字。</p>
    <table class="overview-table">
        <thead><tr><th>区间</th><th>用户数</th><th>占比</th></tr></thead>
        <tbody>{pd_table_rows}</tbody>
    </table>
    <p>两个维度的分布均呈右偏，大部分用户集中在中等深度区间，少数用户表现出极高或极低的文本投入强度，反映了设计师群体内部在文本交互深度上的显著差异。</p>
</div>''')

# 章节摘要
summary_html = f"""
<div class="section-summary">
    <div class="summary-insight">
        <p><strong>核心发现：</strong>用户参与度呈明显的右偏和长尾分布——中位用户仅参与 {med_s:.0f} 个 Session、产生 {med_i:.0f} 次交互轮次，而少数高活跃用户贡献了绝大部分活动量。交互深度方面，用户每 Session 平均字数中位数 {sd_med_val:.0f} 字、每 Prompt 平均字数中位数 {pd_med_val:.0f} 字，同样呈现显著个体差异。</p>
    </div>
    <div class="summary-metrics">
        <div class="summary-metric">
            <div class="metric-value">{len(users_df)}</div>
            <div class="metric-label">用户总数</div>
        </div>
        <div class="summary-metric">
            <div class="metric-value">{med_s:.0f}</div>
            <div class="metric-label">中位 Session</div>
        </div>
        <div class="summary-metric">
            <div class="metric-value">{med_i:.0f}</div>
            <div class="metric-label">中位轮次</div>
        </div>
        <div class="summary-metric">
            <div class="metric-value">{sd_med_val:.0f}</div>
            <div class="metric-label">中位Session深度</div>
        </div>
    </div>
</div>"""

html = f'<section id="sec6">\n<h2>1.6 用户参与度分析</h2>\n{summary_html}\n' + "\n".join(charts) + '\n</section>'
(OUTPUT_DIR / "sec_06_user.html").write_text(html, encoding="utf-8")
print("第 6 节已保存")
