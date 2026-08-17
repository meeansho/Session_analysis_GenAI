# -*- coding: utf-8 -*-
"""第2.2 节：任务阶段分析（A标签）—— 一级/二级频次分布 + 共现组合 TOP10"""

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


print("正在生成第 2.2 节：任务阶段分析（A标签）...")

# ============================================================
# 读取数据
# ============================================================
df = pd.read_excel(DATA_DIR / "全量数据_ABCD_全类全量复核订正版_人工抽检订正合并版.xlsx")

# 展开 A 标签（多选，逗号分割）
a_tags = df["任务阶段A"].dropna().str.split(r"[,，、\s]+").explode().str.strip()
a_tags = a_tags[a_tags != ""]

# 区分正式标签和小写'a'（其他/未分类）
formal_a = a_tags[a_tags.str.match(r"^A\d")]
other_a = a_tags[~a_tags.str.match(r"^A\d")]

# 一级分类映射
def get_a_level1(tag):
    if tag.startswith("A1"):
        return "A1. 概念与设计生成"
    elif tag.startswith("A2"):
        return "A2. 方案深化与修改"
    elif tag.startswith("A3"):
        return "A3. 视觉表现与后期"
    return "其他"

# 二级子类名称映射
A_NAMES = {
    "A1_1": "A1_1 概念意象探索",
    "A1_2": "A1_2 初步意向转译与方案生成",
    "A2_1": "A2_1 材质与铺装替换",
    "A2_2": "A2_2 局部设计对象增删替换",
    "A2_3": "A2_3 形态、体量与空间关系调整",
    "A3_1": "A3_1 光影与氛围调整",
    "A3_2": "A3_2 画质与排版处理",
    "A3_3": "A3_3 标注与图面信息处理",
    "A3_4": "A3_4 图纸表达与渲染转换",
    "A3_5": "A3_5 配景与要素修改",
}

charts = []

# ============================================================
# 2.2.1 一级分类频次分布
# ============================================================
level1_counts = formal_a.map(get_a_level1).value_counts().reindex(
    ["A1. 概念与设计生成", "A2. 方案深化与修改", "A3. 视觉表现与后期"], fill_value=0
)

charts.append('''<div class="analysis-text">
    <h3>2.2.1 Prompt 级 A 标签频次分布</h3>
    <p>A 维度按任务阶段分为三大类：从概念生成（A1）到方案深化（A2）再到视觉后期（A3），反映用户在设计工作流中的使用模式。以下统计的是 Prompt 级频次（一条 Prompt 可含多个 A 标签）。</p>
</div>''')

colors_l1 = ["#F59E0B", "#14B8A6", "#8B5CF6"]
fig = go.Figure(go.Bar(
    x=level1_counts.index,
    y=level1_counts.values,
    text=[f"{v:,}<br>({v/len(formal_a)*100:.1f}%)" for v in level1_counts.values],
    textposition="outside",
    marker_color=colors_l1,
))
layout(fig, "A标签一级分类频次分布", xl="任务阶段", yl="出现次数", h=420)
charts.append(fig.to_html(full_html=False, include_plotlyjs=False))
charts.append(chart_note("A标签为多选标签，一条交互记录可同时包含多个A标签，因此频次总和大于交互记录数。统计时排除小写'a'（未分类标记）。"))

# ============================================================
# 2.2.2 二级子类频次排序
# ============================================================
level2_counts = formal_a.value_counts()
# 映射友好名称
level2_labels = [A_NAMES.get(k, k) for k in level2_counts.index]

top_a_tag = level2_counts.index[0]
bottom_a_tag = level2_counts.index[-1]
top_a_pct = level2_counts.iloc[0] / len(formal_a) * 100
bottom_a_pct = level2_counts.iloc[-1] / len(formal_a) * 100

# 根据top标签所属的一级分类动态生成解读
if top_a_tag.startswith("A3"):
    a_top_insight = '用户使用 AI 工具的重心明显偏向"后期精修"而非"从0到1的方案生成"——初步方案的构思与转译更多由设计师自主完成，AI 主要在方案基本确定之后，介入画质、排版等最终呈现层面的优化。'
elif top_a_tag.startswith("A2"):
    a_top_insight = '用户使用 AI 工具的重心在"方案深化"环节——即在概念确立后，通过 AI 辅助进行方案的细化与调整。'
elif top_a_tag.startswith("A1"):
    a_top_insight = '用户使用 AI 工具的重心在"概念生成"环节——即利用 AI 进行早期创意探索和方案构思。'
else:
    a_top_insight = '用户使用 AI 工具的任务类型分布呈现明显的集中趋势。'

charts.append(f'''<div class="analysis-text">
    <h3>2.2.2 Prompt 级 A 标签二级子类频次排序</h3>
    <p>按出现频次从高到低排列各二级子类标签，展示具体任务类型的分布特征。</p>
    <p><strong>值得注意：</strong>十个二级标签中，<strong>{A_NAMES.get(top_a_tag, top_a_tag)}</strong>占比最高（{top_a_pct:.1f}%），<strong>{A_NAMES.get(bottom_a_tag, bottom_a_tag)}</strong>占比最低（仅 {bottom_a_pct:.1f}%）。二者相差超过 {(top_a_pct/bottom_a_pct):.0f} 倍，{a_top_insight}</p>
</div>''')

#颜色按一级分类着色
def color_for_a(tag):
    if tag.startswith("A1"): return "#F59E0B"
    if tag.startswith("A2"): return "#14B8A6"
    return "#8B5CF6"

colors_l2 = [color_for_a(t) for t in level2_counts.index]

fig = go.Figure(go.Bar(
    x=level2_labels,
    y=level2_counts.values,
    text=[f"{v:,}" for v in level2_counts.values],
    textposition="outside",
    marker_color=colors_l2,
))
layout(fig, "A标签二级子类频次分布（按频次降序）", xl="任务子类", yl="出现次数", h=480)
fig.update_layout(xaxis_tickangle=-30)
charts.append(fig.to_html(full_html=False, include_plotlyjs=False))
charts.append(chart_note("仅统计正式 A 标签（A1_x / A2_x / A3_x），排除未分类标记。"))

# ============================================================
# 2.2.3 任务阶段组合模式 TOP10
# ============================================================
charts.append('''<div class="analysis-text">
    <h3>2.2.3 任务阶段组合模式TOP10</h3>
    <p>分析同一条交互记录中 A 标签的共现组合，揭示用户单次交互中常见的复合意图模式。</p>
</div>''')

# 提取每行的 A 标签组合（排序后去重作为组合键）
def get_combo(raw):
    if pd.isna(raw):
        return None
    tags = [t.strip() for t in str(raw).split(",") if t.strip().startswith("A")]
    if not tags:
        return None
    return " + ".join(sorted(set(tags)))

df["a_combo"] = df["任务阶段A"].apply(get_combo)
combo_counts = df["a_combo"].dropna().value_counts().head(10)

table_rows = ""
for i, (combo, cnt) in enumerate(combo_counts.items(), 1):
    pct = cnt / len(df) * 100
    table_rows += f"<tr><td>{i}</td><td><code>{combo}</code></td><td>{cnt}</td><td>{pct:.1f}%</td></tr>\n"

charts.append(f'''<table class="overview-table">
    <thead><tr><th>#</th><th>标签组合</th><th>出现次数</th><th>占比</th></tr></thead>
    <tbody>{table_rows}</tbody>
</table>''')
charts.append(chart_note("组合模式将每条交互记录中的 A 标签排序后拼接为唯一键，相同组合归为一组统计。占比基数为全部有 A 标签的交互记录。"))

# ============================================================
# 2.2.4 典型案例对比：高频 vs 低频任务类型
# ============================================================
charts.append(f'''<div class="analysis-text">
    <h3>2.2.4 典型案例对比：高频 vs 低频任务类型</h3>
    <p>为直观理解标签含义，下方展示 <strong>{A_NAMES.get(top_a_tag, top_a_tag)}</strong>（占比最高）与 <strong>{A_NAMES.get(bottom_a_tag, bottom_a_tag)}</strong>（占比最低）两类任务的真实案例，点击展开查看。</p>
</div>''')


def a_case_card(row, tag_label):
    sid = row["session_id"]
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


top_examples = select_diverse_examples(df[df["任务阶段A"].fillna("").str.contains(top_a_tag, regex=False)])
bottom_examples = select_diverse_examples(df[df["任务阶段A"].fillna("").str.contains(bottom_a_tag, regex=False)])

top_cards = "".join(a_case_card(r, A_NAMES.get(top_a_tag, top_a_tag)) for _, r in top_examples.iterrows())
bottom_cards = "".join(a_case_card(r, A_NAMES.get(bottom_a_tag, bottom_a_tag)) for _, r in bottom_examples.iterrows())

charts.append(f'''<details class="outlier-panel">
    <summary class="outlier-toggle">高频类型示例：{A_NAMES.get(top_a_tag, top_a_tag)}（共 {level2_counts.iloc[0]:,} 次）</summary>
    <div class="outlier-cards">{top_cards}</div>
</details>
<details class="outlier-panel">
    <summary class="outlier-toggle">低频类型示例：{A_NAMES.get(bottom_a_tag, bottom_a_tag)}（共 {level2_counts.iloc[-1]:,} 次）</summary>
    <div class="outlier-cards">{bottom_cards}</div>
</details>''')

# ============================================================
# 2.2.5 Session 级 A 标签渗透率分析
# ============================================================
# 对每个 session，收集其所有 prompt 涉及的 A 标签（去重），计算各标签覆盖了多少个 session
total_sessions = df["session_id"].nunique()

session_a_tags = df.groupby("session_id")["任务阶段A"].apply(
    lambda s: set(t.strip() for raw in s.dropna() for t in str(raw).split(",") if t.strip().startswith("A"))
)

# 一级分类渗透率
session_level1 = session_a_tags.apply(lambda tags: set(get_a_level1(t) for t in tags if get_a_level1(t) != "其他"))
l1_session_counts = {}
for l1_name in ["A1. 概念与设计生成", "A2. 方案深化与修改", "A3. 视觉表现与后期"]:
    l1_session_counts[l1_name] = sum(1 for tags in session_level1 if l1_name in tags)

charts.append(f'''<div class="analysis-text">
    <h3>2.2.5 Session 级 A 标签渗透率</h3>
    <p>从 Session 维度分析：一个 Session 内只要有任一 Prompt 包含某标签，即视为该 Session "涉及"该标签。下图展示各 A 标签在全部 {total_sessions} 个 Session 中的渗透率（覆盖了多少个 Session）。</p>
</div>''')

# 一级渗透率柱状图
l1_names = ["A1. 概念与设计生成", "A2. 方案深化与修改", "A3. 视觉表现与后期"]
l1_values = [l1_session_counts[k] for k in l1_names]
fig = go.Figure(go.Bar(
    x=l1_names,
    y=l1_values,
    text=[f"{v}<br>({v/total_sessions*100:.1f}%)" for v in l1_values],
    textposition="outside",
    marker_color=["#F59E0B", "#14B8A6", "#8B5CF6"],
))
layout(fig, "A标签一级分类 Session 渗透率", xl="任务阶段", yl="涉及的Session数", h=420)
charts.append(fig.to_html(full_html=False, include_plotlyjs=False))

# 二级渗透率柱状图
l2_session_counts = {}
for tag_set in session_a_tags:
    for t in tag_set:
        l2_session_counts[t] = l2_session_counts.get(t, 0) + 1

l2_sorted = sorted(l2_session_counts.items(), key=lambda x: x[1], reverse=True)
l2_tags_s = [k for k, _ in l2_sorted]
l2_vals_s = [v for _, v in l2_sorted]
l2_labels_s = [A_NAMES.get(k, k) for k in l2_tags_s]
l2_colors_s = [color_for_a(t) for t in l2_tags_s]

fig = go.Figure(go.Bar(
    x=l2_labels_s,
    y=l2_vals_s,
    text=[f"{v}<br>({v/total_sessions*100:.1f}%)" for v in l2_vals_s],
    textposition="outside",
    marker_color=l2_colors_s,
))
layout(fig, "A标签二级子类 Session 渗透率（按渗透率降序）", xl="任务子类", yl="涉及的Session数", h=480)
fig.update_layout(xaxis_tickangle=-30)
charts.append(fig.to_html(full_html=False, include_plotlyjs=False))
charts.append(chart_note(f"渗透率 = 包含该标签的 Session 数 / 总 Session 数（{total_sessions}）。一个 Session 内同一标签出现多次只计一次。"))

# ============================================================
# 2.2.6 Prompt-Session 对比：使用集中度分析
# ============================================================
# 集中度 = 每涉及该标签的 Session 平均使用多少次（Prompt频次 / Session数）
# 高集中度 → 一旦用了就反复用（深度操作）
# 低集中度 → 广泛分布但每次少用（基础/偶发操作）
intensity_data = []
for tag in l2_tags_s:
    prompt_freq = level2_counts.get(tag, 0)
    sess_count = l2_session_counts.get(tag, 0)
    if sess_count > 0:
        intensity = prompt_freq / sess_count
        sess_pct = sess_count / total_sessions * 100
        prompt_pct = prompt_freq / len(formal_a) * 100
        intensity_data.append((tag, prompt_freq, sess_count, sess_pct, prompt_pct, intensity))

intensity_data.sort(key=lambda x: x[5], reverse=True)
high_intense = intensity_data[0] if intensity_data else None
low_intense = intensity_data[-1] if intensity_data else None

charts.append(f'''<div class="analysis-text">
    <h3>2.2.6 Prompt-Session 对比：使用集中度分析</h3>
    <p>将 Prompt 级频次与 Session 级渗透率对比，可揭示各标签的<strong>使用深度</strong>差异。"集中度"= 该标签的 Prompt 总频次 / 涉及该标签的 Session 数，即<strong>每个相关 Session 平均触发多少次</strong>。高集中度意味着"一旦涉及就会反复使用"（深度迭代型操作），低集中度意味着"广泛涉及但每次仅浅尝"。</p>
</div>''')

table_rows_int = ""
for tag, pf, sc, sp, pp, inten in intensity_data:
    table_rows_int += f"<tr><td>{A_NAMES.get(tag, tag)}</td><td>{pf:,}</td><td>{pp:.1f}%</td><td>{sc}</td><td>{sp:.1f}%</td><td><strong>{inten:.2f}</strong></td></tr>\n"

charts.append(f'''<table class="overview-table">
    <thead><tr><th>标签</th><th>Prompt频次</th><th>频次占比</th><th>Session数</th><th>渗透率</th><th>集中度(次/Session)</th></tr></thead>
    <tbody>{table_rows_int}</tbody>
</table>''')

if high_intense and low_intense:
    charts.append(f'''<div class="analysis-text">
    <p><strong>关键洞察：</strong></p>
    <ul>
        <li><strong>{A_NAMES.get(high_intense[0], high_intense[0])}</strong>集中度最高（{high_intense[5]:.2f} 次/Session），说明一旦某个 Session 涉及该类任务，用户平均会反复使用 {high_intense[5]:.1f} 次——这类操作属于<strong>深度迭代型</strong>，用户需要多轮调整才能达到满意效果。</li>
        <li><strong>{A_NAMES.get(low_intense[0], low_intense[0])}</strong>集中度最低（{low_intense[5]:.2f} 次/Session），涉及时通常只用 1-2 次即完成——属于<strong>一次性/触发型</strong>操作。</li>
        <li>从设计工具优化角度：高集中度标签对应的操作是用户"卡点"最多的地方，优先提升这些操作的一次性成功率，能显著减少用户的重复劳动。</li>
    </ul>
</div>''')

# ============================================================
# 组装 section HTML
# ============================================================
# 动态确定占比最高的一级分类
top_l1_tag = level1_counts.idxmax() if len(level1_counts) > 0 else "N/A"
top_l1_pct = level1_counts.max() / len(formal_a) * 100 if len(formal_a) > 0 else 0
top_tag = level2_counts.index[0] if len(level2_counts) > 0 else "N/A"
top2_tag = level2_counts.index[1] if len(level2_counts) > 1 else "N/A"

summary_html = f"""
<div class="section-summary">
    <div class="summary-insight">
        <p><strong>核心发现：</strong>{top_l1_tag}是最主要的任务阶段，占全部正式 A 标签的 {top_l1_pct:.0f}%，其中{A_NAMES.get(top_tag, top_tag)}和{A_NAMES.get(top2_tag, top2_tag)}最为常见。用户使用 AI 工具的核心场景与该阶段高度吻合。</p>
    </div>
    <div class="summary-metrics">
        <div class="summary-metric">
            <div class="metric-value">{top_l1_pct:.0f}%</div>
            <div class="metric-label">{top_l1_tag}占比</div>
        </div>
        <div class="summary-metric">
            <div class="metric-value">{level2_counts.values[0]:,}</div>
            <div class="metric-label">{top_tag} 频次</div>
        </div>
    </div>
</div>"""

html_content = f'<section id="sec9">\n<h2>2.2 任务阶段分析（A标签）</h2>\n{summary_html}\n' + "\n".join(charts) + '\n</section>'
(OUTPUT_DIR / "sec_09_task_stage.html").write_text(html_content, encoding="utf-8")
print("  第 2.2 节已保存 → sections/sec_09_task_stage.html")
