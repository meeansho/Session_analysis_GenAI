# -*- coding: utf-8 -*-
"""
第 1-2 节：数据概览（含总结摘要）+ 数据清洗与 Session 划分方法
"""

import base64
import pickle
from pathlib import Path

import pandas as pd
import numpy as np

DATA_DIR = Path(__file__).parent.parent
PROCESSED_DIR = DATA_DIR / "processed_data"
OUTPUT_DIR = DATA_DIR / "sections"
OUTPUT_DIR.mkdir(exist_ok=True)

# 有效性检验核心结果图（base64 内嵌，保持报告单文件自包含）
_validity_img = DATA_DIR / "有效性分析_核心结果.png"
validity_img_b64 = base64.b64encode(_validity_img.read_bytes()).decode("ascii") if _validity_img.exists() else ""

print("生成第 1-2 节...")

# 加载数据
with open(PROCESSED_DIR / "shared.pkl", "rb") as f:
    shared = pickle.load(f)
raw_user_count = shared["raw_user_count"]
raw_interactions = shared["raw_interactions"]

df = pd.read_pickle(PROCESSED_DIR / "interactions.pkl")
sessions_df = pd.read_pickle(PROCESSED_DIR / "sessions.pkl")
users_df = pd.read_pickle(PROCESSED_DIR / "users.pkl")

cleaned_interactions = len(df)
cleaned_users = df["short_uid"].nunique()
cleaned_sessions = len(sessions_df)
time_start = df["timestamp"].min()
time_end = df["timestamp"].max()

# ============================================================
# 计算关键摘要指标
# ============================================================
# Session 特征
round_counts = sessions_df["round_count"]
mean_r, med_r = round_counts.mean(), round_counts.median()
bin_counts = sessions_df["round_bin"].value_counts().sort_index()
short_session_pct = (bin_counts.get("极短 (1-5轮)", 0) + bin_counts.get("短 (6-15轮)", 0)) / len(sessions_df) * 100
success_rate = df["success"].mean() * 100

# Prompt 特征
prompt_lens = df["prompt_len"]
mean_p, med_p = prompt_lens.mean(), prompt_lens.median()
prompt_bins = df["prompt_len_bin"].value_counts().sort_index()
short_pct = prompt_bins.get("短 (21-60字)", 0) / len(df) * 100
mid_pct = prompt_bins.get("中 (61-150字)", 0) / len(df) * 100

# 图片
img_counts = df["image_count"]
has_img_pct = (img_counts > 0).sum() / len(df) * 100

# 用户
sess_per_user = users_df["session_count"]
inter_per_user = users_df["total_interactions"]
med_s = sess_per_user.median()

# 时间
weekday_counts = df.groupby("weekday").size()
wkday_total = sum(weekday_counts.get(d, 0) for d in range(5))
wkday_pct = wkday_total / len(df) * 100
hour_counts = df.groupby("hour").size()
peak_hour = hour_counts.idxmax()
gaps = df["time_gap_seconds"].dropna()
med_gap_min = gaps.median() / 60
daily_counts = df.groupby("date").size().sort_index()
n_days = daily_counts.index.nunique()

# ============================================================
# Section 1: 数据概览
# ============================================================

# 摘要结论
summary_html = f"""
<div class="overview-summary">
    <h3>主要发现</h3>
    <div class="summary-grid">
        <div class="summary-item">
            <div class="summary-icon" style="background:var(--purple-100);color:var(--purple-700);">1</div>
            <div class="summary-text">
                <strong>Session 呈显著右偏分布</strong>：共 {cleaned_sessions} 个 Session，平均 {mean_r:.1f} 轮，中位数仅 {med_r:.0f} 轮，{short_session_pct:.0f}% 集中在 15 轮以内，少数长尾 Session（最大 {int(round_counts.max())} 轮）拉高均值。成功率 {success_rate:.1f}%，系统运行稳定。
            </div>
        </div>
        <div class="summary-item">
            <div class="summary-icon" style="background:var(--teal-100);color:var(--teal-700);">2</div>
            <div class="summary-text">
                <strong>Prompt 以短中长度为主</strong>：平均 {mean_p:.0f} 字，中位数 {med_p:.0f} 字，短中长度（21—150 字）合计占比 {short_pct + mid_pct:.0f}%。分布右偏，长 Prompt 延伸至 {int(prompt_lens.max())} 字但数量极少。
            </div>
        </div>
        <div class="summary-item">
            <div class="summary-icon" style="background:var(--blue-100);color:var(--blue-700);">3</div>
            <div class="summary-text">
                <strong>以图辅文是主流协作模式</strong>：{has_img_pct:.1f}% 的交互包含上传参考图片，平均每次 {img_counts.mean():.2f} 张。图片数量与 Session 轮次及 Prompt 长度仅呈弱相关（|r| 约 0.10—0.32），图片主要承载相对独立于文本篇幅的设计意图维度。
            </div>
        </div>
        <div class="summary-item">
            <div class="summary-icon" style="background:var(--amber-100);color:var(--amber-700);">4</div>
            <div class="summary-text">
                <strong>用户参与度呈明显的右偏和长尾分布</strong>：{cleaned_users} 位用户人均 {sess_per_user.mean():.1f} 个 Session，中位数仅 {med_s:.0f} 个，少数高频用户贡献绝大部分活动量，设计师群体内部存在显著的使用强度分化。
            </div>
        </div>
        <div class="summary-item">
            <div class="summary-icon" style="background:var(--rose-100);color:var(--rose-700);">5</div>
            <div class="summary-text">
                <strong>交互呈"工作时段锚定"特征</strong>：工作日交互占比 {wkday_pct:.1f}%，高峰集中在 {peak_hour}:00—{peak_hour+1}:00 时段，与设计师标准工作节奏吻合。Session 内轮次间隔中位数约 {med_gap_min:.0f} 分钟，交互节奏紧凑连续。覆盖 {n_days} 个有效日期，日间使用量相对稳定。
            </div>
        </div>
    </div>
</div>
"""

# 精简对比表：只保留交互记录数和用户数
rows = [
    ("指标", "原始数据", "清洗后数据"),
    ("交互记录数", f"{raw_interactions:,}", f"{cleaned_interactions:,}"),
    ("用户数", str(raw_user_count), str(cleaned_users)),
]

table_html = '<table class="overview-table">\n<thead>\n'
table_html += "<tr>" + "".join(f"<th>{rows[0][i]}</th>" for i in range(3)) + "</tr>\n</thead>\n<tbody>\n"
for row in rows[1:]:
    table_html += "<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>\n"
table_html += "</tbody>\n</table>"

# 数据清洗说明
cleaning_note = f"""
<div class="cleaning-note">
    <p>原始数据共 <strong>{raw_interactions:,}</strong> 条交互记录、<strong>{raw_user_count}</strong> 位用户。经清洗剔除 5 位与空间规划设计任务无关的用户（涉及海报设计、去水印、语言转换等内容），保留 <strong>{cleaned_interactions:,}</strong> 条记录、<strong>{cleaned_users}</strong> 位用户、<strong>{cleaned_sessions:,}</strong> 个 Session，覆盖 {time_start} 至 {time_end}（{n_days} 天）。</p>
</div>
"""

stats_cards = f"""
<div class="stats-cards">
    <div class="stat-card"><div class="stat-number">{cleaned_sessions:,}</div><div class="stat-label">总 Session 数</div></div>
    <div class="stat-card"><div class="stat-number">{cleaned_users}</div><div class="stat-label">活跃用户数</div></div>
    <div class="stat-card"><div class="stat-number">{cleaned_interactions:,}</div><div class="stat-label">总交互记录数</div></div>
    <div class="stat-card"><div class="stat-number">{n_days} 天</div><div class="stat-label">数据覆盖天数</div></div>
    <div class="stat-card"><div class="stat-number">{success_rate:.1f}%</div><div class="stat-label">总体成功率</div></div>
</div>
"""

sec1_html = f"""<h2>1.1 数据概览</h2>
{summary_html}
{stats_cards}
<h3>1.1.1 数据清洗前后对比</h3>
{cleaning_note}
{table_html}"""

# ============================================================
# Section 2: 清洗方法
# ============================================================
text_html = f"""
<div class="method-text">
    <h3>1.2.1 数据清洗与 Session 划分流程</h3>
    <ol>
        <li><strong>排序</strong>：基于 <code>user_id</code> 和 <code>timestamp</code> 对原始数据进行排序。</li>
        <li><strong>代码初步划分</strong>：根据时间间隔和 request 关系进行初步 Session 边界识别。</li>
        <li><strong>人工校验</strong>：对初步划分结果进行人工检查，验证 Session 边界的合理性。</li>
        <li><strong>交叉验证</strong>：结合 prompt 文本相似度进行交叉验证，对特殊情况（如 prompt 缺失）进行额外判定。</li>
    </ol>

    <h3>1.2.2 Session 定义与划分原则</h3>
    <p>Session 定义为<strong>"同一用户围绕同一核心设计意图，在时间和输入输出关系上连续发生的操作序列"</strong>。</p>
    <p>划分依据包括：用户身份（<code>user_id</code>）、时间连续性（<code>timestamp</code>）、输入输出关联（<code>request_id</code>）、以及 Prompt 文本相似度。</p>

    <h3>1.2.3 数据清洗与剔除标准</h3>
    <p>原始数据包含 <strong>{raw_user_count} 位用户</strong>的 {raw_interactions:,} 条交互记录。清洗后保留 <strong>{cleaned_users} 位用户</strong>的 {cleaned_interactions:,} 条记录。</p>
    <p>剔除的 5 位用户涉及的交互内容属于<strong>"与空间规划或设计任务无关的内容"</strong>（如海报设计、去水印、语言转换等）。</p>

    <h3>1.2.4 Session 划分有效性检验</h3>
    <p>为检验人工 Session 划分的信度与效度，采用<strong>双人背对背盲测</strong>：从 413 个 Session 中按操作步数等比例抽取 50 个（共 398 个相邻判断点），标注者在剥离时间戳、相似度等机器信号的前提下独立判断相邻操作是否属于同一设计意图，再与人工金标准比对。三条相互独立的证据一致支持"划分有效、可复现"：</p>
    <ul>
        <li><strong>支柱 A · 双人盲测（主证据）</strong>：评分者间信度 Cohen's Kappa = <strong>0.782</strong>（95%CI [0.69, 0.85]），边界识别 F1 = <strong>0.947</strong>（精确率 0.98 / 召回率 0.91），均远超门槛（Kappa ≥ 0.6、F1 ≥ 0.75）。</li>
        <li><strong>支柱 B · 内容相似度（独立旁证）</strong>：同一 Session 内相邻操作 Prompt 相似度中位 <strong>0.937</strong>，显著高于跨 Session 的 <strong>0.177</strong>（Mann-Whitney U，p ≈ 3×10⁻¹⁴⁷，Cliff's δ = 0.66 大效应）；即便间隔超 1 小时，类内相似度仍达 0.601，佐证"隔得久 ≠ 新任务"。</li>
        <li><strong>旁证 · 纯时间阈值（反证必要性）</strong>：仅按时间间隔自动切分，边界 F1 最高仅 <strong>0.31</strong>，远低于人工的 0.95，说明人工基于意图连续性的划分不可替代。</li>
    </ul>
    <p><strong>结论：</strong>三条独立证据方向完全一致，人工 Session 划分具备良好的信度与效度，可用于后续分析。</p>
    <div class="validity-figure">
        <img src="data:image/png;base64,{validity_img_b64}" alt="Session 划分有效性检验核心结果" />
        <div class="chart-note"><strong>图2.4.1</strong>：三支柱核心结果对比 —— 双人盲测一致性 Kappa（左）、类内/类间 Prompt 相似度中位（中）、纯时间切分与人工划分的边界 F1 差距（右）。</div>
    </div>

    <h3>1.2.5 数据分析方法</h3>
    <p>本报告采用<strong>描述性统计分析</strong>方法，聚焦于数据的分布特征、集中趋势、离散程度和变量间关联的描述，不做因果推断或统计建模。具体方法包括：</p>
    <ul>
        <li><strong>描述性统计量</strong>：使用均值、中位数、标准差、四分位数（Q1/Q3/IQR）、偏度（Skewness）、峰度（Kurtosis）刻画各变量的分布形态。</li>
        <li><strong>频率分布与分箱</strong>：对 Session 轮次（极短/短/中/长/超长）和 Prompt 字数（极短/短/中/长）进行分组统计，以直方图和柱状图呈现分布特征。</li>
        <li><strong>分布形态诊断</strong>：结合直方图、箱线图与偏度、峰度系数，刻画变量的偏态、长尾及离群点特征。</li>
        <li><strong>相关性分析</strong>：计算 Pearson 相关系数（线性相关）和 Spearman 等级相关系数（单调相关），评估图片数量与 Session 轮次、Prompt 字数之间的关联强度，并报告显著性水平（p 值）。</li>
        <li><strong>时间序列聚合</strong>：按星期、小时、日期维度对交互量进行聚合统计，通过热力图和折线图揭示时间分布模式。</li>
        <li><strong>用户级聚合</strong>：按用户汇总 Session 数和交互数，以直方图展示用户参与度的分布形态，识别群体内部差异。</li>
    </ul>
</div>
"""

sec2_html = f"<h2>1.2 数据清洗与 Session 划分</h2>\n{text_html}"

# 合并保存
combined = f'<section id="sec1">\n{sec1_html}\n</section>\n<hr>\n<section id="sec2">\n{sec2_html}\n</section>'
(OUTPUT_DIR / "sec_01_overview.html").write_text(combined, encoding="utf-8")
print("第 1-2 节已保存到 sections/sec_01_overview.html")
