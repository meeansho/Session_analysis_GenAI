# -*- coding: utf-8 -*-
"""
第 4 节：Prompt 特征分析
2 张图表：字数分布直方图、字数箱线图；长度分类以表格展示
"""

import html
from pathlib import Path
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

print("生成第 4 节: Prompt 特征分析...")

df = pd.read_pickle(PROCESSED_DIR / "interactions.pkl")

prompt_lens = df["prompt_len"]
mean_p, med_p, std_p = prompt_lens.mean(), prompt_lens.median(), prompt_lens.std()
q1_p, q3_p = prompt_lens.quantile(0.25), prompt_lens.quantile(0.75)
iqr_p = q3_p - q1_p
skew_p, kurt_p = stats.skew(prompt_lens), stats.kurtosis(prompt_lens)
max_p = int(prompt_lens.max())

bin_counts = df["prompt_len_bin"].value_counts().sort_index()
short_pct = bin_counts.get('短 (21-60字)', 0)/len(df)*100
mid_pct = bin_counts.get('中 (61-150字)', 0)/len(df)*100

missing_count = df['prompt_text'].isna().sum()
max_idx = prompt_lens.idxmax()
max_text = str(df.loc[max_idx, "prompt_text"])[:200] if pd.notna(df.loc[max_idx, "prompt_text"]) else "（缺失）"

def chart_note(text):
    return f'<div class="chart-note"><p><strong>数据处理：</strong>{text}</p></div>'

charts = []

# --- 4-1: Prompt 字数分布 ---
prompt_lens_pos = prompt_lens[prompt_lens > 0]
charts.append(f'''<div class="analysis-text">
    <h3>1.4.1 Prompt 字数分布</h3>
    <ul>
        <li><strong>集中趋势</strong>：均值 {mean_p:.0f} 字，中位数 {med_p:.0f} 字。</li>
        <li><strong>离散程度</strong>：标准差 {std_p:.1f} 字，IQR = {iqr_p:.0f} 字（Q1 = {q1_p:.0f}，Q3 = {q3_p:.0f}）。</li>
        <li><strong>范围</strong>：最小 {int(prompt_lens.min())} 字，最大 {max_p} 字。</li>
        <li><strong>分布形态</strong>：偏度 = {skew_p:.2f}（右偏），峰度 = {kurt_p:.2f}。Prompt 字数分布明显偏离正态分布。</li>
        <li><strong>缺失</strong>：{missing_count} 条 Prompt 文本缺失（{missing_count/len(df)*100:.1f}%），缺失记录字数计为 0。</li>
    </ul>
    <p><strong>图4.1.1 结论：</strong>Prompt 字数呈明显右偏分布，多数 Prompt 集中在 50-150 字区间，中位数 {med_p:.0f} 字，均值 {mean_p:.0f} 字因长尾拉高。长尾延伸至 {max_p} 字，偏度 {skew_p:.2f} 进一步确认右偏。</p>
</div>''')
f1 = go.Figure()
prompt_bins = [1, 20, 50, 100, 200, 400, max(max_p, 401)]
prompt_bin_labels = ["1-20", "21-50", "51-100", "101-200", "201-400", f"401-{max_p}"]
prompt_binned = pd.cut(prompt_lens_pos, bins=prompt_bins, labels=prompt_bin_labels, right=True, include_lowest=True)
prompt_bin_counts = prompt_binned.value_counts().sort_index()
f1.add_trace(go.Bar(x=prompt_bin_counts.index.tolist(), y=prompt_bin_counts.values,
    text=[f"{v} ({v/len(prompt_lens_pos)*100:.1f}%)" for v in prompt_bin_counts.values],
    textposition="outside", marker_color="#0F766E", opacity=0.8))
layout(f1, "图4.1.1: Prompt 字数分布", "Prompt 字数区间（字）", "频数")
f1.update_traces(textfont=dict(family=FF, size=FS_N))
f1.add_annotation(x=0.95, y=0.95, xref="paper", yref="paper", showarrow=False,
    text=f"N={len(prompt_lens_pos)}<br>均值={mean_p:.0f}<br>中位数={med_p:.0f}<br>标准差={std_p:.1f}<br>偏度={skew_p:.2f}<br>峰度={kurt_p:.2f}",
    font=dict(size=FS_N, family=FF), bgcolor="rgba(255,255,255,0.92)", bordercolor="#D4D4D4")
charts.append(f1.to_html(full_html=False, include_plotlyjs=False))
charts.append(chart_note(f"Prompt 字数右偏分布严重（max={max_p}），采用对数间距分箱（{prompt_bins}）以均衡展示从极短到超长 Prompt 的分布。排除字数为 0 的记录（Prompt 缺失）。"))

# --- 图4.1.2: Prompt 字数箱线图（分位数与离群点）---
fb_p = go.Figure()
fb_p.add_trace(go.Box(x=prompt_lens_pos, name="字数", orientation="h",
    marker_color="#0F766E", boxmean=True, line=dict(width=1.5)))
layout(fb_p, "图4.1.2: Prompt 字数箱线图", "Prompt 字数（字）", "", h=320)
fb_p.update_yaxes(showticklabels=False)
charts.append(fb_p.to_html(full_html=False, include_plotlyjs=False))
charts.append(chart_note(f"箱线图展示字数分布的中位数（{med_p:.0f}）、四分位距（Q1={q1_p:.0f}，Q3={q3_p:.0f}）及离群点：箱体集中在低字数区、右侧长尾离群点直观印证右偏特征。虚线为均值（{mean_p:.1f}）。已排除字数为 0 的缺失记录。"))

# --- 4-2: Prompt 长度分类（表格）---
bin_order = ["极短 (≤20字)", "短 (21-60字)", "中 (61-150字)", "长 (151-400字)", "极长 (401+字)"]
bin_ranges = ["≤20 字", "21-60 字", "61-150 字", "151-400 字", "401+ 字"]
bin_display = ["极短", "短", "中等", "长", "极长"]
table_rows = ""
total_pct = 0
for i, k in enumerate(bin_order):
    cnt = bin_counts.get(k, 0)
    pct = cnt / len(df) * 100
    total_pct += pct
    table_rows += f"<tr><td>{bin_display[i]}</td><td>{bin_ranges[i]}</td><td>{cnt}</td><td>{pct:.1f}%</td></tr>\n"
table_rows += f'<tr style="font-weight:bold;border-top:2px solid #333;"><td>合计</td><td>—</td><td>{len(df)}</td><td>{total_pct:.1f}%</td></tr>\n'

long_pct = bin_counts.get('长 (151-400字)', 0) / len(df) * 100
vlong_pct = bin_counts.get('极长 (401+字)', 0) / len(df) * 100

charts.append(f'''<div class="analysis-text">
    <h3>1.4.2 Prompt 长度分类</h3>
    <p>Prompt 字数分布呈显著右偏，采用<strong>对数等距分箱法</strong>将 Prompt 按字数划分为五个类别（与 Session 轮次分类保持一致的 5 档体系）。分箱阈值基于几何级数：以 20 字为初段上限，依次取 ~20×3≈60、~60×2.5≈150、~150×2.7≈400 作为后续阈值，各区间在对数刻度上宽度大致相等。该方法参考了文本长度分布分析的通行实践——自然语言交互中的字数分布通常近似对数正态，线性分箱会使低值区间过度细分而高值区间过于粗糙。阈值具体取整为 20、60、150、400 字，兼顾数学合理性与实际语义边界（20 字约对应一句简短指令，150 字约对应一段详细描述，400 字以上通常为粘贴大段文本或复杂需求）。其中"极短"与"极长"两端将用于后续 2.7 节特殊案例分析。</p>
    <table class="overview-table">
        <thead><tr><th>分类</th><th>字数范围</th><th>交互数</th><th>占比</th></tr></thead>
        <tbody>{table_rows}</tbody>
    </table>
    <p>短 Prompt（21-60 字）和中等 Prompt（61-150 字）是最常见的类型，合计占比 {short_pct + mid_pct:.1f}%。极短 Prompt（≤20 字）占比相对较低，极长 Prompt（401+ 字）占比 {vlong_pct:.1f}%，代表少数复杂或粘贴式输入。</p>
</div>''')

# --- 4.3 异常案例分析 ---
top_prompts = df.nlargest(3, "prompt_len")[
    ["session_id", "prompt_len", "prompt_text"]
]
prompt_cards = ""
for _, r in top_prompts.iterrows():
    full_txt = str(r["prompt_text"]) if pd.notna(r["prompt_text"]) else ""
    uid = r["session_id"].split("__")[0]
    if full_txt and len(full_txt) > 200:
        disp = html.escape(full_txt[:200]) + "..."
        tooltip = f'<span class="ex-tooltip">{html.escape(full_txt)}</span>'
    elif full_txt:
        disp = html.escape(full_txt)
        tooltip = ""
    else:
        disp = "(缺失)"
        tooltip = ""
    prompt_cards += f'''<div class="outlier-card">
    <div class="oc-header">
        <code class="oc-sid">{r["session_id"]}</code>
        <span class="oc-metric">字数: <strong>{int(r["prompt_len"])} 字</strong></span>
    </div>
    <div class="oc-meta">用户: {uid}</div>
    <div class="oc-excerpts"><span class="ex-round">全文</span><span class="ex-text">{disp}{tooltip}</span></div>
</div>'''

missing_sessions = df[df["prompt_text"].isna()]["session_id"].unique()
missing_count_sessions = len(missing_sessions)

outlier_html = f'''<div class="analysis-text">
<h3>1.4.3 异常案例分析</h3>
<p>以下展示偏离主体分布的极端 Prompt 案例，点击展开查看全文。</p>
<details class="outlier-panel">
    <summary class="outlier-toggle">超长 Prompt（Top 3）</summary>
    <div class="outlier-cards">{prompt_cards}</div>
</details>
<details class="outlier-panel">
    <summary class="outlier-toggle">Prompt 缺失记录（{missing_count} 条交互，涉及 {missing_count_sessions} 个 Session）</summary>
    <div class="outlier-cards">
        <div class="outlier-card">
            <div class="oc-header"><span class="oc-metric">缺失占比: <strong>{missing_count/len(df)*100:.1f}%</strong>（{missing_count}/{len(df)} 条）</span></div>
            <div class="oc-meta">缺失原因：原始数据中 prompt 字段为空或无法解析，涉及 {missing_count_sessions} 个不同 Session。缺失记录的字数计为 0，在分布统计中保留，但不参与 Prompt 文本内容分析。</div>
        </div>
    </div>
</details>
</div>'''
charts.append(outlier_html)

# 章节摘要
summary_html = f"""
<div class="section-summary">
    <div class="summary-insight">
        <p><strong>核心发现：</strong>Prompt 字数呈典型右偏分布——中位数 {med_p:.0f} 字，大多数集中在 50—150 字区间。短中长度 Prompt 合计占比 {short_pct + mid_pct:.1f}%，长尾延伸至 {max_p} 字但数量极少，整体分布形态与自然语言交互特征一致。</p>
    </div>
    <div class="summary-metrics">
        <div class="summary-metric">
            <div class="metric-value">{mean_p:.0f}</div>
            <div class="metric-label">平均字数</div>
        </div>
        <div class="summary-metric">
            <div class="metric-value">{med_p:.0f}</div>
            <div class="metric-label">中位字数</div>
        </div>
        <div class="summary-metric">
            <div class="metric-value">{short_pct + mid_pct:.0f}%</div>
            <div class="metric-label">短中占比</div>
        </div>
        <div class="summary-metric">
            <div class="metric-value">{max_p}</div>
            <div class="metric-label">最大字数</div>
        </div>
    </div>
</div>"""

html = f'<section id="sec4">\n<h2>1.4 Prompt 特征分析</h2>\n{summary_html}\n' + "\n".join(charts) + '\n</section>'
(OUTPUT_DIR / "sec_04_prompt.html").write_text(html, encoding="utf-8")
print("第 4 节已保存")
