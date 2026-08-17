# -*- coding: utf-8 -*-
"""第2.4 节：设计领域与操作对象分析（C+D标签）—— C饼图 + D柱状图 + C×D热力图"""

from pathlib import Path
import html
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


print("正在生成第 2.4 节：设计领域与操作对象分析（C+D标签）...")

# ============================================================
# 读取数据
# ============================================================
df = pd.read_excel(DATA_DIR / "全量数据_ABCD_全类全量复核订正版_人工抽检订正合并版.xlsx")

C_NAMES = {"C1": "C1 建筑设计", "C2": "C2 景观设计", "C3": "C3 规划设计"}
D_NAMES = {
    "D1": "D1 建筑空间",
    "D2": "D2 景观设施",
    "D3": "D3 生态植被",
    "D4": "D4 水体与滨水空间",
    "D5": "D5 人物与配景物品",
}

charts = []

# ============================================================
# 2.4.1 C标签（方案类型/设计领域）分布 —— session 级去重
# ============================================================
c_session = df.drop_duplicates(subset=["session_id"])[["session_id", "方案类型C"]].dropna()
c_counts = c_session["方案类型C"].value_counts().reindex(["C1", "C2", "C3"], fill_value=0)

c_counts_nonzero = c_counts[c_counts > 0]
top_c_tag = c_counts_nonzero.idxmax()
bottom_c_tag = c_counts_nonzero.idxmin()
top_c_pct = c_counts_nonzero.max() / c_counts.sum() * 100
bottom_c_pct = c_counts_nonzero.min() / c_counts.sum() * 100

charts.append(f'''<div class="analysis-text">
    <h3>2.4.1 设计领域分布（C标签，Session级）</h3>
    <p>C 标签为Session 级标签，标记整个 Session 所属的设计领域。按 Session 去重后统计分布。</p>
    <p><strong>值得注意：</strong><strong>{C_NAMES.get(top_c_tag, top_c_tag)}</strong>覆盖 {top_c_pct:.1f}% 的 Session，而<strong>{C_NAMES.get(bottom_c_tag, bottom_c_tag)}</strong>仅有 {int(c_counts_nonzero.min())} 个 Session（{bottom_c_pct:.1f}%）。说明当前 AI 辅助设计的应用场景高度集中在{C_NAMES.get(top_c_tag, top_c_tag)}相关环节——可能与样本用户群体的专业背景有关。</p>
</div>''')

fig = go.Figure(go.Pie(
    labels=[C_NAMES.get(k, k) for k in c_counts.index],
    values=c_counts.values,
    textinfo="label+percent",
    textfont=dict(size=14, family=FF),
    marker=dict(colors=["#3B82F6", "#10B981", "#F59E0B"]),
    hole=0.35,
))
fig.update_layout(
    title=dict(text="设计领域分布（Session级）", font=dict(size=FS_T, family=FF)),
    font=dict(family=FF, size=FS_K),
    height=420, margin=dict(l=40, r=40, t=80, b=40),
)
charts.append(fig.to_html(full_html=False, include_plotlyjs=False))
charts.append(chart_note("按 session_id 去重后统计，每个 Session 只计一次 C 标签。"))

# ============================================================
# 2.4.2 D标签（操作对象）频次分布
# ============================================================
d_tags = df["操作对象D"].dropna().str.split(r"[,，、\s]+").explode().str.strip()
d_tags = d_tags[d_tags.str.match(r"^D\d")]
d_counts = d_tags.value_counts().reindex(["D1", "D2", "D3", "D4", "D5"], fill_value=0)

d_total = d_tags.shape[0]
d_counts_nonzero = d_counts[d_counts > 0]
top_d_tag = d_counts_nonzero.idxmax()
bottom_d_tag = d_counts_nonzero.idxmin()
top_d_pct = d_counts_nonzero.max() / d_total * 100
bottom_d_pct = d_counts_nonzero.min() / d_total * 100

# 根据top/bottom D标签动态生成解读
d_insights = {
    "D1": "建筑空间涉及形体、比例和透视关系，AI 在规整几何形态上表现良好。",
    "D2": "景观设施（座椅、铺装、构筑物等）形态规整、边界清晰，易于 AI 替换和生成。",
    "D3": "生态植被种类丰富、形态自然，AI 可批量生成多样的植物配置。",
    "D4": "水体与滨水空间涉及复杂的水面反射和流体效果，对 AI 的物理真实感要求较高。",
    "D5": "人物配景主要用于表现尺度感和场景氛围，需求相对特化。",
}
top_d_insight = d_insights.get(top_d_tag, "该类操作对象在用户工作流中使用频率最高。")
bottom_d_insight = d_insights.get(bottom_d_tag, "该类操作对象使用频率较低，可能受限于 AI 的生成能力或用户需求。")

charts.append(f'''<div class="analysis-text">
    <h3>2.4.2 Prompt 级操作对象分布（D标签）</h3>
    <p>D 标签标记被操作的实体对象类型，仅在涉及可识别实体操作时标注。下图展示各类操作对象的频次。</p>
    <p><strong>值得注意：</strong><strong>{D_NAMES.get(top_d_tag, top_d_tag)}</strong>出现 {int(top_d_pct/100*d_total):,} 次，占比最高（{top_d_pct:.1f}%）——{top_d_insight}；<strong>{D_NAMES.get(bottom_d_tag, bottom_d_tag)}</strong>仅 {int(d_counts_nonzero.min()):,} 次，占比最低（{bottom_d_pct:.1f}%）——{bottom_d_insight}</p>
</div>''')

fig = go.Figure(go.Bar(
    x=[D_NAMES.get(k, k) for k in d_counts.index],
    y=d_counts.values,
    text=[f"{v:,}<br>({v/d_total*100:.1f}%)" for v in d_counts.values],
    textposition="outside",
    marker_color=["#3B82F6", "#10B981", "#22C55E", "#06B6D4", "#F59E0B"],
))
layout(fig, "D标签操作对象频次分布", xl="操作对象类型", yl="出现次数", h=420)
charts.append(fig.to_html(full_html=False, include_plotlyjs=False))
charts.append(chart_note("D标签为多选标签（可为空），仅统计有D标签的交互记录。"))

# ============================================================
# 2.4.3 C×D 交叉热力图
# ============================================================
charts.append('''<div class="analysis-text">
    <h3>2.4.3 设计领域 × 操作对象 交叉分析</h3>
    <p>不同设计领域下，操作对象的分布是否存在差异？热力图展示各 C-D 组合的出现频次。</p>
</div>''')

#构建交叉表：对每行展开 D 标签，与 C 标签关联
df_with_d = df[df["操作对象D"].notna() & df["方案类型C"].notna()].copy()
df_with_d["d_list"] = df_with_d["操作对象D"].str.split(r"[,，、\s]+")
df_exploded = df_with_d.explode("d_list")
df_exploded["d_list"] = df_exploded["d_list"].str.strip()
df_exploded = df_exploded[df_exploded["d_list"].str.match(r"^D\d")].reset_index(drop=True)

cross = pd.crosstab(df_exploded["方案类型C"], df_exploded["d_list"])
# 确保行列顺序
c_order = [c for c in ["C1", "C2", "C3"] if c in cross.index]
d_order = [d for d in ["D1", "D2", "D3", "D4", "D5"] if d in cross.columns]
cross = cross.reindex(index=c_order, columns=d_order, fill_value=0)

fig = go.Figure(go.Heatmap(
    z=cross.values,
    x=[D_NAMES.get(d, d) for d in cross.columns],
    y=[C_NAMES.get(c, c) for c in cross.index],
    colorscale="Teal",
    text=cross.values,
    texttemplate="%{text}",
    textfont=dict(size=14),
    hovertemplate="设计领域: %{y}<br>操作对象: %{x}<br>频次: %{z}<extra></extra>",
))
fig.update_layout(
    title=dict(text="设计领域 × 操作对象 交叉热力图", font=dict(size=FS_T, family=FF)),
    font=dict(family=FF, size=FS_K),
    height=380, margin=dict(l=120, r=40, t=80, b=80),
    xaxis=dict(tickfont=dict(size=12)),
    yaxis=dict(tickfont=dict(size=12)),
)
charts.append(fig.to_html(full_html=False, include_plotlyjs=False))
charts.append(chart_note("交叉表基于同时具有 C 标签和 D 标签的交互记录，D 标签展开后与所属 Session 的 C 标签配对统计。"))

# ============================================================
# 2.4.4 Session 级 D 标签渗透率分析
# ============================================================
total_sessions_all = df["session_id"].nunique()

session_d_tags = df.groupby("session_id")["操作对象D"].apply(
    lambda s: set(t.strip() for raw in s.dropna() for t in str(raw).split(",") if t.strip().startswith("D"))
)

dl_session_counts = {}
for tag_set in session_d_tags:
    for t in tag_set:
        dl_session_counts[t] = dl_session_counts.get(t, 0) + 1

d_order_all = ["D1", "D2", "D3", "D4", "D5"]
d_session_vals = [dl_session_counts.get(d, 0) for d in d_order_all]

charts.append(f'''<div class="analysis-text">
    <h3>2.4.4 Session 级 D 标签渗透率</h3>
    <p>从 Session 维度分析操作对象覆盖情况：一个 Session 内只要有任一 Prompt 包含某 D 标签，即视为该 Session "涉及"该操作对象。C 标签本身已为 Session 级标注，无需额外统计。</p>
</div>''')

fig = go.Figure(go.Bar(
    x=[D_NAMES.get(k, k) for k in d_order_all],
    y=d_session_vals,
    text=[f"{v}<br>({v/total_sessions_all*100:.1f}%)" for v in d_session_vals],
    textposition="outside",
    marker_color=["#3B82F6", "#10B981", "#22C55E", "#06B6D4", "#F59E0B"],
))
layout(fig, "D标签操作对象 Session 渗透率", xl="操作对象类型", yl="涉及的Session数", h=420)
charts.append(fig.to_html(full_html=False, include_plotlyjs=False))
charts.append(chart_note(f"渗透率 = 包含该 D 标签的 Session 数 / 总 Session 数（{total_sessions_all}）。一个 Session 内同一标签出现多次只计一次。"))

# ============================================================
# 2.4.5 Prompt-Session 对比：D 标签使用集中度
# ============================================================
d_intensity_data = []
for d_tag in d_order_all:
    prompt_freq = d_counts.get(d_tag, 0)
    sess_count = dl_session_counts.get(d_tag, 0)
    if sess_count > 0:
        intensity = prompt_freq / sess_count
        sess_pct = sess_count / total_sessions_all * 100
        prompt_pct = prompt_freq / d_total * 100
        d_intensity_data.append((d_tag, prompt_freq, sess_count, sess_pct, prompt_pct, intensity))

d_intensity_data.sort(key=lambda x: x[5], reverse=True)
d_high_intense = d_intensity_data[0] if d_intensity_data else None
d_low_intense = d_intensity_data[-1] if d_intensity_data else None

charts.append(f'''<div class="analysis-text">
    <h3>2.4.5 Prompt-Session 对比：D 标签使用集中度</h3>
    <p>"集中度"= Prompt 频次 / 涉及的 Session 数，即每个相关 Session 平均操作该对象多少次。</p>
</div>''')

d_table_rows_int = ""
for tag, pf, sc, sp, pp, inten in d_intensity_data:
    d_table_rows_int += f"<tr><td>{D_NAMES.get(tag, tag)}</td><td>{pf:,}</td><td>{pp:.1f}%</td><td>{sc}</td><td>{sp:.1f}%</td><td><strong>{inten:.2f}</strong></td></tr>\n"

charts.append(f'''<table class="overview-table">
    <thead><tr><th>标签</th><th>Prompt频次</th><th>频次占比</th><th>Session数</th><th>渗透率</th><th>集中度(次/Session)</th></tr></thead>
    <tbody>{d_table_rows_int}</tbody>
</table>''')

if d_high_intense and d_low_intense:
    charts.append(f'''<div class="analysis-text">
    <p><strong>关键洞察：</strong><strong>{D_NAMES.get(d_high_intense[0], d_high_intense[0])}</strong>集中度最高（{d_high_intense[5]:.2f} 次/Session），说明涉及该对象的 Session 内用户会反复对其进行多次操作；<strong>{D_NAMES.get(d_low_intense[0], d_low_intense[0])}</strong>集中度最低（{d_low_intense[5]:.2f} 次/Session），涉及时通常仅少量操作即完成。集中度高的对象类型是用户迭代调整需求最强的操作方向。</p>
</div>''')

# ============================================================
# 2.4.6 典型案例展示：C/D 标签高频与低频对象
# ============================================================
charts.append('''<div class="analysis-text">
    <h3>2.4.6 典型案例展示：C/D 标签高频与低频对象</h3>
    <p>下方按设计领域（C）与操作对象（D）分别展示高频与低频类别的真实案例，点击展开查看。</p>
</div>''')


def cd_case_card(row, tag_label, sid_override=None):
    sid = sid_override if sid_override else row["session_id"]
    prompt_txt = str(row["prompt_text"]).strip() if pd.notna(row.get("prompt_text")) else ""
    basis = str(row["判断理由（30字内）"]).strip() if pd.notna(row.get("判断理由（30字内）")) else ""
    conf = row.get("置信度")

    def trunc(s, n=110):
        if not s:
            return "(缺失)", ""
        if len(s) > n:
            return html.escape(s[:n]) + "...", f'<span class="ex-tooltip">{html.escape(s)}</span>'
        return html.escape(s), ""

    prompt_disp, prompt_tip = trunc(prompt_txt, 110)
    basis_disp = html.escape(basis) if basis else "（无标注依据）"
    conf_disp = f"{conf:.2f}" if pd.notna(conf) else "—"

    return f'''<div class="outlier-card">
    <div class="oc-header">
        <code class="oc-sid">{sid}</code>
        <span class="oc-metric">标签: <strong>{tag_label}</strong></span>
    </div>
    <div class="oc-excerpts"><span class="ex-round">Prompt</span><span class="ex-text">{prompt_disp}{prompt_tip}</span></div>
    <div class="oc-meta">判断理由：{basis_disp}</div>
    <div class="oc-meta">置信度：{conf_disp}</div>
</div>'''


def select_diverse_examples(subset_df, n=3):
    """从不同user的不同session中各选1条，保证案例多样性"""
    seen_users = set()
    seen_sessions = set()
    results = []
    for _, row in subset_df.iterrows():
        uid = row.get("short_uid") or row.get("user_id", "")
        sid = row.get("session_id", "")
        if uid in seen_users or sid in seen_sessions:
            continue
        seen_users.add(uid)
        seen_sessions.add(sid)
        results.append(row)
        if len(results) >= n:
            break
    return pd.DataFrame(results)


top_c_examples = select_diverse_examples(df[df["方案类型C"] == top_c_tag])
bottom_c_examples = select_diverse_examples(df[df["方案类型C"] == bottom_c_tag])

top_c_cards = "".join(cd_case_card(r, C_NAMES.get(top_c_tag, top_c_tag)) for _, r in top_c_examples.iterrows())
bottom_c_cards = "".join(cd_case_card(r, C_NAMES.get(bottom_c_tag, bottom_c_tag)) for _, r in bottom_c_examples.iterrows())

top_d_examples = select_diverse_examples(df[df["操作对象D"].fillna("").str.contains(top_d_tag, regex=False)])
bottom_d_examples = select_diverse_examples(df[df["操作对象D"].fillna("").str.contains(bottom_d_tag, regex=False)])

top_d_cards = "".join(cd_case_card(r, D_NAMES.get(top_d_tag, top_d_tag)) for _, r in top_d_examples.iterrows())
bottom_d_cards = "".join(cd_case_card(r, D_NAMES.get(bottom_d_tag, bottom_d_tag)) for _, r in bottom_d_examples.iterrows())

charts.append(f'''<details class="outlier-panel">
    <summary class="outlier-toggle">C标签高频示例：{C_NAMES.get(top_c_tag, top_c_tag)}（{int(c_counts_nonzero.max())} 个Session）</summary>
    <div class="outlier-cards">{top_c_cards}</div>
</details>
<details class="outlier-panel">
    <summary class="outlier-toggle">C标签低频示例：{C_NAMES.get(bottom_c_tag, bottom_c_tag)}（{int(c_counts_nonzero.min())} 个Session）</summary>
    <div class="outlier-cards">{bottom_c_cards}</div>
</details>
<details class="outlier-panel">
    <summary class="outlier-toggle">D标签高频示例：{D_NAMES.get(top_d_tag, top_d_tag)}（共 {int(d_counts_nonzero.max()):,} 次）</summary>
    <div class="outlier-cards">{top_d_cards}</div>
</details>
<details class="outlier-panel">
    <summary class="outlier-toggle">D标签低频示例：{D_NAMES.get(bottom_d_tag, bottom_d_tag)}（共 {int(d_counts_nonzero.min()):,} 次）</summary>
    <div class="outlier-cards">{bottom_d_cards}</div>
</details>''')

# ============================================================
# 组装 section HTML
# ============================================================
# 动态确定最高C标签和D标签TOP3
top_c_pct_summary = c_counts.max() / c_counts.sum() * 100 if c_counts.sum() > 0 else 0
d_top3 = d_counts.nlargest(3)
d_top3_names = "、".join([D_NAMES.get(t, t) for t in d_top3.index])
d_top3_pct = d_top3.sum() / d_total * 100 if d_total > 0 else 0

summary_html = f"""
<div class="section-summary">
    <div class="summary-insight">
        <p><strong>核心发现：</strong>{C_NAMES.get(top_c_tag, top_c_tag)}是最主要的设计领域，占 {top_c_pct_summary:.0f}% 的Session。操作对象以{d_top3_names}为主，三者合计占 D 标签总量的 {d_top3_pct:.0f}%。</p>
    </div>
    <div class="summary-metrics">
        <div class="summary-metric">
            <div class="metric-value">{top_c_pct_summary:.0f}%</div>
            <div class="metric-label">{C_NAMES.get(top_c_tag, top_c_tag)}占比</div>
        </div>
        <div class="summary-metric">
            <div class="metric-value">{d_total:,}</div>
            <div class="metric-label">D标签总频次</div>
        </div>
    </div>
</div>"""

html_content = f'<section id="sec11">\n<h2>2.4 设计领域与操作对象分析（C+D标签）</h2>\n{summary_html}\n' + "\n".join(charts) + '\n</section>'
(OUTPUT_DIR / "sec_11_domain_object.html").write_text(html_content, encoding="utf-8")
print("  第 2.4 节已保存 → sections/sec_11_domain_object.html")
