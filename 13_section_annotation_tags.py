# -*- coding: utf-8 -*-
"""第2.5 节：附注标签分析（附注a / a-存疑 / 附注b / B4局部重绘）—— 频次分布 + 共现分析 + 典型案例"""

from pathlib import Path
import html as html_mod
import pandas as pd
import numpy as np
import plotly.graph_objects as go

DATA_DIR = Path(__file__).parent
OUTPUT_DIR = DATA_DIR / "sections"
OUTPUT_DIR.mkdir(exist_ok=True)

FF = "Microsoft YaHei, SimHei, PingFang SC, sans-serif"
FS_T = 18; FS_A = 13; FS_K = 11; FS_N = 12


def layout(fig, title, xl="", yl="", h=420):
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


print("正在生成第 2.5 节：附注标签分析...")

# ============================================================
# 读取数据
# ============================================================
df = pd.read_excel(DATA_DIR / "全量数据_ABCD_全类全量复核订正版_人工抽检订正合并版.xlsx")


def split_tags(raw):
    if pd.isna(raw):
        return []
    return [t.strip() for t in str(raw).split(",") if t.strip()]


df["a_list"] = df["任务阶段A"].apply(split_tags)
df["b_list"] = df["干预通道B"].apply(split_tags)

# 附注标签定义：
# - 附注a：在效果图上改方案（编码于 任务阶段A 列，取值 'a'）
# - a-存疑：任务阶段存疑的标记（编码于 任务阶段A 列，取值 'a-存疑'）
# - 附注b：设计形式与做法参考（编码于 干预通道B 列，取值 'b'）
# - B4：局部重绘（编码于 干预通道B 列，取值 'B4'）
ANNOT_NAMES = {
    "附注a": "附注a（在效果图上改方案）",
    "a-存疑": "a-存疑（任务阶段存疑）",
    "附注b": "附注b（设计形式与做法参考）",
    "B4": "B4（局部重绘）",
}

a_mask = df["a_list"].apply(lambda l: "a" in l)
a_doubt_mask = df["a_list"].apply(lambda l: "a-存疑" in l)
b_mask = df["b_list"].apply(lambda l: "b" in l)
b4_mask = df["b_list"].apply(lambda l: "B4" in l)

masks = {"附注a": a_mask, "a-存疑": a_doubt_mask, "附注b": b_mask, "B4": b4_mask}
counts = {k: int(v.sum()) for k, v in masks.items()}
total_records = len(df)

any_annot = a_mask | a_doubt_mask | b_mask | b4_mask
any_annot_count = int(any_annot.sum())
any_annot_pct = any_annot_count / total_records * 100

charts = []

# ============================================================
# 2.5.1 附注标签频次分布
# ============================================================
sorted_keys = sorted(counts, key=lambda k: counts[k], reverse=True)
top_key, bottom_key = sorted_keys[0], sorted_keys[-1]

charts.append(f'''<div class="analysis-text">
    <h3>2.5.1 Prompt 级附注标签频次分布</h3>
    <p>除 A/B/C/D 四大正式标签体系外，标注方案还设置了附注标签，用于捕捉正式分类之外但具有分析价值的特殊情况：<strong>附注a</strong>（在效果图上改方案）、<strong>a-存疑</strong>（任务阶段判断存疑）、<strong>附注b</strong>（设计形式与做法参考）与<strong>B4</strong>（局部重绘）。全部 {total_records:,} 条交互记录中，共有 <strong>{any_annot_count:,}</strong> 条（{any_annot_pct:.1f}%）至少携带一个附注标签。</p>
</div>''')

colors_annot = ["#4F46E5", "#6366F1", "#818CF8", "#A5B4FC"]
labels_sorted = [ANNOT_NAMES[k] for k in sorted_keys]
values_sorted = [counts[k] for k in sorted_keys]
fig = go.Figure(go.Bar(
    x=labels_sorted,
    y=values_sorted,
    text=[f"{v:,}<br>({v/total_records*100:.1f}%)" for v in values_sorted],
    textposition="outside",
    marker_color=colors_annot[:len(sorted_keys)],
))
layout(fig, "附注标签频次分布（占全部交互记录比例）", xl="附注标签", yl="出现次数", h=420)
charts.append(fig.to_html(full_html=False, include_plotlyjs=False))
charts.append(chart_note("附注标签为在正式 A/B 标签基础上叠加的补充标记，占比以全部交互记录数为基数计算；各附注标签互不排斥，可与正式标签、彼此同时出现。"))

# ============================================================
# 2.5.2 附注标签共现分析
# ============================================================
charts.append('''<div class="analysis-text">
    <h3>2.5.2 附注标签共现分析</h3>
    <p>附注标签从不单独出现，而是作为正式标签的补充说明同时标注。下面分别统计主要附注标签最常与哪些正式标签同时出现，以及彼此之间的相互共现情况。</p>
</div>''')


def co_table(mask, col_name, exclude_tokens, top_n=6):
    rows = df[mask]
    co = rows[col_name].apply(split_tags).explode()
    co = co[~co.isin(exclude_tokens)]
    co = co[co != ""]
    return co.value_counts().head(top_n), len(rows)


a_co_counts, a_n = co_table(a_mask, "任务阶段A", {"a", "a-存疑"})
b_annot_co_counts, b_annot_n = co_table(b_mask, "干预通道B", {"b", "B4"})
b4_co_counts, b4_n = co_table(b4_mask, "干预通道B", {"B4", "b"})

NAME_HINTS = {
    "A1_1": "概念意象探索", "A1_2": "初步意向转译与方案生成",
    "A2_1": "材质与铺装替换", "A2_2": "局部设计对象增删替换", "A2_3": "形态、体量与空间关系调整",
    "A3_1": "光影与氛围调整", "A3_2": "画质与排版处理", "A3_3": "标注与图面信息处理",
    "A3_4": "图纸表达与渲染转换", "A3_5": "配景与要素修改",
    "B1_1": "无图的语义引导", "B1_2": "局部对象增删调整", "B1_3": "风格与氛围引导",
    "B1_4": "材质与色彩引导", "B1_5": "视角与空间结构引导", "B1_6": "图幅与画面比例引导",
    "B2_1": "材质与色彩参考", "B2_2": "氛围、画风与表达样式参考", "B2_3": "参考元素植入或融合",
    "B3_1": "视角与透视约束", "B3_2": "形体与轮廓约束", "B3_3": "空间结构与位置关系约束",
}


def render_co_table(co_counts, base_n, title):
    rows_html = ""
    for tag, cnt in co_counts.items():
        name = NAME_HINTS.get(tag, tag)
        rows_html += f"<tr><td><code>{tag}</code></td><td>{name}</td><td>{cnt}</td><td>{cnt/base_n*100:.1f}%</td></tr>\n"
    return f'''<p><strong>{title}</strong>（基数：携带该附注标签的交互记录共 {base_n:,} 条）</p>
    <table class="overview-table">
        <thead><tr><th>标签</th><th>名称</th><th>共现次数</th><th>占比</th></tr></thead>
        <tbody>{rows_html}</tbody>
    </table>'''


charts.append(render_co_table(a_co_counts, a_n, "附注a 最常与以下 A 标签共现"))
charts.append(render_co_table(b_annot_co_counts, b_annot_n, "附注b 最常与以下 B 标签共现"))
charts.append(render_co_table(b4_co_counts, b4_n, "B4（局部重绘）最常与以下 B 标签共现"))

# 附注标签之间的相互共现
cross_pairs = [
    ("附注a", "B4", (a_mask & b4_mask).sum()),
    ("附注a", "附注b", (a_mask & b_mask).sum()),
    ("附注a", "a-存疑", (a_mask & a_doubt_mask).sum()),
    ("B4", "附注b", (b4_mask & b_mask).sum()),
]
cross_rows = "".join(
    f"<tr><td>{ANNOT_NAMES[x]} × {ANNOT_NAMES[y]}</td><td>{n}</td><td>{n/total_records*100:.2f}%</td></tr>\n"
    for x, y, n in cross_pairs if n > 0
)
if cross_rows:
    charts.append(f'''<p><strong>附注标签彼此之间的共现情况</strong>：</p>
<table class="overview-table">
    <thead><tr><th>标签组合</th><th>共现次数</th><th>占全部交互比</th></tr></thead>
    <tbody>{cross_rows}</tbody>
</table>''')

top_a_co = a_co_counts.index[0] if len(a_co_counts) else None
top_b4_co = b4_co_counts.index[0] if len(b4_co_counts) else None
ab4_n = int((a_mask & b4_mask).sum())

insight_parts = []
if top_a_co:
    _co_name = NAME_HINTS.get(top_a_co, top_a_co)
    insight_parts.append(
        f"附注a 最常与 <strong>{_co_name}（{top_a_co}）</strong>同时出现，"
        "说明\u201c在效果图上改方案\u201d的操作大多落在局部设计对象的增删替换或形态调整上。"
    )
if top_b4_co:
    _b4co_name = NAME_HINTS.get(top_b4_co, top_b4_co)
    insight_parts.append(
        f"B4（局部重绘）最常与 <strong>{_b4co_name}（{top_b4_co}）</strong>同时出现，"
        "表明局部重绘绝大多数场景下仍配合明确的语义指令。"
    )
if ab4_n > 0:
    insight_parts.append(
        f"附注a 与 B4 同时出现达 <strong>{ab4_n:,}</strong> 次，二者高度关联——"
        "用户常常一边在效果图上圈出要改的区域（附注a），一边要求对该区域做局部重绘（B4），"
        "刻画了\u201c所见即所改\u201d的迭代式交互模式。"
    )

if insight_parts:
    charts.append(f'''<div class="analysis-text"><p><strong>值得注意：</strong>{"".join(insight_parts)}</p></div>''')

# ============================================================
# 2.5.3 Session 级附注标签渗透率
# ============================================================
total_sessions = df["session_id"].nunique()

# 每个session是否涉及各附注标签
session_annot = {}
for key, mask in masks.items():
    session_has = df[mask].groupby("session_id").size()
    session_annot[key] = len(session_has)

charts.append(f'''<div class="analysis-text">
    <h3>2.5.3 Session 级附注标签渗透率</h3>
    <p>从 Session 维度分析：一个 Session 内只要有任一 Prompt 涉及某附注标签，即视为该 Session 使用了该附注标签。</p>
</div>''')

annot_keys_sorted = sorted(session_annot, key=lambda k: session_annot[k], reverse=True)
annot_labels = [ANNOT_NAMES[k] for k in annot_keys_sorted]
annot_vals = [session_annot[k] for k in annot_keys_sorted]
annot_colors = ["#4F46E5", "#6366F1", "#818CF8", "#A5B4FC"]

fig = go.Figure(go.Bar(
    x=annot_labels,
    y=annot_vals,
    text=[f"{v}<br>({v/total_sessions*100:.1f}%)" for v in annot_vals],
    textposition="outside",
    marker_color=annot_colors[:len(annot_keys_sorted)],
))
layout(fig, "附注标签 Session 渗透率", xl="附注标签", yl="涉及的Session数", h=420)
charts.append(fig.to_html(full_html=False, include_plotlyjs=False))
charts.append(chart_note(f"渗透率 = 包含该附注标签的 Session 数 / 总 Session 数（{total_sessions}）。一个 Session 内同一标签出现多次只计一次。"))

# ============================================================
# 2.5.4 典型案例展示
# ============================================================
charts.append('''<div class="analysis-text">
    <h3>2.5.4 典型案例展示</h3>
    <p>为直观理解附注标签的实际使用场景，下方分别展示各标签的真实案例，点击展开查看。</p>
</div>''')


def annot_case_card(row, tag_label):
    sid = row["session_id"]
    prompt_txt = str(row["prompt_text"]).strip() if pd.notna(row.get("prompt_text")) else ""
    basis = str(row["判断理由（30字内）"]).strip() if pd.notna(row.get("判断理由（30字内）")) else ""
    conf = row.get("置信度")

    def trunc(s, n=110):
        if not s:
            return "(缺失)", ""
        if len(s) > n:
            return html_mod.escape(s[:n]) + "...", f'<span class="ex-tooltip">{html_mod.escape(s)}</span>'
        return html_mod.escape(s), ""

    prompt_disp, prompt_tip = trunc(prompt_txt, 110)
    basis_disp = html_mod.escape(basis) if basis else "（无标注依据）"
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


def select_diverse_examples(subset_df, n=3, exclude_sessions=None):
    """从不同user的不同session中各选1条，保证案例多样性"""
    if exclude_sessions is None:
        exclude_sessions = set()
    seen_users = set()
    seen_sessions = set()
    results = []
    for _, row in subset_df.iterrows():
        uid = row.get("short_uid") or row.get("user_id", "")
        sid = row.get("session_id", "")
        if sid in exclude_sessions:
            continue
        if uid in seen_users or sid in seen_sessions:
            continue
        seen_users.add(uid)
        seen_sessions.add(sid)
        results.append(row)
        if len(results) >= n:
            break
    return pd.DataFrame(results)

# 各附注标签需要排除的session
EXCLUDE_MAP = {
    "附注b": {"user_004__S003"},
}

for key, mask in masks.items():
    if counts[key] == 0:
        continue
    examples = select_diverse_examples(df[mask], exclude_sessions=EXCLUDE_MAP.get(key, set()))
    cards = "".join(annot_case_card(r, ANNOT_NAMES[key]) for _, r in examples.iterrows())
    charts.append(f'''<details class="outlier-panel">
    <summary class="outlier-toggle">{ANNOT_NAMES[key]} 案例示例（共 {counts[key]:,} 次）</summary>
    <div class="outlier-cards">{cards}</div>
</details>''')

# ============================================================
# 组装 section HTML
# ============================================================
summary_html = f"""
<div class="section-summary">
    <div class="summary-insight">
        <p><strong>核心发现：</strong>附注标签共覆盖全部交互记录的{any_annot_pct:.1f}%。<strong>{ANNOT_NAMES[top_key]}</strong>是最常见的附注标记（{counts[top_key]:,} 次），与 B4 局部重绘高度关联，共同反映"在生成图上直接圈选修改"的迭代式交互习惯。</p>
    </div>
    <div class="summary-metrics">
        <div class="summary-metric">
            <div class="metric-value">{any_annot_pct:.0f}%</div>
            <div class="metric-label">附带任一附注标签占比</div>
        </div>
        <div class="summary-metric">
            <div class="metric-value">{counts[top_key]:,}</div>
            <div class="metric-label">{top_key} 频次</div>
        </div>
    </div>
</div>"""

html_content = f'<section id="sec13">\n<h2>2.5 附注标签分析</h2>\n{summary_html}\n' + "\n".join(charts) + '\n</section>'
(OUTPUT_DIR / "sec_13_annotation_tags.html").write_text(html_content, encoding="utf-8")
print("  第 2.5 节已保存 → sections/sec_13_annotation_tags.html")
