# -*- coding: utf-8 -*-
"""
第 5 节：图片上传与生成情况分析
2 张图表：图片数量分布、有图/无图环形图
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

print("生成第 5 节: 图片上传与生成情况分析...")

df = pd.read_pickle(PROCESSED_DIR / "interactions.pkl")
sessions_df = pd.read_pickle(PROCESSED_DIR / "sessions.pkl")

img_counts = df["image_count"]
has_img = (img_counts > 0).sum()
no_img = (img_counts == 0).sum()

# 相关性计算（不单独绘图，仅保留统计值用于文本描述）
# 注意：图片侧与文本侧口径必须一致，均取 Session 内"每轮平均"，
# 避免文本侧用总字数（sum）随轮次累计而虚高相关（total_chars 与轮次 r≈0.83）。
session_depth = df.groupby("session_id")["prompt_len"].mean().reset_index()
session_depth.rename(columns={"prompt_len": "avg_chars"}, inplace=True)
session_img = df.groupby("session_id").agg(
    avg_images=("image_count", "mean")
).reset_index()
session_img = session_img.merge(session_depth, on="session_id")
# Session 深度：平均图片数 vs 每轮平均字数（口径对齐，均为每轮均值）
r_pearson, p_pearson = stats.pearsonr(session_img["avg_images"], session_img["avg_chars"])
r_spearman, p_spearman = stats.spearmanr(session_img["avg_images"], session_img["avg_chars"])
# Session 轮次 vs 图片数
session_rounds = sessions_df[["session_id", "round_count"]]
session_img = session_img.merge(session_rounds, on="session_id")
r_rounds, p_rounds = stats.pearsonr(session_img["avg_images"], session_img["round_count"])
r_rounds_s, p_rounds_s = stats.spearmanr(session_img["avg_images"], session_img["round_count"])
# 交互级别
r2, p2 = stats.pearsonr(df["image_count"], df["prompt_len"])
r2s, p2s = stats.spearmanr(df["image_count"], df["prompt_len"])

def chart_note(text):
    return f'<div class="chart-note"><p><strong>数据处理：</strong>{text}</p></div>'

charts = []

# --- 5-1: 图片数量分布 ---
vc = img_counts.value_counts().sort_index()
charts.append(f'''<div class="analysis-text">
    <h3>1.5.1 上传图片数量分布</h3>
    <p>全部 {len(df)} 条交互中，上传图片数均值 {img_counts.mean():.1f} 张，中位数 {img_counts.median():.0f} 张，标准差 {img_counts.std():.1f} 张。范围 0-{int(img_counts.max())} 张。</p>
    <p>{has_img/len(df)*100:.1f}% 的交互包含至少 1 张上传参考图片，其中单张图片最为常见（{vc.get(1, 0)} 条，{vc.get(1, 0)/len(df)*100:.1f}%）。</p>
    <p><strong>图5.1.1 结论：</strong>绝大多数交互上传图片数在 0-2 张之间，1 张图片最为常见（{vc.get(1, 0)} 条，{vc.get(1, 0)/len(df)*100:.1f}%）。上传图片数同样呈右偏分布，均值 {img_counts.mean():.1f} 张。</p>
</div>''')
f1 = go.Figure()
f1.add_trace(go.Bar(x=[f"{i} 张" for i in vc.index], y=vc.values,
    text=[f"{v} ({v/len(df)*100:.1f}%)" for v in vc.values],
    textposition="outside", marker_color="#2563EB"))
layout(f1, "图5.1.1: 上传图片数量分布", "图片数量（张）", "频数")
f1.update_traces(textfont=dict(family=FF, size=FS_N))
charts.append(f1.to_html(full_html=False, include_plotlyjs=False))
charts.append(chart_note("从 uploaded_image_local_path 字段解析 JSON 列表，统计每次交互的上传图片数量。数据来源：session_data.xlsx。"))

# --- 5-2: 有图/无图环形图 ---
charts.append(f'''<div class="analysis-text">
    <p><strong>图5.1.2 结论：</strong>{has_img/len(df)*100:.1f}% 的交互包含至少 1 张上传参考图片（{has_img} 条），仅 {no_img/len(df)*100:.1f}% 为纯文本交互，说明以图辅文是设计师与 AI 工具协作的主流方式。</p>
</div>''')
f2 = go.Figure()
f2.add_trace(go.Pie(labels=["有图片", "无图片"], values=[has_img, no_img],
    hole=0.55, marker_colors=["#2563EB", "#D4D4D4"],
    textinfo="label+percent+value", textfont=dict(family=FF, size=14)))
layout(f2, "图5.1.2: 有/无上传图片比例")
charts.append(f2.to_html(full_html=False, include_plotlyjs=False))
charts.append(chart_note('基于 image_count > 0 判定"有图片"类别（至少一张上传参考图）。数据来源同图 5.1.1。'))

# --- 5.2 相关性分析（仅文本，无图）---
charts.append(f'''<div class="analysis-text">
    <h3>1.5.2 图片与文本量相关性</h3>
    <p>Session 深度（平均图片数 vs 每轮平均 Prompt 字数）：Pearson r = {r_pearson:.3f}（p = {p_pearson:.4f}），Spearman ρ = {r_spearman:.3f}（p = {p_spearman:.4f}）。</p>
    <p>Session 轮次（平均图片数 vs Session 轮次数）：Pearson r = {r_rounds:.3f}（p = {p_rounds:.4f}），Spearman ρ = {r_rounds_s:.3f}（p = {p_rounds_s:.4f}）。</p>
    <p>交互级别（上传图片数 vs 单条 Prompt 字数）：Pearson r = {r2:.3f}（p = {p2:.4f}），Spearman ρ = {r2s:.3f}（p = {p2s:.4f}）。</p>
    <p><strong>口径说明：</strong>为避免"总字数随轮次累计"造成的虚假相关，Session 级别的图片与文本均统一取<strong>每轮平均值</strong>（而非 Session 累计总量）。受样本量较大影响，三个维度的相关在统计上均达到显著（p 均 &lt; 0.05），但相关强度普遍较弱（|r| 约 0.10—0.32，其中交互级别最高，Pearson r = {r2:.2f}）。这表明上传图片较多的交互往往伴随略长的 Prompt，但关联强度有限——图片主要承载相对独立于文本篇幅与交互深度的设计意图信息，而非与之高度耦合。</p>
</div>''')

# --- 5.3 异常案例分析 ---
top_img_sessions = df[df["image_count"] >= 4].groupby("session_id").agg(
    max_imgs=("image_count", "max"),
    total_imgs=("image_count", "sum"),
    n_rounds=("timestamp", "count")
).reset_index()
top_img_sessions = top_img_sessions.nlargest(5, "max_imgs")

img_cards = ""
for _, r in top_img_sessions.iterrows():
    uid = r["session_id"].split("__")[0]
    img_cards += f'''<div class="outlier-card">
    <div class="oc-header">
        <code class="oc-sid">{r["session_id"]}</code>
        <span class="oc-metric">单轮最多: <strong>{int(r["max_imgs"])} 张</strong> | 共 <strong>{int(r["total_imgs"])} 张</strong></span>
    </div>
    <div class="oc-meta">用户: {uid} | 轮次: {int(r["n_rounds"])} 轮 | 平均 {r["total_imgs"]/r["n_rounds"]:.1f} 张/轮</div>
</div>'''

# 无图交互案例 — 找几个典型 session
no_img_mask = df["image_count"] == 0
no_img_sessions = df[no_img_mask].groupby("session_id").size().nlargest(5)
zero_img_cards = ""
for sid, cnt in no_img_sessions.items():
    uid = sid.split("__")[0]
    sdf = df[df["session_id"] == sid].sort_values("timestamp")
    full_txt = str(sdf.iloc[0]["prompt_text"]) if pd.notna(sdf.iloc[0]["prompt_text"]) else ""
    if full_txt and len(full_txt) > 100:
        disp = html.escape(full_txt[:100]) + "..."
        tooltip = f'<span class="ex-tooltip">{html.escape(full_txt)}</span>'
    elif full_txt:
        disp = html.escape(full_txt)
        tooltip = ""
    else:
        disp = "(缺失)"
        tooltip = ""
    zero_img_cards += f'''<div class="outlier-card">
    <div class="oc-header">
        <code class="oc-sid">{sid}</code>
        <span class="oc-metric">纯文本轮次: <strong>{cnt} 轮</strong></span>
    </div>
    <div class="oc-meta">用户: {uid}</div>
    <div class="oc-excerpts"><span class="ex-round">首轮</span><span class="ex-text">{disp}{tooltip}</span></div>
</div>'''

outlier_html = f'''<div class="analysis-text">
<h3>1.5.3 异常案例分析</h3>
<p>以下展示图片使用模式中的极端案例，点击展开查看详情。</p>
<details class="outlier-panel">
    <summary class="outlier-toggle">高频图片上传 Session（Top 5，按单轮最大图片数排序）</summary>
    <div class="outlier-cards">{img_cards}</div>
</details>
<details class="outlier-panel">
    <summary class="outlier-toggle">纯文本交互 Session（无上传图片，按轮次数 Top 5）</summary>
    <div class="outlier-cards">{zero_img_cards}</div>
</details>
</div>'''
charts.append(outlier_html)

# 章节摘要
summary_html = f"""
<div class="section-summary">
    <div class="summary-insight">
        <p><strong>核心发现：</strong>以图辅文是设计师与 AI 协作的主流模式——{has_img/len(df)*100:.1f}% 的交互包含上传参考图片，平均每次 {img_counts.mean():.1f} 张。图片上传量与 Session 深度及单条 Prompt 长度仅存在弱正相关（|r| 约 0.10—0.32，统计显著但效应量小），说明图片主要承载相对独立于文本篇幅的设计意图维度。</p>
    </div>
    <div class="summary-metrics">
        <div class="summary-metric">
            <div class="metric-value">{has_img/len(df)*100:.1f}%</div>
            <div class="metric-label">含图交互占比</div>
        </div>
        <div class="summary-metric">
            <div class="metric-value">{img_counts.mean():.1f}</div>
            <div class="metric-label">平均图片数</div>
        </div>
        <div class="summary-metric">
            <div class="metric-value">{img_counts.median():.0f}</div>
            <div class="metric-label">中位图片数</div>
        </div>
        <div class="summary-metric">
            <div class="metric-value">{img_counts.std():.1f}</div>
            <div class="metric-label">标准差</div>
        </div>
    </div>
</div>"""

html = f'<section id="sec5">\n<h2>1.5 图片上传特征分析</h2>\n{summary_html}\n' + "\n".join(charts) + '\n</section>'
(OUTPUT_DIR / "sec_05_image.html").write_text(html, encoding="utf-8")
print("第 5 节已保存")
