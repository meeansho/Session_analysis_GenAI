# -*- coding: utf-8 -*-
"""
第 3 节：Session 整体特征分析
图表：轮次直方图、轮次箱线图、深度直方图、成功/失败环形图
      长度分类以表格形式展示
"""

from pathlib import Path
import html
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from scipy import stats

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

print("生成第 3 节: Session 整体特征分析...")

df = pd.read_pickle(PROCESSED_DIR / "interactions.pkl")
sessions_df = pd.read_pickle(PROCESSED_DIR / "sessions.pkl")

# ============================================================
# 轮次统计
# ============================================================
round_counts = sessions_df["round_count"]
mean_r, med_r, std_r = round_counts.mean(), round_counts.median(), round_counts.std()
skew_r, kurt_r = stats.skew(round_counts), stats.kurtosis(round_counts)
q1_r, q3_r = round_counts.quantile(0.25), round_counts.quantile(0.75)
iqr_r = q3_r - q1_r
max_r = int(round_counts.max())

bin_counts = sessions_df["round_bin"].value_counts().sort_index()

# ============================================================
# Session 深度（总 Prompt 字数）统计
# ============================================================
depth = df.groupby("session_id")["prompt_len"].sum()
mean_d, med_d, std_d = depth.mean(), depth.median(), depth.std()
skew_d, kurt_d = stats.skew(depth), stats.kurtosis(depth)
q1_d, q3_d = depth.quantile(0.25), depth.quantile(0.75)
iqr_d = q3_d - q1_d
min_d, max_d = int(depth.min()), int(depth.max())

success_count = int(df["success"].sum())
fail_count = len(df) - success_count

def chart_note(text):
    return f'<div class="chart-note"><p><strong>数据处理：</strong>{text}</p></div>'

charts = []

# ============================================================
# 3-1: Session 轮次直方图（对数分箱柱状图）
# ============================================================
charts.append(f'''<div class="analysis-text">
    <h3>1.3.1 Session 轮次分布</h3>
    <p>对全部 {len(sessions_df)} 个 Session 的轮次数（每 Session 包含的交互次数）进行描述性统计：</p>
    <ul>
        <li><strong>集中趋势</strong>：均值 {mean_r:.0f} 轮，中位数 {med_r:.0f} 轮。均值显著大于中位数，表明数据存在右偏分布。</li>
        <li><strong>离散程度</strong>：标准差 {std_r:.1f} 轮，四分位距 IQR = {iqr_r:.0f} 轮（Q1 = {q1_r:.0f}，Q3 = {q3_r:.0f}）。</li>
        <li><strong>范围</strong>：最小 1 轮，最大 {max_r} 轮。</li>
        <li><strong>分布形态</strong>：偏度 = {skew_r:.2f}（正偏/右偏），峰度 = {kurt_r:.2f}，分布明显偏离正态，呈右偏长尾（见图3.1.2 箱线图）。</li>
    </ul>
    <p><strong>图3.1.1 结论：</strong>Session 轮次分布呈显著右偏态，近六成 Session 集中在 1-5 轮，均值（{mean_r:.0f}）远高于中位数（{med_r:.0f}）。长尾部分：少数 Session 超过 100 轮，与典型短 Session 形成数量级差异。</p>
</div>''')
f1 = go.Figure()
round_bins = [1, 2, 5, 10, 20, 50, 100, 200]
round_bin_labels = ["1-2", "3-5", "6-10", "11-20", "21-50", "51-100", "101-186"]
round_binned = pd.cut(round_counts, bins=round_bins, labels=round_bin_labels, right=True, include_lowest=True)
round_bin_counts = round_binned.value_counts().sort_index()
f1.add_trace(go.Bar(x=round_bin_counts.index.tolist(), y=round_bin_counts.values,
    text=[f"{v} ({v/len(sessions_df)*100:.1f}%)" for v in round_bin_counts.values],
    textposition="outside", marker_color="#8B5CF6", opacity=0.8))
layout(f1, "图3.1.1: Session 轮次分布", "轮次区间（每 Session 交互次数）", "频数")
f1.update_traces(textfont=dict(family=FF, size=FS_N))
f1.add_annotation(x=0.95, y=0.95, xref="paper", yref="paper", showarrow=False,
    text=f"N={len(round_counts)}<br>均值={mean_r:.0f}<br>中位数={med_r:.0f}<br>标准差={std_r:.1f}<br>偏度={skew_r:.2f}<br>峰度={kurt_r:.2f}",
    font=dict(size=FS_N, family=FF), bgcolor="rgba(255,255,255,0.92)", bordercolor="#D4D4D4")
charts.append(f1.to_html(full_html=False, include_plotlyjs=False))
charts.append(chart_note("从 sessions 表提取 round_count 字段。因轮次分布严重右偏（min=1, max=186），采用对数间距分箱（[1, 2, 5, 10, 20, 50, 100, 200]），避免线性分箱导致数据堆积在低值区间。分箱后以柱状图呈现。"))

# 图3.1.2: Session 轮次箱线图（分位数与离群点）
fb_r = go.Figure()
fb_r.add_trace(go.Box(x=round_counts, name="轮次", orientation="h",
    marker_color="#8B5CF6", boxmean=True, line=dict(width=1.5)))
layout(fb_r, "图3.1.2: Session 轮次箱线图", "轮次数（每 Session 交互次数）", "", h=320)
fb_r.update_yaxes(showticklabels=False)
charts.append(fb_r.to_html(full_html=False, include_plotlyjs=False))
charts.append(chart_note(f"箱线图展示轮次分布的中位数（{med_r:.0f}）、四分位距（Q1={q1_r:.0f}，Q3={q3_r:.0f}）及离群点：箱体被压缩在低值区、右侧出现大量离群点，直观印证轮次分布的右偏与长尾特征。虚线为均值（{mean_r:.1f}）。"))

# ============================================================
# 3-2: Session 深度直方图（对数分箱柱状图）
# ============================================================
charts.append(f'''<div class="analysis-text">
    <h3>1.3.2 Session 深度分布</h3>
    <p>Session 深度定义为每个 Session 内所有交互的 Prompt 字数之和，反映该 Session 的文本交互总量：</p>
    <ul>
        <li><strong>集中趋势</strong>：均值 {mean_d:.0f} 字，中位数 {med_d:.0f} 字。</li>
        <li><strong>离散程度</strong>：标准差 {std_d:.0f} 字，四分位距 IQR = {iqr_d:.0f} 字（Q1 = {q1_d:.0f}，Q3 = {q3_d:.0f}）。</li>
        <li><strong>范围</strong>：最小 {min_d} 字，最大 {max_d:,} 字。</li>
        <li><strong>分布形态</strong>：偏度 = {skew_d:.2f}（正偏/右偏），峰度 = {kurt_d:.2f}，分布严重偏离正态。</li>
    </ul>
    <p><strong>图3.2.1 结论：</strong>Session 深度（总 Prompt 字数）同样呈显著右偏分布，均值 {mean_d:.0f} 字约为中位数 {med_d:.0f} 字的 {mean_d/med_d:.1f} 倍。大部分 Session 总字数在数百至数千字之间，少数超长 Session 可达 {max_d:,} 字。</p>
</div>''')
fd = go.Figure()
depth_pos = depth[depth > 0]
depth_bins = [1, 100, 300, 1000, 3000, 10000, 30000, 100000, 300000]
depth_bin_labels = ["1-100", "101-300", "301-1K", "1K-3K", "3K-10K", "10K-30K", "30K-100K", "100K+"]
depth_binned = pd.cut(depth_pos, bins=depth_bins, labels=depth_bin_labels, right=True, include_lowest=True)
depth_bin_counts = depth_binned.value_counts().sort_index()
fd.add_trace(go.Bar(x=depth_bin_counts.index.tolist(), y=depth_bin_counts.values,
    text=[f"{v}" for v in depth_bin_counts.values],
    textposition="outside", marker_color="#7C3AED", opacity=0.8))
layout(fd, "图3.2.1: Session 深度分布", "Session 总 Prompt 字数区间", "频数")
fd.update_traces(textfont=dict(family=FF, size=FS_N))
fd.add_annotation(x=0.95, y=0.95, xref="paper", yref="paper", showarrow=False,
    text=f"N={len(depth_pos)}<br>均值={mean_d:.0f}<br>中位数={med_d:.0f}<br>标准差={std_d:.0f}<br>偏度={skew_d:.2f}<br>峰度={kurt_d:.2f}",
    font=dict(size=FS_N, family=FF), bgcolor="rgba(255,255,255,0.92)", bordercolor="#D4D4D4")
charts.append(fd.to_html(full_html=False, include_plotlyjs=False))
charts.append(chart_note("Session 深度同样呈严重右偏分布，采用对数间距分箱（[1, 100, 300, 1K, 3K, 10K, 30K, 100K, 300K]）以均衡展示各区间。排除深度为 0 的 Session。"))

# ============================================================
# 3-3: Session 长度分类（表格）
# ============================================================
# 构建表格行
bin_order = ["极短 (1-5轮)", "短 (6-15轮)", "中 (16-30轮)", "长 (31-60轮)", "超长 (61+轮)"]
bin_ranges = ["1-5 轮", "6-15 轮", "16-30 轮", "31-60 轮", "61+ 轮"]
table_rows = ""
for i, k in enumerate(bin_order):
    cnt = bin_counts.get(k, 0)
    pct = cnt / len(sessions_df) * 100
    table_rows += f"<tr><td>{['极短','短','中等','长','超长'][i]}</td><td>{bin_ranges[i]}</td><td>{cnt}</td><td>{pct:.1f}%</td></tr>\n"

total_15 = (bin_counts.get("极短 (1-5轮)", 0) + bin_counts.get("短 (6-15轮)", 0))
charts.append(f'''<div class="analysis-text">
    <h3>1.3.3 Session 长度分类</h3>
    <p>Session 轮次分布呈显著右偏，采用<strong>对数等距分箱法</strong>将 Session 按轮次数划分为五个类别。分箱阈值基于几何级数（约 2-3 倍倍增）：1 轮为起点，阈值依次取 ~2<sup>2</sup>（≈5）、~2<sup>4</sup>（≈16）、~2<sup>5</sup>（≈32）进行划分，各区间覆盖的对数刻度宽度大致相等。该方法避免了线性等距分箱在右偏分布中低值区间过于细碎、高值区间过于粗糙的问题，是一种适合重尾（右偏）分布的标准分类策略。</p>
    <table class="overview-table">
        <thead><tr><th>分类</th><th>轮次范围</th><th>Session 数</th><th>占比</th></tr></thead>
        <tbody>{table_rows}</tbody>
    </table>
    <p>{total_15/len(sessions_df)*100:.1f}% 的 Session 集中在 15 轮以内，为主要交互模式；超长 Session（61+ 轮）数量虽少，但对总交互量贡献显著。</p>
</div>''')

# ============================================================
# 3-4: 成功/失败环形图
# ============================================================
charts.append(f'''<div class="analysis-text">
    <h3>1.3.4 交互成功率</h3>
    <p>全部 {len(df)} 条交互中，成功 {success_count} 条（{df['success'].mean()*100:.1f}%），失败 {fail_count} 条（{fail_count/len(df)*100:.1f}%）。</p>
    <p><strong>图3.4.1 结论：</strong>交互成功率为 {df['success'].mean()*100:.1f}%（{success_count}/{len(df)}），失败请求仅占 {fail_count/len(df)*100:.1f}%，系统整体响应稳定性较高。</p>
</div>''')
f7 = go.Figure()
f7.add_trace(go.Pie(labels=["成功", "失败"], values=[success_count, fail_count],
    hole=0.55, marker_colors=["#8B5CF6", "#D4D4D4"],
    textinfo="label+percent+value", textfont=dict(family=FF, size=14)))
layout(f7, "图3.4.1: 交互请求成功/失败比例")
charts.append(f7.to_html(full_html=False, include_plotlyjs=False))
charts.append(chart_note(f"基于原始 success 字段（布尔值）统计成功/失败比例。共 {len(df)} 条交互记录。"))

# --- 异常案例分析 ---
# 轮次异常（top 3）
top_rounds = sessions_df.nlargest(3, "round_count")[["session_id", "round_count"]]
# 深度异常（top 3）
top_depth = depth.nlargest(3).reset_index()
top_depth.columns = ["session_id", "total_chars"]
# 持续时间异常（top 3 多轮）
st = df.groupby("session_id").agg(
    dur_first=("timestamp", "min"), dur_last=("timestamp", "max"),
    dur_rounds=("timestamp", "count")
).reset_index()
st["dur_first"] = pd.to_datetime(st["dur_first"])
st["dur_last"] = pd.to_datetime(st["dur_last"])
st["dur_hours"] = (st["dur_last"] - st["dur_first"]).dt.total_seconds() / 3600
top_dur = st[st["dur_rounds"] > 1].nlargest(3, "dur_hours")[
    ["session_id", "dur_rounds", "dur_hours"]
]

def build_outlier_card(sid, metric_label, metric_value, extra_info=""):
    """从 df 提取 session 上下文，构建一张异常案例卡片"""
    sdf = df[df["session_id"] == sid].sort_values("timestamp")
    n = len(sdf)
    times = pd.to_datetime(sdf["timestamp"])
    t_range = f"{times.min().strftime('%m-%d %H:%M')} ~ {times.max().strftime('%m-%d %H:%M')}"
    imgs = sdf["image_count"].sum()
    total_ch = sdf["prompt_len"].sum()
    uid = sid.split("__")[0]

    # 取前 3 轮 + 后 2 轮（如果轮次够多）
    if n <= 5:
        show_idx = list(range(n))
    else:
        show_idx = [0, 1, 2] + [n - 2, n - 1]
    excerpt_parts = []
    for i in show_idx:
        row = sdf.iloc[i]
        lbl = f"第{i+1}轮" if i < 3 or n <= 5 else f"... 第{i+1}轮"
        full_text = str(row["prompt_text"]) if pd.notna(row["prompt_text"]) else ""
        if full_text and len(full_text) > 120:
            disp = html.escape(full_text[:120]) + "..."
            tooltip = f'<span class="ex-tooltip">{html.escape(full_text)}</span>'
        elif full_text:
            disp = html.escape(full_text)
            tooltip = ""
        else:
            disp = "(Prompt 缺失)"
            tooltip = ""
        excerpt_parts.append(f'<span class="ex-round">{lbl}</span><span class="ex-text">{disp}{tooltip}</span>')
    excerpt_html = "\n".join(excerpt_parts)

    return f'''<div class="outlier-card">
    <div class="oc-header">
        <code class="oc-sid">{sid}</code>
        <span class="oc-metric">{metric_label}: <strong>{metric_value}</strong></span>
    </div>
    <div class="oc-meta">用户: {uid} | 时间: {t_range} | 图片: {imgs} 张 | 总字数: {total_ch} 字{extra_info}</div>
    <div class="oc-excerpts">{excerpt_html}</div>
</div>'''

round_cards = "\n".join(
    build_outlier_card(r["session_id"], "轮次", f'{int(r["round_count"])} 轮')
    for _, r in top_rounds.iterrows()
)
depth_cards = "\n".join(
    build_outlier_card(r["session_id"], "深度", f'{int(r["total_chars"]):,} 字')
    for _, r in top_depth.iterrows()
)
dur_cards = "\n".join(
    build_outlier_card(
        r["session_id"], "持续时长",
        f'{r["dur_hours"]:.0f} 小时',
        f' | 轮次: {int(r["dur_rounds"])} 轮'
    )
    for _, r in top_dur.iterrows()
)

outlier_html = f'''<div class="analysis-text">
<h3>1.3.5 异常案例分析</h3>
<p>以下展示各维度中偏离主体分布的极端 Session 案例，点击展开查看交互详情（Prompt 文本截取前 120 字）。</p>
<details class="outlier-panel">
    <summary class="outlier-toggle">轮次异常 — 超长 Session（Top 3）</summary>
    <div class="outlier-cards">{round_cards}</div>
</details>
<details class="outlier-panel">
    <summary class="outlier-toggle">深度异常 — 超高文本量 Session（Top 3）</summary>
    <div class="outlier-cards">{depth_cards}</div>
</details>
<details class="outlier-panel">
    <summary class="outlier-toggle">时长异常 — 超长持续时间 Session（Top 3，多轮）</summary>
    <div class="outlier-cards">{dur_cards}</div>
</details>
</div>'''
charts.append(outlier_html)

# 章节摘要
summary_html = f"""
<div class="section-summary">
    <div class="summary-insight">
        <p><strong>核心发现：</strong>Session 轮次与深度均呈显著右偏分布——轮次均值 {mean_r:.0f} 远超中位数 {med_r:.0f}，深度均值 {mean_d:.0f} 字约为中位数 {med_d:.0f} 字的 {mean_d/med_d:.1f} 倍。{success_count/len(df)*100:.1f}% 的高成功率表明系统运行稳定，绝大多数 Session 在少量轮次内完成任务。</p>
    </div>
    <div class="summary-metrics">
        <div class="summary-metric">
            <div class="metric-value">{len(sessions_df)}</div>
            <div class="metric-label">Session 总数</div>
        </div>
        <div class="summary-metric">
            <div class="metric-value">{mean_r:.0f}</div>
            <div class="metric-label">平均轮次</div>
        </div>
        <div class="summary-metric">
            <div class="metric-value">{mean_d:.0f}</div>
            <div class="metric-label">平均深度(字)</div>
        </div>
        <div class="summary-metric">
            <div class="metric-value">{success_count/len(df)*100:.1f}%</div>
            <div class="metric-label">成功率</div>
        </div>
    </div>
</div>"""

html = f'<section id="sec3">\n<h2>1.3 Session 特征分析</h2>\n{summary_html}\n' + "\n".join(charts) + '\n</section>'
(OUTPUT_DIR / "sec_03_session.html").write_text(html, encoding="utf-8")
print("第 3 节已保存")
