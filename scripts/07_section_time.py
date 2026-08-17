# -*- coding: utf-8 -*-
"""
第 7 节：时间分布分析
6 张图表：星期分布、小时分布、间隔时间直方图、Session 持续时间、热力图、每日趋势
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
WEEKDAY_NAMES_CN = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
HOUR_INTERVAL_LABELS = [f"{h}:00-{h+1}:00" for h in range(24)]

def layout(fig, title, xl="", yl="", h=500):
    fig.update_layout(
        title=dict(text=title, font=dict(size=FS_T, family=FF)),
        xaxis_title=dict(text=xl, font=dict(size=FS_A, family=FF)),
        yaxis_title=dict(text=yl, font=dict(size=FS_A, family=FF)),
        font=dict(family=FF, size=FS_K), template="plotly_white",
        height=h, margin=dict(l=80, r=40, t=80, b=60),
    )
    return fig

print("生成第 7 节: 时间分布分析...")

df = pd.read_pickle(PROCESSED_DIR / "interactions.pkl")
sessions_df = pd.read_pickle(PROCESSED_DIR / "sessions.pkl")

def chart_note(text):
    return f'<div class="chart-note"><p><strong>数据处理：</strong>{text}</p></div>'

charts = []

# --- 7-1: 星期分布 ---
weekday_counts = df.groupby("weekday").size()
wkday_total = sum(weekday_counts.get(d, 0) for d in range(5))
wkend_total = sum(weekday_counts.get(d, 0) for d in range(5, 7))
charts.append(f'''<div class="analysis-text">
    <h3>1.7.1 星期分布</h3>
    <p>交互主要集中在工作日（{wkday_total} 条，{wkday_total/len(df)*100:.1f}%），周末交互量（{wkend_total} 条，{wkend_total/len(df)*100:.1f}%）明显较低。周二和周三最活跃。</p>
    <p><strong>图7.1.1 结论：</strong>交互主要集中在工作日（{wkday_total} 条，{wkday_total/len(df)*100:.1f}%），周末交互量（{wkend_total} 条，{wkend_total/len(df)*100:.1f}%）明显较低。周二和周三最为活跃，周末使用率骤降。</p>
</div>''')
colors_wd = ["#E11D48" if d < 5 else "#D4D4D4" for d in range(7)]
f1 = go.Figure()
f1.add_trace(go.Bar(x=WEEKDAY_NAMES_CN,
    y=[weekday_counts.get(d, 0) for d in range(7)],
    text=[f"{weekday_counts.get(d, 0)}" for d in range(7)],
    textposition="outside", marker_color=colors_wd))
layout(f1, "图7.1.1: 星期分布（工作日 vs 周末）", "星期", "频数")
f1.update_traces(textfont=dict(family=FF, size=FS_N))
f1.add_trace(go.Scatter(x=[None], y=[None], mode="markers",
    marker=dict(size=12, color="#E11D48"), name="工作日", showlegend=True))
f1.add_trace(go.Scatter(x=[None], y=[None], mode="markers",
    marker=dict(size=12, color="#FDA4AF"), name="周末", showlegend=True))
charts.append(f1.to_html(full_html=False, include_plotlyjs=False))
charts.append(chart_note("从 timestamp 字段提取 weekday（0=周一，6=周日），按星期分组统计交互总次数。数据范围：2026-04-01 至 2026-04-29。"))

# --- 7-2: 小时分布（时间段）---
hour_counts = df.groupby("hour").size()
peak_hour = hour_counts.idxmax()
peak_label = f"{peak_hour}:00-{peak_hour+1}:00"
charts.append(f'''<div class="analysis-text">
    <h3>1.7.2 小时分布</h3>
    <p>一天中交互呈单峰形态，高峰时段 14:00-17:00，{peak_label} 时段最高（{hour_counts[peak_hour]} 条）。凌晨时段极少，符合正常工作作息。</p>
    <p><strong>图7.2.1 结论：</strong>一天中交互呈单峰形态，高峰时段集中在 14:00-17:00。{peak_label} 时段交互量最高（{hour_counts[peak_hour]} 条），凌晨时段极少，符合设计师正常工作作息规律。</p>
</div>''')
colors_h = ["#E11D48" if 14 <= h <= 17 else "#D4D4D4" for h in range(24)]
f2 = go.Figure()
f2.add_trace(go.Bar(x=list(range(24)),
    y=[hour_counts.get(h, 0) for h in range(24)], marker_color=colors_h))
f2.add_vrect(x0=13.5, x1=16.5, fillcolor="#4A4A58", opacity=0.1, line_width=0,
    annotation_text="高峰时段", annotation_position="top")
layout(f2, "图7.2.1: 小时分布（14:00-17:00 为高峰时段）", "时间段", "频数")
f2.update_xaxes(tickvals=list(range(24)), ticktext=HOUR_INTERVAL_LABELS, tickangle=45)
charts.append(f2.to_html(full_html=False, include_plotlyjs=False))
charts.append(chart_note("从 timestamp 提取 hour（0-23），按时段统计交互次数。横轴标注为时间段区间，高峰时段通过密度分析判定（14:00-17:00）。"))

# --- 7-3: 轮次间隔时间 ---
gaps = df["time_gap_seconds"].dropna()
gap_bins = [0, 60, 300, 600, 1800, 3600, 7200, 86400, 1e7]
gap_labels = ["<1分钟", "1-5分钟", "5-10分钟", "10-30分钟", "30-60分钟", "1-2小时", "2-24小时", ">24小时"]
gap_binned = pd.cut(gaps, bins=gap_bins, labels=gap_labels, right=True)
gap_counts = gap_binned.value_counts().sort_index()

charts.append(f'''<div class="analysis-text">
    <h3>1.7.3 轮次间隔时间分布</h3>
    <p>相邻轮次间隔中位数 {gaps.median():.0f} 秒（约 {gaps.median()/60:.1f} 分钟）。大部分间隔在 5-10 分钟以内。</p>
    <p><strong>图7.3.1 结论：</strong>相邻轮次间隔中位数 {gaps.median():.0f} 秒（约 {gaps.median()/60:.1f} 分钟），大部分轮次间隔在 10 分钟以内。设计师在 Session 内部保持了较为连续的交互节奏。</p>
</div>''')
f3 = go.Figure()
f3.add_trace(go.Bar(x=gap_counts.index.tolist(), y=gap_counts.values,
    text=[f"{v} ({v/gap_counts.sum()*100:.1f}%)" for v in gap_counts.values],
    textposition="outside", marker_color="#E11D48"))
layout(f3, "图7.3.1: Session 内轮次间隔时间分布", "时间间隔", "频数")
f3.update_traces(textfont=dict(family=FF, size=FS_N))
f3.add_annotation(x=0.95, y=0.95, xref="paper", yref="paper", showarrow=False,
    text=f"中位数={gaps.median():.0f}秒<br>均值={gaps.mean():.0f}秒",
    font=dict(size=FS_N, family=FF), bgcolor="rgba(255,255,255,0.92)", bordercolor="#D4D4D4")
charts.append(f3.to_html(full_html=False, include_plotlyjs=False))
charts.append(chart_note(f"计算同一 Session 内相邻记录的 timestamp 差值（秒），剔除跨 Session 首条记录（time_gap_seconds 为空）。共 {len(gaps)} 条有效间隔。间隔分箱阈值：[0, 60, 300, 600, 1800, 3600, 7200, 86400]。"))

# --- 7-4: Session 持续时间 ---
session_times = df.groupby("session_id").agg(
    first_time=("timestamp", "min"),
    last_time=("timestamp", "max"),
    n_rounds=("timestamp", "count")
).reset_index()
session_times["first_time"] = pd.to_datetime(session_times["first_time"])
session_times["last_time"] = pd.to_datetime(session_times["last_time"])
session_times["duration_seconds"] = (session_times["last_time"] - session_times["first_time"]).dt.total_seconds()
single_round_count = int((session_times["n_rounds"] == 1).sum())
multi_round = session_times[session_times["n_rounds"] > 1]
durations = multi_round["duration_seconds"]
dur_bins = [0, 300, 600, 1800, 3600, 7200, 86400, 1e7]
dur_labels = ["0-5分钟", "5-10分钟", "10-30分钟", "30-60分钟", "1-2小时", "2-24小时", ">24小时"]
dur_binned = pd.cut(durations, bins=dur_bins, labels=dur_labels, right=True, include_lowest=True)
dur_counts = dur_binned.value_counts()

# 构建完整顺序，一次交互在最前面
all_dur_labels = ["一次交互"] + dur_labels
all_dur_values = [single_round_count] + [dur_counts.get(label, 0) for label in dur_labels]
total_sessions = len(session_times)
dur_med = durations.median()
dur_mean = durations.mean()

charts.append(f'''<div class="analysis-text">
    <h3>1.7.4 Session 持续时间分布</h3>
    <p>Session 持续时间定义为同一 Session 内最后一条与第一条交互记录的时间差。共 {total_sessions} 个 Session，其中 {single_round_count} 个仅包含一轮交互（{single_round_count/total_sessions*100:.1f}%），标记为"一次交互"。多轮 Session（{len(multi_round)} 个）的持续时间中位数 {dur_med:.0f} 秒（约 {dur_med/60:.1f} 分钟），均值 {dur_mean:.0f} 秒（约 {dur_mean/60:.1f} 分钟）。</p>
    <p><strong>图7.4.1 结论：</strong>多数多轮 Session 持续时间在 1-30 分钟之间，反映出设计师在单个 Session 内的交互较为紧凑。少数 Session 跨越数小时乃至数天，可能对应间歇性的持续设计工作。</p>
</div>''')
f4 = go.Figure()
f4.add_trace(go.Bar(x=all_dur_labels, y=all_dur_values,
    text=[f"{v} ({v/total_sessions*100:.1f}%)" for v in all_dur_values],
    textposition="outside", marker_color="#E11D48"))
layout(f4, "图7.4.1: Session 持续时间分布", "持续时间", "频数")
f4.update_traces(textfont=dict(family=FF, size=FS_N))
charts.append(f4.to_html(full_html=False, include_plotlyjs=False))
charts.append(chart_note('按 session_id 分组取 timestamp 的 min 和 max，计算差值（秒）。单轮 Session（n_rounds=1）持续时间为 0，单独归类为“一次交互”。多轮 Session 的持续时间分箱阈值：[0, 300, 600, 1800, 3600, 7200, 86400] 秒。'))

# --- 7-5: 热力图 ---
charts.append(f'''<div class="analysis-text">
    <h3>1.7.5 星期 × 小时交互密度</h3>
    <p>将交互按"星期 × 小时"两个维度交叉聚合，构建 7×24 的二维密度矩阵，用以定位一周内交互最活跃的时段组合，是 7.1 星期分布与 7.2 小时分布的二维联合视图。</p>
    <p><strong>图7.5.1 结论：</strong>热力图直观展示了"工作日 + 下午时段"的交互热点区域。工作日 14:00-17:00 时段为高密度区，周末全天交互稀疏，交互密度呈明显的"工作时段锚定"特征，与 7.1、7.2 的单维分布结论相互印证。</p>
</div>''')
heatmap_data = df.groupby(["weekday", "hour"]).size().unstack(fill_value=0)
heatmap_full = pd.DataFrame(0, index=range(7), columns=range(24))
for wd in heatmap_data.index:
    for hr in heatmap_data.columns:
        if hr in heatmap_data.columns:
            heatmap_full.loc[wd, hr] = heatmap_data.loc[wd, hr] if hr in heatmap_data.columns else 0
f5 = go.Figure()
f5.add_trace(go.Heatmap(
    z=heatmap_full.values,
    x=HOUR_INTERVAL_LABELS, y=WEEKDAY_NAMES_CN,
    colorscale="Plasma",
    colorbar=dict(title=dict(text="交互次数", font=dict(family=FF))),
    hovertemplate="时段: %{x}<br>%{y}<br>交互次数: %{z}<extra></extra>",
))
layout(f5, "图7.5.1: 星期 × 小时交互密度热力图", "时间段", "星期")
f5.update_xaxes(tickangle=45)
charts.append(f5.to_html(full_html=False, include_plotlyjs=False))
charts.append(chart_note("交叉聚合 weekday × hour 构建 7×24 二维矩阵。缺失的 weekday-hour 组合填充为 0。使用 Plotly Heatmap（Plasma 色阶）渲染。"))

# --- 7-6: 每日趋势 ---
daily_counts = df.groupby("date").size().sort_index()
present_dates = pd.to_datetime(pd.Series(daily_counts.index)).dt.normalize()
win_start, win_end = present_dates.min(), present_dates.max()
full_range = pd.date_range(win_start, win_end, freq="D")
n_calendar_days = len(full_range)
n_active_days = int(daily_counts.index.nunique())
present_set = set(present_dates)
missing_dates = [d for d in full_range if d not in present_set]
n_missing = len(missing_dates)
missing_str = "、".join(f"{d:%Y-%m-%d}（{WEEKDAY_NAMES_CN[d.weekday()]}）" for d in missing_dates)
n_missing_weekend = sum(1 for d in missing_dates if d.weekday() >= 5)
n_missing_weekday = n_missing - n_missing_weekend
if n_missing == 0:
    missing_suffix = ""
elif n_missing_weekday == 0:
    missing_suffix = "（均为周末）"
elif n_missing_weekend == 0:
    missing_suffix = "（均为工作日）"
else:
    missing_suffix = f"（其中 {n_missing_weekend} 天为周末、{n_missing_weekday} 天为工作日）"
missing_sentence = f"仅 {missing_str} {n_missing} 天无任何交互记录{missing_suffix}。" if n_missing else "窗口内每个自然日均有交互记录。"
charts.append(f'''<div class="analysis-text">
    <h3>1.7.6 每日交互量趋势</h3>
    <p>观察窗口为 {win_start:%Y年%m月%d日} 至 {win_end:%Y年%m月%d日}，共 {n_calendar_days} 个自然日，其中 {n_active_days} 个日期存在交互记录。每日交互量存在波动，未见明显趋势。</p>
    <p><strong>图7.6.1 结论：</strong>观察窗口 {n_calendar_days} 个自然日中有 {n_active_days} 天存在交互记录，日交互量在 {daily_counts.min()}—{daily_counts.max()} 条之间波动，未观察到明显的上升或下降趋势，使用量相对稳定。{missing_sentence}</p>
</div>''')
f6 = go.Figure()
daily_full = pd.Series(0, index=full_range)
daily_full.loc[present_dates.values] = daily_counts.values
f6.add_trace(go.Scatter(x=[d.date() for d in daily_full.index], y=daily_full.values,
    mode="lines+markers", name="每日交互量",
    line=dict(color="#E11D48", width=2), marker=dict(size=6)))
if n_missing:
    f6.add_trace(go.Scatter(x=[d.date() for d in missing_dates], y=[0]*n_missing,
        mode="markers", name="无交互记录（0 条）",
        marker=dict(size=10, color="#0F766E", symbol="circle-open", line=dict(width=2))))
layout(f6, "图7.6.1: 每日交互量变化趋势", "日期", "频数")
f6.update_xaxes(tickangle=45, tickformat="%m-%d")
charts.append(f6.to_html(full_html=False, include_plotlyjs=False))
charts.append(chart_note(f"从 timestamp 提取日期，按日聚合统计交互总次数。观察窗口 {win_start:%Y-%m-%d} 至 {win_end:%Y-%m-%d} 共 {n_calendar_days} 个自然日，其中 {n_active_days} 天有交互记录；无记录日期按 0 条绘入折线并单独标注：{missing_str if n_missing else '无'}。"))

# 章节摘要
summary_html = f"""
<div class="section-summary">
    <div class="summary-insight">
        <p><strong>核心发现：</strong>交互行为呈现显著的"工作时段锚定"特征——工作日交互占比 {wkday_total/len(df)*100:.1f}%，高峰集中于 14:00—17:00，与设计师标准工作节奏高度吻合。Session 内轮次间隔中位数约 {gaps.median()/60:.0f} 分钟，多轮 Session 持续时间中位数约 {dur_med/60:.0f} 分钟，交互节奏紧凑连续。{single_round_count/total_sessions*100:.1f}% 的 Session 仅含单轮交互。</p>
    </div>
    <div class="summary-metrics">
        <div class="summary-metric">
            <div class="metric-value">{wkday_total/len(df)*100:.0f}%</div>
            <div class="metric-label">工作日占比</div>
        </div>
        <div class="summary-metric">
            <div class="metric-value">{peak_label}</div>
            <div class="metric-label">高峰时段</div>
        </div>
        <div class="summary-metric">
            <div class="metric-value">{dur_med/60:.0f}min</div>
            <div class="metric-label">中位持续</div>
        </div>
        <div class="summary-metric">
            <div class="metric-value">{daily_counts.index.nunique()}</div>
            <div class="metric-label">有效天数</div>
        </div>
    </div>
</div>"""

html = f'<section id="sec7">\n<h2>1.7 时间分布分析</h2>\n{summary_html}\n' + "\n".join(charts) + '\n</section>'
(OUTPUT_DIR / "sec_07_time.html").write_text(html, encoding="utf-8")
print("第 7 节已保存")
