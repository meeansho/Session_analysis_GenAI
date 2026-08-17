# -*- coding: utf-8 -*-
"""第2.1 节：打标概览 —— 指标卡 + 标签体系说明 + 各维度覆盖率"""

from pathlib import Path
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


print("正在生成第 2.1 节：打标概览...")

# ============================================================
# 读取数据
# ============================================================
df = pd.read_excel(DATA_DIR / "全量数据_ABCD_全类全量复核订正版_人工抽检订正合并版.xlsx")
cb = pd.read_excel(DATA_DIR / "codebook.xlsx")

# 基础指标
# 新版数据每行 = 一条交互记录（prompt级），不再有语料单元拆分
total_prompts = len(df)  # 每行就是一条独立交互
total_sessions = df["session_id"].nunique()
total_dims = 4  # A/B/C/D

charts = []

# ============================================================
# 数据口径说明：Part 2 与 Part 1 数据量关系
# ============================================================
charts.append(f'''<div class="analysis-text">
    <p><strong>数据口径说明：</strong>从本节起，Part 2 的统计基于<strong>打标数据集</strong>（经人工抽检订正）。打标环节仅针对<strong>生成成功（success=1）</strong>的交互进行四维标注——生成失败（success=0）的请求未产生有效图片输出，无法进行干预方式、设计领域等标注，因此未纳入打标范围。本数据集共 {total_prompts:,} 条交互记录，与 Part 1 中生成成功的交互（success=1 共 3,563 条）相比少 1 条：该条记录的 Prompt 内容存在错误（仅含一个语义不明的字符），人工核查时判定为无效输入并从打标数据集中剔除，其余口径完全对齐。</p>
</div>''')

# ============================================================
# 2.1.1 指标卡
# ============================================================
charts.append(f'''<div class="stats-cards">
    <div class="stat-card">
        <div class="stat-number">{total_prompts:,}</div>
        <div class="stat-label">交互记录（Prompt）</div>
    </div>
    <div class="stat-card">
        <div class="stat-number">{total_sessions}</div>
        <div class="stat-label">Session</div>
    </div>
    <div class="stat-card">
        <div class="stat-number">{total_dims}</div>
        <div class="stat-label">标签维度</div>
    </div>
    <div class="stat-card">
        <div class="stat-number">{total_prompts / total_sessions:.1f}</div>
        <div class="stat-label">平均每Session交互数</div>
    </div>
</div>''')

# ============================================================
# 2.1.2 标签体系说明表格
# ============================================================
tag_system = [
    ("A. 任务阶段", "多选", "标记本轮交互的核心目的", "A1概念与设计生成、A2 方案深化与修改、A3 视觉表现与后期"),
    ("B. 干预通道", "多选", "AI 生图时的干预方式", "B1 文生图(纯语义)、B2 风格迁移、B3 空间结构约束、B4 局部重绘"),
    ("C. 方案类型", "Session级单选", "整个Session 所属的设计类型", "C1 建筑设计、C2 景观设计、C3 规划设计"),
    ("D. 操作对象", "多选(可为空)", "被操作的实体对象类型", "D1 建筑空间、D2 景观设施、D3 生态植被、D4 水体与滨水空间、D5 人物与配景物品"),
]

table_rows = ""
for dim, sel_type, desc, sub in tag_system:
    table_rows += f"<tr><td><strong>{dim}</strong></td><td>{sel_type}</td><td>{desc}</td><td>{sub}</td></tr>\n"

charts.append(f'''<div class="analysis-text">
    <h3>2.1.1 标签体系说明</h3>
    <p>打标采用四维标签体系，对每条交互记录（Prompt）进行标注，覆盖"做什么任务"（A）、"怎么做"（B）、"哪个领域"（C）、"操作什么对象"（D）四个分析角度。其中 C 标签为 Session 级标注（同一 Session 内所有交互共享同一 C 标签）。</p>
    <table class="overview-table">
        <thead><tr><th>维度</th><th>选择方式</th><th>说明</th><th>子分类</th></tr></thead>
        <tbody>{table_rows}</tbody>
    </table>
</div>''')

# ============================================================
# 2.1.3 各维度标签覆盖率
# ============================================================
a_coverage = df["任务阶段A"].notna().mean() * 100
b_coverage = df["干预通道B"].notna().mean() * 100
c_coverage = df["方案类型C"].notna().mean() * 100
d_coverage = df["操作对象D"].notna().mean() * 100

charts.append(f'''<div class="analysis-text">
    <h3>2.1.2 各维度标签覆盖率</h3>
    <p>不同维度的标签覆盖率（有标签值的交互记录占比）：</p>
    <table class="overview-table">
        <thead><tr><th>维度</th><th>已标注数</th><th>覆盖率</th></tr></thead>
        <tbody>
            <tr><td>A. 任务阶段</td><td>{df["任务阶段A"].notna().sum()}</td><td>{a_coverage:.1f}%</td></tr>
            <tr><td>B. 干预通道</td><td>{df["干预通道B"].notna().sum()}</td><td>{b_coverage:.1f}%</td></tr>
            <tr><td>C. 方案类型</td><td>{df["方案类型C"].notna().sum()}</td><td>{c_coverage:.1f}%</td></tr>
            <tr><td>D. 操作对象</td><td>{df["操作对象D"].notna().sum()}</td><td>{d_coverage:.1f}%</td></tr>
        </tbody>
    </table>
    <p>A/B/C 三个维度覆盖率均为 100%，D 维度（操作对象）覆盖率约 {d_coverage:.0f}%，因为并非每条交互都涉及可识别的实体对象操作。</p>
</div>''')

# ============================================================
# 组装 section HTML
# ============================================================
summary_html = f"""
<div class="section-summary">
    <div class="summary-insight">
        <p><strong>核心发现：</strong>共 {total_prompts:,} 条交互记录来自 {total_sessions} 个 Session，采用四维标签体系（任务阶段 A、干预通道 B、方案类型 C、操作对象 D）对每条交互进行标注。A/B/C 维度覆盖率 100%，D 维度覆盖率 {d_coverage:.0f}%。</p>
    </div>
    <div class="summary-metrics">
        <div class="summary-metric">
            <div class="metric-value">{total_prompts:,}</div>
            <div class="metric-label">交互记录</div>
        </div>
        <div class="summary-metric">
            <div class="metric-value">{total_sessions}</div>
            <div class="metric-label">Session</div>
        </div>
        <div class="summary-metric">
            <div class="metric-value">{total_dims}</div>
            <div class="metric-label">标签维度</div>
        </div>
    </div>
</div>"""

html_content = f'<section id="sec8">\n<h2>2.1 打标概览</h2>\n{summary_html}\n' + "\n".join(charts) + '\n</section>'
(OUTPUT_DIR / "sec_08_tagging_overview.html").write_text(html_content, encoding="utf-8")
print("  第 2.1 节已保存 → sections/sec_08_tagging_overview.html")
