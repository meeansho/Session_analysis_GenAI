# -*- coding: utf-8 -*-
"""第2.3 节：干预通道分析（B标签）—— 一级/二级频次分布 + 典型案例对比"""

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


print("正在生成第 2.3 节：干预通道分析（B标签）...")

# ============================================================
# 读取数据
# ============================================================
df = pd.read_excel(DATA_DIR / "全量数据_ABCD_全类全量复核订正版_人工抽检订正合并版.xlsx")

# 展开 B 标签
b_tags = df["干预通道B"].dropna().str.split(r"[,，、\s]+").explode().str.strip()
b_tags = b_tags[b_tags != ""]

# 一级/二级分类映射
B_NAMES = {
    "B1_1": "B1_1 无图的语义引导",
    "B1_2": "B1_2 局部对象增删调整",
    "B1_3": "B1_3 风格与氛围引导",
    "B1_4": "B1_4 材质与色彩引导",
    "B1_5": "B1_5 视角与空间结构引导",
    "B1_6": "B1_6 图幅与画面比例引导",
    "B2_1": "B2_1 材质与色彩参考",
    "B2_2": "B2_2 氛围、画风与表达样式参考",
    "B2_3": "B2_3 参考元素植入或融合",
    "B3_1": "B3_1 视角与透视约束",
    "B3_2": "B3_2 形体与轮廓约束",
    "B3_3": "B3_3 空间结构与位置关系约束",
    "B4": "B4 局部重绘",
}

def get_b_level1(tag):
    if tag.startswith("B1"):
        return "B1. 文生图（纯语义）"
    elif tag.startswith("B2"):
        return "B2. 风格迁移"
    elif tag.startswith("B3"):
        return "B3. 空间结构"
    elif tag.upper() == "B4":
        return "B4. 局部重绘"
    return "其他"

# 正式标签（排除小写 'b' 单独出现的情况）
formal_b = b_tags[b_tags.str.match(r"^[Bb]\d")]

charts = []

# ============================================================
# 2.3.1 一级分类频次分布
# ============================================================
level1_counts = formal_b.map(get_b_level1).value_counts().reindex(
    ["B1. 文生图（纯语义）", "B2. 风格迁移", "B3. 空间结构", "B4. 局部重绘"], fill_value=0
)

charts.append('''<div class="analysis-text">
    <h3>2.3.1 Prompt 级 B 标签频次分布</h3>
    <p>B 维度描述 AI 生图时的干预通道类型：纯文字语义（B1）、风格迁移参考图（B2）、空间结构（B3，依靠底图/线稿约束）、以及局部重绘（B4）。以下统计的是 Prompt 级频次。</p>
</div>''')

colors_l1 = ["#3B82F6", "#F59E0B", "#EF4444", "#10B981"]
fig = go.Figure(go.Bar(
    x=level1_counts.index,
    y=level1_counts.values,
    text=[f"{v:,}<br>({v/len(formal_b)*100:.1f}%)" for v in level1_counts.values],
    textposition="outside",
    marker_color=colors_l1,
))
layout(fig, "B标签一级分类频次分布", xl="干预通道类型", yl="出现次数", h=420)
charts.append(fig.to_html(full_html=False, include_plotlyjs=False))
charts.append(chart_note("B标签为多选标签，一条交互记录可同时涉及多种干预方式。统计时排除未分类标记。"))

# ============================================================
# 2.3.2 二级子类频次排序
# ============================================================
level2_counts = formal_b.value_counts()
level2_labels = [B_NAMES.get(k, B_NAMES.get(k.upper(), k)) for k in level2_counts.index]

top_b_tag = level2_counts.index[0]
bottom_b_tag = level2_counts.index[-1]
top_b_pct = level2_counts.iloc[0] / len(formal_b) * 100
bottom_b_pct = level2_counts.iloc[-1] / len(formal_b) * 100

# 根据top/bottom标签所属一级分类动态生成解读
if top_b_tag.startswith("B1"):
    b_top_insight = 'AI 生图整体呈现"语义驱动为主"的特征——用户主要通过自然语言指令控制生成内容。'
elif top_b_tag.startswith("B2"):
    b_top_insight = 'AI 生图中用户最依赖"风格参考"方式——通过上传案例图片引导生成风格。'
elif top_b_tag.startswith("B3"):
    b_top_insight = 'AI 生图中用户最依赖"结构约束"方式——通过底图/线稿等精确控制空间关系。'
else:
    b_top_insight = 'AI 生图中用户的干预方式呈现明显的偏好特征。'

charts.append(f'''<div class="analysis-text">
    <h3>2.3.2 Prompt 级 B 标签二级子类频次排序</h3>
    <p>各具体干预方式按频次降序排列，揭示用户最常用的生图干预手段。</p>
    <p><strong>值得注意：</strong><strong>{B_NAMES.get(top_b_tag, B_NAMES.get(top_b_tag.upper(), top_b_tag))}</strong>占比最高（{top_b_pct:.1f}%），<strong>{B_NAMES.get(bottom_b_tag, B_NAMES.get(bottom_b_tag.upper(), bottom_b_tag))}</strong>占比最低（仅 {bottom_b_pct:.1f}%）。{b_top_insight}</p>
</div>''')

def color_for_b(tag):
    if tag.startswith("B1"): return "#3B82F6"
    if tag.startswith("B2"): return "#F59E0B"
    if tag.startswith("B3"): return "#EF4444"
    if tag.upper() == "B4": return "#10B981"
    return "#6B7280"

colors_l2 = [color_for_b(t) for t in level2_counts.index]

fig = go.Figure(go.Bar(
    x=level2_labels,
    y=level2_counts.values,
    text=[f"{v:,}" for v in level2_counts.values],
    textposition="outside",
    marker_color=colors_l2,
))
layout(fig, "B标签二级子类频次分布（按频次降序）", xl="干预方式", yl="出现次数", h=500)
fig.update_layout(xaxis_tickangle=-35)
charts.append(fig.to_html(full_html=False, include_plotlyjs=False))
charts.append(chart_note("仅统计正式 B 标签，排除未分类标记。"))

# B4（局部重绘）频次
b4_count = formal_b[formal_b.str.upper() == "B4"].shape[0]
total_with_b = df["干预通道B"].notna().sum()
b4_pct = b4_count / len(formal_b) * 100  # 与B1占比使用相同分母（tag频次）
b4_prompt_pct = b4_count / total_with_b * 100  # prompt级渗透率（辅助说明）

# ============================================================
# 2.3.3 典型案例对比：高频 vs 低频干预方式
# ============================================================
charts.append(f'''<div class="analysis-text">
    <h3>2.3.3 典型案例对比：高频 vs 低频干预方式</h3>
    <p>为直观理解标签含义，下方展示 <strong>{B_NAMES.get(top_b_tag, B_NAMES.get(top_b_tag.upper(), top_b_tag))}</strong>（占比最高）与 <strong>{B_NAMES.get(bottom_b_tag, B_NAMES.get(bottom_b_tag.upper(), bottom_b_tag))}</strong>（占比最低）两类干预方式的真实案例，点击展开查看。</p>
</div>''')


def b_case_card(row, tag_label):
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


top_b_examples = select_diverse_examples(df[df["干预通道B"].fillna("").str.contains(top_b_tag, regex=False)])
bottom_b_examples = select_diverse_examples(df[df["干预通道B"].fillna("").str.contains(bottom_b_tag, regex=False)], exclude_sessions={"user_010__S008"})

top_b_cards = "".join(b_case_card(r, B_NAMES.get(top_b_tag, B_NAMES.get(top_b_tag.upper(), top_b_tag))) for _, r in top_b_examples.iterrows())
bottom_b_cards = "".join(b_case_card(r, B_NAMES.get(bottom_b_tag, B_NAMES.get(bottom_b_tag.upper(), bottom_b_tag))) for _, r in bottom_b_examples.iterrows())

charts.append(f'''<details class="outlier-panel">
    <summary class="outlier-toggle">高频类型示例：{B_NAMES.get(top_b_tag, B_NAMES.get(top_b_tag.upper(), top_b_tag))}（共 {level2_counts.iloc[0]:,} 次）</summary>
    <div class="outlier-cards">{top_b_cards}</div>
</details>
<details class="outlier-panel">
    <summary class="outlier-toggle">低频类型示例：{B_NAMES.get(bottom_b_tag, B_NAMES.get(bottom_b_tag.upper(), bottom_b_tag))}（共 {level2_counts.iloc[-1]:,} 次）</summary>
    <div class="outlier-cards">{bottom_b_cards}</div>
</details>''')

# ============================================================
# 2.3.4 Session 级 B 标签渗透率分析
# ============================================================
total_sessions = df["session_id"].nunique()

session_b_tags = df.groupby("session_id")["干预通道B"].apply(
    lambda s: set(t.strip() for raw in s.dropna() for t in str(raw).split(",") if t.strip() and t.strip()[0].upper() == "B" and len(t.strip()) > 1)
)

# 一级分类渗透率
session_b_level1 = session_b_tags.apply(lambda tags: set(get_b_level1(t) for t in tags if get_b_level1(t) != "其他"))
bl1_session_counts = {}
for l1_name in ["B1. 文生图（纯语义）", "B2. 风格迁移", "B3. 空间结构", "B4. 局部重绘"]:
    bl1_session_counts[l1_name] = sum(1 for tags in session_b_level1 if l1_name in tags)

charts.append(f'''<div class="analysis-text">
    <h3>2.3.4 Session 级 B 标签渗透率</h3>
    <p>从 Session 维度分析：一个 Session 内只要有任一 Prompt 包含某 B 标签，即视为该 Session "涉及"该干预方式。下图展示各 B 标签在全部 {total_sessions} 个 Session 中的渗透率。</p>
</div>''')

bl1_names = ["B1. 文生图（纯语义）", "B2. 风格迁移", "B3. 空间结构", "B4. 局部重绘"]
bl1_values = [bl1_session_counts[k] for k in bl1_names]
fig = go.Figure(go.Bar(
    x=bl1_names,
    y=bl1_values,
    text=[f"{v}<br>({v/total_sessions*100:.1f}%)" for v in bl1_values],
    textposition="outside",
    marker_color=["#3B82F6", "#F59E0B", "#EF4444", "#10B981"],
))
layout(fig, "B标签一级分类 Session 渗透率", xl="干预通道类型", yl="涉及的Session数", h=420)
charts.append(fig.to_html(full_html=False, include_plotlyjs=False))

# 二级渗透率
bl2_session_counts = {}
for tag_set in session_b_tags:
    for t in tag_set:
        bl2_session_counts[t] = bl2_session_counts.get(t, 0) + 1

bl2_sorted = sorted(bl2_session_counts.items(), key=lambda x: x[1], reverse=True)
bl2_tags_s = [k for k, _ in bl2_sorted]
bl2_vals_s = [v for _, v in bl2_sorted]
bl2_labels_s = [B_NAMES.get(k, B_NAMES.get(k.upper(), k)) for k in bl2_tags_s]
bl2_colors_s = [color_for_b(t) for t in bl2_tags_s]

fig = go.Figure(go.Bar(
    x=bl2_labels_s,
    y=bl2_vals_s,
    text=[f"{v}<br>({v/total_sessions*100:.1f}%)" for v in bl2_vals_s],
    textposition="outside",
    marker_color=bl2_colors_s,
))
layout(fig, "B标签二级子类 Session 渗透率（按渗透率降序）", xl="干预方式", yl="涉及的Session数", h=500)
fig.update_layout(xaxis_tickangle=-35)
charts.append(fig.to_html(full_html=False, include_plotlyjs=False))
charts.append(chart_note(f"渗透率 = 包含该标签的 Session 数 / 总 Session 数（{total_sessions}）。一个 Session 内同一标签出现多次只计一次。"))

# ============================================================
# 2.3.5 Prompt-Session 对比：使用集中度分析
# ============================================================
b_intensity_data = []
for tag in bl2_tags_s:
    prompt_freq = level2_counts.get(tag, 0)
    sess_count = bl2_session_counts.get(tag, 0)
    if sess_count > 0:
        intensity = prompt_freq / sess_count
        sess_pct = sess_count / total_sessions * 100
        prompt_pct = prompt_freq / len(formal_b) * 100
        b_intensity_data.append((tag, prompt_freq, sess_count, sess_pct, prompt_pct, intensity))

b_intensity_data.sort(key=lambda x: x[5], reverse=True)
b_high_intense = b_intensity_data[0] if b_intensity_data else None
b_low_intense = b_intensity_data[-1] if b_intensity_data else None

charts.append(f'''<div class="analysis-text">
    <h3>2.3.5 Prompt-Session 对比：使用集中度分析</h3>
    <p>"集中度"= 该标签的 Prompt 总频次 / 涉及该标签的 Session 数，即<strong>每个相关 Session 平均触发多少次</strong>。高集中度 → 一旦用了就反复用（深度迭代）；低集中度 → 广泛分布但每次少用。</p>
</div>''')

b_table_rows_int = ""
for tag, pf, sc, sp, pp, inten in b_intensity_data:
    b_table_rows_int += f"<tr><td>{B_NAMES.get(tag, B_NAMES.get(tag.upper(), tag))}</td><td>{pf:,}</td><td>{pp:.1f}%</td><td>{sc}</td><td>{sp:.1f}%</td><td><strong>{inten:.2f}</strong></td></tr>\n"

charts.append(f'''<table class="overview-table">
    <thead><tr><th>标签</th><th>Prompt频次</th><th>频次占比</th><th>Session数</th><th>渗透率</th><th>集中度(次/Session)</th></tr></thead>
    <tbody>{b_table_rows_int}</tbody>
</table>''')

if b_high_intense and b_low_intense:
    charts.append(f'''<div class="analysis-text">
    <p><strong>关键洞察：</strong></p>
    <ul>
        <li><strong>{B_NAMES.get(b_high_intense[0], B_NAMES.get(b_high_intense[0].upper(), b_high_intense[0]))}</strong>集中度最高（{b_high_intense[5]:.2f} 次/Session），说明一旦用户的工作流涉及该干预方式，平均会反复使用 {b_high_intense[5]:.1f} 次——属于深度迭代型操作。</li>
        <li><strong>{B_NAMES.get(b_low_intense[0], B_NAMES.get(b_low_intense[0].upper(), b_low_intense[0]))}</strong>集中度最低（{b_low_intense[5]:.2f} 次/Session），涉及时通常仅用少数几次即完成。</li>
        <li>高集中度的干预通道往往对应用户"反复尝试—不满意—再调整"的迭代循环，是 AI 生图体验优化的重点方向。</li>
    </ul>
</div>''')

#============================================================
# 组装 section HTML
# ============================================================
# 动态确定占比最高的一级分类
top_l1_b = level1_counts.idxmax() if len(level1_counts) > 0 else "N/A"
top_l1_b_pct = level1_counts.max() / len(formal_b) * 100 if len(formal_b) > 0 else 0
b1_pct = level1_counts.get("B1. 文生图（纯语义）", 0) / len(formal_b) * 100

summary_html = f"""
<div class="section-summary">
    <div class="summary-insight">
        <p><strong>核心发现：</strong>{top_l1_b}是最主要的干预通道，占全部 B 标签频次的{top_l1_b_pct:.0f}%，说明用户主要通过自然语言指令驱动 AI 生图。局部重绘（B4）虽在标签频次中仅占{b4_pct:.1f}%，但渗透了{b4_prompt_pct:.1f}%的交互记录，是最主要的非纯语义干预手段。</p>
    </div>
    <div class="summary-metrics">
        <div class="summary-metric">
            <div class="metric-value">{top_l1_b_pct:.0f}%</div>
            <div class="metric-label">{top_l1_b}占比</div>
        </div>
        <div class="summary-metric">
            <div class="metric-value">{b4_count}</div>
            <div class="metric-label">B4局部重绘次数</div>
        </div>
    </div>
</div>"""

html_content = f'<section id="sec10">\n<h2>2.3 干预通道分析（B标签）</h2>\n{summary_html}\n' + "\n".join(charts) + '\n</section>'
(OUTPUT_DIR / "sec_10_gen_method.html").write_text(html_content, encoding="utf-8")
print("  第 2.3 节已保存 → sections/sec_10_gen_method.html")
