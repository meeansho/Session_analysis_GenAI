# -*- coding: utf-8 -*-
"""
AI设计工具交互数据 —— 描述性统计分析报告生成脚本
读取 session_data.xlsx 和原始表2026-04.xlsx，生成完整的 HTML 分析报告。
"""

import json
import ast
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
from scipy import stats

warnings.filterwarnings("ignore")

# ============================================================
# 全局配置
# ============================================================
DATA_DIR = Path(r"F:\YANYI-2\GenAI\大作业\data_analysis")
SESSION_DATA_PATH = DATA_DIR / "session_data.xlsx"
RAW_DATA_PATH = DATA_DIR / "原始表2026-04.xlsx"
OUTPUT_PATH = DATA_DIR / "descriptive_analysis_report.html"

FONT_FAMILY = "Microsoft YaHei, SimHei, PingFang SC, sans-serif"
TITLE_FONT_SIZE = 18
AXIS_TITLE_FONT_SIZE = 13
TICK_FONT_SIZE = 11
ANNOTATION_FONT_SIZE = 12

PLOT_HEIGHT = 500
PLOT_WIDTH = 950

# 中文星期映射
WEEKDAY_NAMES_CN = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]


def apply_common_layout(fig, title, xlabel="", ylabel=""):
    """对图表应用统一的中文字体布局。"""
    fig.update_layout(
        title=dict(text=title, font=dict(size=TITLE_FONT_SIZE, family=FONT_FAMILY)),
        xaxis_title=dict(text=xlabel, font=dict(size=AXIS_TITLE_FONT_SIZE, family=FONT_FAMILY)),
        yaxis_title=dict(text=ylabel, font=dict(size=AXIS_TITLE_FONT_SIZE, family=FONT_FAMILY)),
        font=dict(family=FONT_FAMILY, size=TICK_FONT_SIZE),
        template="plotly_white",
        height=PLOT_HEIGHT,
        width=PLOT_WIDTH,
        margin=dict(l=80, r=40, t=80, b=60),
    )
    return fig


# ============================================================
# 数据加载与预处理
# ============================================================
def load_and_preprocess():
    """加载数据并进行全部预处理，返回 df, sessions_df, users_df, raw_df。"""
    print("正在加载数据...")

    # 加载清洗后数据
    df = pd.read_excel(SESSION_DATA_PATH)
    # 加载原始数据
    raw_df = pd.read_excel(RAW_DATA_PATH)

    # --- 解析 uploaded_image_local_path 得到图片数量 ---
    def count_images(path):
        if pd.isna(path):
            return 0
        path_str = str(path)
        if path_str.startswith("[") and path_str.endswith("]"):
            try:
                items = ast.literal_eval(path_str)
                return len(items)
            except (ValueError, SyntaxError):
                return max(1, path_str.count(",") + 1)
        return 1 if path_str.strip() else 0

    df["image_count"] = df["uploaded_image_local_path"].apply(count_images)

    # --- 解析 generation_params JSON ---
    def parse_generation_params(gp):
        if pd.isna(gp):
            return {"img_url_count": 0, "aspect_ratio": "", "image_size": "", "model": ""}
        try:
            data = json.loads(gp)
            img_urls = data.get("img_url", data.get("contents", []))
            if isinstance(img_urls, list):
                img_url_count = len(img_urls)
            else:
                img_url_count = 1 if img_urls else 0
            return {
                "img_url_count": img_url_count,
                "aspect_ratio": data.get("aspectRatio", data.get("size", "")),
                "image_size": data.get("imageSize", data.get("image_size", "")),
                "model": data.get("model", ""),
            }
        except (json.JSONDecodeError, TypeError):
            return {"img_url_count": 0, "aspect_ratio": "", "image_size": "", "model": ""}

    params_df = df["generation_params"].apply(parse_generation_params).apply(pd.Series)
    for col in params_df.columns:
        df[f"gp_{col}"] = params_df[col]

    # --- prompt 字数 ---
    df["prompt_len"] = df["prompt_text"].apply(lambda x: len(str(x)) if pd.notna(x) else 0)

    # --- 时间解析 ---
    df["timestamp_dt"] = pd.to_datetime(df["timestamp"])
    df["hour"] = df["timestamp_dt"].dt.hour
    df["weekday"] = df["timestamp_dt"].dt.dayofweek  # 0=周一
    df["date"] = df["timestamp_dt"].dt.date
    df["is_weekend"] = df["weekday"] >= 5

    # --- Session 级聚合 ---
    session_agg_list = []
    for sid, grp in df.groupby("session_id"):
        grp_sorted = grp.sort_values("timestamp_dt")
        start_time = grp_sorted["timestamp_dt"].min()
        end_time = grp_sorted["timestamp_dt"].max()
        duration_sec = (end_time - start_time).total_seconds()
        session_agg_list.append({
            "session_id": sid,
            "user_id": grp["user_id"].iloc[0],
            "short_uid": grp["short_uid"].iloc[0],
            "round_count": int(grp["round_index_in_session"].max()),
            "total_prompt_len": int(grp["prompt_len"].sum()),
            "avg_prompt_len": float(grp["prompt_len"].mean()),
            "total_images": int(grp["image_count"].sum()),
            "avg_images": float(grp["image_count"].mean()),
            "start_time": start_time,
            "end_time": end_time,
            "duration_hours": duration_sec / 3600.0,
            "success_rate": float(grp["success"].mean()),
            "split_reason": grp["session_split_reason"].iloc[0],
            "data_from": grp["data_from"].iloc[0],
        })
    sessions_df = pd.DataFrame(session_agg_list)

    # Session 轮次分箱
    round_bins = [0, 5, 15, 30, 60, 200]
    round_labels = ["极短 (1-5轮)", "短 (6-15轮)", "中 (16-30轮)", "长 (31-60轮)", "超长 (61+轮)"]
    sessions_df["round_bin"] = pd.cut(sessions_df["round_count"], bins=round_bins, labels=round_labels, right=True)

    # Prompt 长度分箱
    prompt_bins = [0, 20, 60, 150, 800]
    prompt_labels = ["极短 (≤20字)", "短 (21-60字)", "中 (61-150字)", "长 (151+字)"]
    df["prompt_len_bin"] = pd.cut(df["prompt_len"], bins=prompt_bins, labels=prompt_labels, right=True)

    # --- 用户级聚合 ---
    user_agg_list = []
    for uid, grp in df.groupby("short_uid"):
        user_agg_list.append({
            "short_uid": uid,
            "user_id": grp["user_id"].iloc[0],
            "session_count": grp["session_id"].nunique(),
            "total_interactions": len(grp),
            "avg_rounds_per_session": float(grp["session_round_count"].mean()),
            "avg_prompt_len": float(grp["prompt_len"].mean()),
            "total_images": int(grp["image_count"].sum()),
            "avg_images_per_round": float(grp["image_count"].mean()),
            "success_rate": float(grp["success"].mean()),
            "first_seen": grp["timestamp_dt"].min(),
            "last_seen": grp["timestamp_dt"].max(),
        })
    users_df = pd.DataFrame(user_agg_list)

    # 原始数据用户数
    raw_user_count = raw_df["user_id"].nunique()
    print(f"  清洗后数据: {len(df)} 条交互, {df['short_uid'].nunique()} 位用户, {df['session_id'].nunique()} 个 session")
    print(f"  原始数据: {len(raw_df)} 条交互, {raw_user_count} 位用户")

    return df, sessions_df, users_df, raw_df, raw_user_count


# ============================================================
# 第 1 节：数据概览
# ============================================================
def section1_data_overview(raw_df, df, sessions_df, raw_user_count):
    """生成数据概览 HTML 表格。"""
    raw_interactions = len(raw_df)
    raw_users = raw_user_count
    cleaned_interactions = len(df)
    cleaned_users = df["short_uid"].nunique()
    cleaned_sessions = len(sessions_df)
    time_start = df["timestamp"].min()
    time_end = df["timestamp"].max()
    a1_count = (df["data_from"] == "a1").sum()
    a2_count = (df["data_from"] == "a2").sum()

    rows = [
        ("指标", "原始数据", "清洗后数据"),
        ("交互记录数", f"{raw_interactions:,}", f"{cleaned_interactions:,}"),
        ("用户数", str(raw_users), str(cleaned_users)),
        ("Session 数", "—", f"{cleaned_sessions:,}"),
        ("数据来源 a1 / a2", "—", f"{a1_count:,} / {a2_count:,}"),
        ("时间范围", "—", f"{time_start} 至 {time_end}"),
        (
            "成功率",
            f"{raw_df['success'].mean() * 100:.2f}%",
            f"{df['success'].mean() * 100:.2f}%",
        ),
        (
            "平均每用户 Session 数",
            "—",
            f"{sessions_df.groupby('short_uid').size().mean():.1f}",
        ),
        (
            "平均 Session 轮次数",
            "—",
            f"{sessions_df['round_count'].mean():.2f}",
        ),
        (
            "平均 Prompt 字数",
            "—",
            f"{df['prompt_len'].mean():.1f}",
        ),
    ]

    table_html = '<table class="overview-table">\n'
    for i, row in enumerate(rows):
        tag = "th" if i == 0 else "td"
        table_html += "<tr>" + "".join(f"<{tag}>{cell}</{tag}>" for cell in row) + "</tr>\n"
    table_html += "</table>"

    # 额外统计信息卡片
    stats_html = f"""
    <div class="stats-cards">
        <div class="stat-card">
            <div class="stat-number">{cleaned_sessions:,}</div>
            <div class="stat-label">总 Session 数</div>
        </div>
        <div class="stat-card">
            <div class="stat-number">{cleaned_users}</div>
            <div class="stat-label">活跃用户数</div>
        </div>
        <div class="stat-card">
            <div class="stat-number">{cleaned_interactions:,}</div>
            <div class="stat-label">总交互记录数</div>
        </div>
        <div class="stat-card">
            <div class="stat-number">27 天</div>
            <div class="stat-label">数据覆盖天数</div>
        </div>
        <div class="stat-card">
            <div class="stat-number">97.16%</div>
            <div class="stat-label">总体成功率</div>
        </div>
    </div>
    """

    return f"<h2>1. 数据概览</h2>\n{stats_html}\n{table_html}"


# ============================================================
# 第 2 节：数据清洗与 Session 划分方法
# ============================================================
def section2_cleaning_methods(df):
    """生成数据清洗方法说明及 split_reason 分布图。"""
    # Split reason 统计
    reason_counts = df["session_split_reason"].value_counts()
    reason_labels_map = {
        "same_session": "同一 Session 继续",
        "prompt_similarity_below_threshold": "Prompt 相似度低于阈值",
        "time_gap_gt_threshold": "时间间隔超过阈值",
        "same_session_time_only_prompt_missing": "同一 Session（仅时间判定，Prompt 缺失）",
        "first_record_for_user": "用户首次记录",
    }
    labels = [reason_labels_map.get(k, k) for k in reason_counts.index]
    values = reason_counts.values
    percentages = [v / values.sum() * 100 for v in values]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=labels,
            y=values,
            text=[f"{v} ({p:.1f}%)" for v, p in zip(values, percentages)],
            textposition="outside",
            marker_color=["#2E86AB", "#A23B72", "#F18F01", "#C73E1D", "#3B1F2B"],
            hovertemplate="%{x}<br>数量: %{y}<br>占比: %{text}<extra></extra>",
        )
    )
    fig.update_xaxes(tickangle=25)
    apply_common_layout(fig, "图2-1: Session 划分原因分布", xlabel="划分原因", ylabel="交互记录数（条）")
    fig.update_traces(textfont=dict(family=FONT_FAMILY, size=ANNOTATION_FONT_SIZE))

    chart_html = fig.to_html(full_html=False, include_plotlyjs=False)

    text_html = """
    <div class="method-text">
        <h3>2.1 数据清洗与 Session 划分流程</h3>
        <ol>
            <li><strong>排序</strong>：基于 <code>user_id</code> 和 <code>timestamp</code> 对原始数据进行排序。</li>
            <li><strong>代码初步划分</strong>：根据时间间隔（相邻交互超过一定阈值即判定为新 Session）和 request 关系进行初步 Session 边界识别。</li>
            <li><strong>人工校验</strong>：对初步划分结果进行人工检查，验证 Session 边界的合理性。</li>
            <li><strong>交叉验证</strong>：结合 prompt 文本相似度进行交叉验证，对特殊情况（如 prompt 缺失）进行额外判定。</li>
        </ol>

        <h3>2.2 Session 定义与划分原则</h3>
        <p>Session 定义为<strong>"同一用户围绕同一核心设计意图，在时间和输入输出关系上连续发生的操作序列"</strong>。</p>
        <p>划分依据包括：用户身份（<code>user_id</code>）、时间连续性（<code>timestamp</code> 间隔）、输入输出关联（<code>request_id</code>）、以及 Prompt 文本相似度。</p>

        <h3>2.3 数据清洗与剔除标准</h3>
        <p>原始数据包含 <strong>51 位用户</strong>的 3,817 条交互记录。清洗后保留 <strong>46 位用户</strong>的 3,667 条记录。</p>
        <p>剔除的 5 位用户涉及的交互记录属于<strong>"与空间规划或设计任务无关的内容"</strong>，具体包括：海报设计（非空间设计任务）、去除水印（图像后期处理而非设计生成）、语言转换（非设计类操作）等。这些操作不属于本研究所关注的 AI 辅助空间/景观设计交互范畴。</p>
        <p>此外，部分记录的 <code>timestamp</code> 在原始处理流程中丢失，通过匹配 <code>request_id</code> 进行了时间戳恢复；无法恢复的记录在 Session 划分时根据相邻上下文进行了合理推断。最终仅有少量记录因关键字段缺失而未纳入分析。</p>

        <h3>2.4 Session 划分有效性检验</h3>
        <p>上图展示了每条交互记录所对应的 Session 划分原因分布：</p>
        <ul>
            <li><strong>时间间隔超过阈值</strong>（346 条，9.4%）：相邻交互的时间间隔过大，判定为新 Session 的起点。</li>
            <li><strong>Prompt 相似度低于阈值</strong>（947 条，25.8%）：相邻交互的 Prompt 语义差异显著，表明设计意图发生了切换。</li>
            <li><strong>同一 Session（仅时间判定，Prompt 缺失）</strong>（144 条，3.9%）：因 prompt 字段缺失，仅依赖时间间隔进行判定。</li>
            <li><strong>用户首次记录</strong>（42 条，1.1%）：每位用户的首条记录自动作为新 Session 起点。</li>
            <li><strong>同一 Session 继续</strong>（2,188 条，59.7%）：与前一条交互属于同一 Session。</li>
        </ul>
        <p>综合使用 Prompt 语义相似度（59.7% 的交互判定为同一 Session 继续）和时间间隔（9.4% 的交互因时间分割）两类互补机制，以及人工校验辅助，Session 划分结果具有较高的合理性。</p>
    </div>
    """

    return f"<h2>2. 数据清洗与 Session 划分方法</h2>\n{text_html}\n{chart_html}"


# ============================================================
# 第 3 节：Session 整体特征分析
# ============================================================
def section3_session_characteristics(df, sessions_df):
    """生成 Session 级别特征分析的 7 张图表。"""
    charts_html = []

    round_counts = sessions_df["round_count"]
    mean_r = round_counts.mean()
    med_r = round_counts.median()
    std_r = round_counts.std()
    skew_r = stats.skew(round_counts)
    kurt_r = stats.kurtosis(round_counts)

    # --- 3-1: 轮次直方图（线性） ---
    fig1 = go.Figure()
    fig1.add_trace(go.Histogram(x=round_counts, nbinsx=50, marker_color="#2E86AB", opacity=0.8, name="Session 数"))
    fig1.add_vline(x=mean_r, line_dash="dash", line_color="red", annotation_text=f"均值={mean_r:.1f}")
    fig1.add_vline(x=med_r, line_dash="dot", line_color="green", annotation_text=f"中位数={med_r:.0f}")
    apply_common_layout(
        fig1, "图3-1: Session 轮次分布（线性 Y 轴）", xlabel="Session 轮次数（轮）", ylabel="Session 数量（个）"
    )
    fig1.add_annotation(
        x=0.95, y=0.95, xref="paper", yref="paper", showarrow=False,
        text=f"N={len(round_counts)}<br>均值={mean_r:.2f}<br>中位数={med_r:.0f}<br>标准差={std_r:.2f}<br>偏度={skew_r:.2f}<br>峰度={kurt_r:.2f}",
        font=dict(size=ANNOTATION_FONT_SIZE, family=FONT_FAMILY),
        bgcolor="rgba(255,255,255,0.8)", bordercolor="#ccc",
    )
    charts_html.append(fig1.to_html(full_html=False, include_plotlyjs=False))

    # --- 3-2: 轮次直方图（对数 Y 轴） ---
    fig2 = go.Figure()
    fig2.add_trace(go.Histogram(x=round_counts, nbinsx=50, marker_color="#A23B72", opacity=0.8, name="Session 数"))
    fig2.add_vline(x=mean_r, line_dash="dash", line_color="red")
    fig2.add_vline(x=med_r, line_dash="dot", line_color="green")
    apply_common_layout(
        fig2, "图3-2: Session 轮次分布（对数 Y 轴）", xlabel="Session 轮次数（轮）", ylabel="Session 数量（个，对数刻度）"
    )
    fig2.update_yaxes(type="log")
    charts_html.append(fig2.to_html(full_html=False, include_plotlyjs=False))

    # --- 3-3: 箱线图（含离群值） ---
    fig3 = go.Figure()
    fig3.add_trace(go.Box(
        x=round_counts, name="Session 轮次", marker_color="#2E86AB",
        boxmean="sd",  # 显示均值和标准差
    ))
    q1 = round_counts.quantile(0.25)
    q3 = round_counts.quantile(0.75)
    iqr = q3 - q1
    apply_common_layout(fig3, "图3-3: Session 轮次箱线图（含离群值）", xlabel="Session 轮次数（轮）", ylabel="")
    fig3.add_annotation(
        x=0.95, y=0.95, xref="paper", yref="paper", showarrow=False,
        text=f"Q1={q1:.0f}<br>Q3={q3:.0f}<br>IQR={iqr:.0f}<br>中位数={med_r:.0f}",
        font=dict(size=ANNOTATION_FONT_SIZE, family=FONT_FAMILY),
        bgcolor="rgba(255,255,255,0.8)", bordercolor="#ccc",
    )
    charts_html.append(fig3.to_html(full_html=False, include_plotlyjs=False))

    # --- 3-4: 箱线图（不含离群值） ---
    fig4 = go.Figure()
    fig4.add_trace(go.Box(
        x=round_counts, name="Session 轮次", marker_color="#2E86AB",
        boxpoints=False,
    ))
    apply_common_layout(fig4, "图3-4: Session 轮次箱线图（去除离群值）", xlabel="Session 轮次数（轮）", ylabel="")
    charts_html.append(fig4.to_html(full_html=False, include_plotlyjs=False))

    # --- 3-5: 分箱柱状图 ---
    bin_counts = sessions_df["round_bin"].value_counts().sort_index()
    fig5 = go.Figure()
    colors_5 = ["#2E86AB", "#A23B72", "#F18F01", "#C73E1D", "#3B1F2B"]
    fig5.add_trace(go.Bar(
        x=bin_counts.index.tolist(),
        y=bin_counts.values,
        text=[f"{v} ({v/len(sessions_df)*100:.1f}%)" for v in bin_counts.values],
        textposition="outside",
        marker_color=colors_5[:len(bin_counts)],
    ))
    apply_common_layout(fig5, "图3-5: Session 轮次分箱分布", xlabel="Session 类型", ylabel="Session 数量（个）")
    fig5.update_traces(textfont=dict(family=FONT_FAMILY, size=ANNOTATION_FONT_SIZE))
    charts_html.append(fig5.to_html(full_html=False, include_plotlyjs=False))

    # --- 3-6: Q-Q 图 ---
    fig6 = go.Figure()
    (osm, osr), (slope, intercept, r) = stats.probplot(round_counts, dist="norm")
    fig6.add_trace(go.Scatter(x=osm, y=osr, mode="markers", name="样本分位数", marker=dict(color="#2E86AB", size=4, opacity=0.5)))
    fig6.add_trace(go.Scatter(
        x=osm, y=slope * osm + intercept, mode="lines",
        name=f"正态参考线 (R²={r**2:.4f})", line=dict(color="red", dash="dash"),
    ))
    apply_common_layout(fig6, "图3-6: Session 轮次 Q-Q 图（正态性检验）", xlabel="理论正态分位数", ylabel="样本分位数")
    charts_html.append(fig6.to_html(full_html=False, include_plotlyjs=False))

    # --- 3-7: 成功/失败环形图 ---
    success_count = int(df["success"].sum())
    fail_count = len(df) - success_count
    fig7 = go.Figure()
    fig7.add_trace(go.Pie(
        labels=["成功", "失败"],
        values=[success_count, fail_count],
        hole=0.55,
        marker_colors=["#2E86AB", "#C73E1D"],
        textinfo="label+percent+value",
        textfont=dict(family=FONT_FAMILY, size=14),
    ))
    apply_common_layout(fig7, "图3-7: 交互请求成功/失败比例", ylabel="")
    fig7.update_layout(showlegend=True, legend=dict(font=dict(family=FONT_FAMILY, size=12)))
    charts_html.append(fig7.to_html(full_html=False, include_plotlyjs=False))

    all_charts = "\n".join(charts_html)

    # 文字统计描述
    text_desc = f"""
    <div class="analysis-text">
        <h3>3.1 Session 轮次统计描述</h3>
        <p>对全部 {len(sessions_df)} 个 Session 的轮次数进行描述性统计：</p>
        <ul>
            <li><strong>集中趋势</strong>：均值 {mean_r:.2f} 轮，中位数 {med_r:.0f} 轮。均值显著大于中位数，表明数据存在右偏分布——少数长尾 Session 拉高了均值。</li>
            <li><strong>离散程度</strong>：标准差 {std_r:.2f} 轮，四分位距 IQR = {iqr:.0f} 轮。</li>
            <li><strong>范围</strong>：最小 1 轮，最大 {round_counts.max()} 轮。</li>
            <li><strong>分布形态</strong>：偏度 = {skew_r:.2f}（正偏/右偏），峰度 = {kurt_r:.2f}。Q-Q 图中样本点明显偏离参考对角线，说明分布严重偏离正态分布。</li>
        </ul>

        <h3>3.2 Session 长度分类</h3>
        <p>将 Session 按轮次数分为五类：</p>
        <ul>
            <li><strong>极短 Session（1-5 轮）</strong>：{(sessions_df['round_bin'] == '极短 (1-5轮)').sum()} 个（{(sessions_df['round_bin'] == '极短 (1-5轮)').sum()/len(sessions_df)*100:.1f}%）</li>
            <li><strong>短 Session（6-15 轮）</strong>：{(sessions_df['round_bin'] == '短 (6-15轮)').sum()} 个（{(sessions_df['round_bin'] == '短 (6-15轮)').sum()/len(sessions_df)*100:.1f}%）</li>
            <li><strong>中等 Session（16-30 轮）</strong>：{(sessions_df['round_bin'] == '中 (16-30轮)').sum()} 个（{(sessions_df['round_bin'] == '中 (16-30轮)').sum()/len(sessions_df)*100:.1f}%）</li>
            <li><strong>长 Session（31-60 轮）</strong>：{(sessions_df['round_bin'] == '长 (31-60轮)').sum()} 个（{(sessions_df['round_bin'] == '长 (31-60轮)').sum()/len(sessions_df)*100:.1f}%）</li>
            <li><strong>超长 Session（61+ 轮）</strong>：{(sessions_df['round_bin'] == '超长 (61+轮)').sum()} 个（{(sessions_df['round_bin'] == '超长 (61+轮)').sum()/len(sessions_df)*100:.1f}%）</li>
        </ul>
        <p>{((sessions_df['round_bin'] == '极短 (1-5轮)').sum() + (sessions_df['round_bin'] == '短 (6-15轮)').sum())/len(sessions_df)*100:.1f}% 的 Session 集中在 15 轮以内，超长 Session 仅占 1.0%。</p>

        <h3>3.3 成功/失败统计</h3>
        <p>在全部 {len(df)} 条交互请求中，成功 {success_count} 条（{df['success'].mean()*100:.2f}%），失败 {fail_count} 条（{fail_count/len(df)*100:.2f}%）。失败记录占比极低。</p>
    </div>
    """

    return f"<h2>3. Session 整体特征分析</h2>\n{text_desc}\n{all_charts}"


# ============================================================
# 第 4 节：Prompt 特征分析
# ============================================================
def section4_prompt_characteristics(df):
    """生成 Prompt 特征分析的 5 张图表。"""
    charts_html = []

    prompt_lens = df["prompt_len"]
    mean_p = prompt_lens.mean()
    med_p = prompt_lens.median()
    std_p = prompt_lens.std()
    q1_p = prompt_lens.quantile(0.25)
    q3_p = prompt_lens.quantile(0.75)
    iqr_p = q3_p - q1_p
    skew_p = stats.skew(prompt_lens)
    kurt_p = stats.kurtosis(prompt_lens)

    # --- 4-1: 直方图（线性）---
    fig1 = go.Figure()
    fig1.add_trace(go.Histogram(x=prompt_lens, nbinsx=60, marker_color="#3B1F2B", opacity=0.8, name="交互数"))
    fig1.add_vline(x=mean_p, line_dash="dash", line_color="red", annotation_text=f"均值={mean_p:.1f}")
    fig1.add_vline(x=med_p, line_dash="dot", line_color="green", annotation_text=f"中位数={med_p:.0f}")
    apply_common_layout(fig1, "图4-1: Prompt 字数分布（线性 Y 轴）", xlabel="Prompt 字数（字）", ylabel="交互次数（次）")
    fig1.add_annotation(
        x=0.95, y=0.95, xref="paper", yref="paper", showarrow=False,
        text=f"N={len(prompt_lens)}<br>均值={mean_p:.1f}<br>中位数={med_p:.0f}<br>标准差={std_p:.1f}<br>偏度={skew_p:.2f}<br>峰度={kurt_p:.2f}",
        font=dict(size=ANNOTATION_FONT_SIZE, family=FONT_FAMILY),
        bgcolor="rgba(255,255,255,0.8)", bordercolor="#ccc",
    )
    charts_html.append(fig1.to_html(full_html=False, include_plotlyjs=False))

    # --- 4-2: 直方图（对数 Y）---
    fig2 = go.Figure()
    fig2.add_trace(go.Histogram(x=prompt_lens, nbinsx=60, marker_color="#A23B72", opacity=0.8, name="交互数"))
    fig2.add_vline(x=mean_p, line_dash="dash", line_color="red")
    fig2.add_vline(x=med_p, line_dash="dot", line_color="green")
    apply_common_layout(fig2, "图4-2: Prompt 字数分布（对数 Y 轴）", xlabel="Prompt 字数（字）", ylabel="交互次数（次，对数刻度）")
    fig2.update_yaxes(type="log")
    charts_html.append(fig2.to_html(full_html=False, include_plotlyjs=False))

    # --- 4-3: 箱线图 ---
    fig3 = go.Figure()
    fig3.add_trace(go.Box(x=prompt_lens, name="Prompt 字数", marker_color="#3B1F2B", boxmean="sd"))
    apply_common_layout(fig3, "图4-3: Prompt 字数箱线图", xlabel="Prompt 字数（字）", ylabel="")
    fig3.add_annotation(
        x=0.95, y=0.95, xref="paper", yref="paper", showarrow=False,
        text=f"Q1={q1_p:.0f}<br>Q3={q3_p:.0f}<br>IQR={iqr_p:.0f}<br>中位数={med_p:.0f}",
        font=dict(size=ANNOTATION_FONT_SIZE, family=FONT_FAMILY),
        bgcolor="rgba(255,255,255,0.8)", bordercolor="#ccc",
    )
    charts_html.append(fig3.to_html(full_html=False, include_plotlyjs=False))

    # --- 4-4: 分箱柱状图 ---
    bin_counts = df["prompt_len_bin"].value_counts().sort_index()
    fig4 = go.Figure()
    colors_4 = ["#2E86AB", "#A23B72", "#F18F01", "#C73E1D"]
    fig4.add_trace(go.Bar(
        x=bin_counts.index.tolist(),
        y=bin_counts.values,
        text=[f"{v} ({v/len(df)*100:.1f}%)" for v in bin_counts.values],
        textposition="outside",
        marker_color=colors_4[:len(bin_counts)],
    ))
    apply_common_layout(fig4, "图4-4: Prompt 长度分箱分布", xlabel="Prompt 类型", ylabel="交互次数（次）")
    fig4.update_traces(textfont=dict(family=FONT_FAMILY, size=ANNOTATION_FONT_SIZE))
    charts_html.append(fig4.to_html(full_html=False, include_plotlyjs=False))

    # --- 4-5: Q-Q 图 ---
    fig5 = go.Figure()
    (osm, osr), (slope, intercept, r) = stats.probplot(prompt_lens, dist="norm")
    fig5.add_trace(go.Scatter(x=osm, y=osr, mode="markers", name="样本分位数", marker=dict(color="#3B1F2B", size=3, opacity=0.3)))
    fig5.add_trace(go.Scatter(
        x=osm, y=slope * osm + intercept, mode="lines",
        name=f"正态参考线 (R²={r**2:.4f})", line=dict(color="red", dash="dash"),
    ))
    apply_common_layout(fig5, "图4-5: Prompt 字数 Q-Q 图（正态性检验）", xlabel="理论正态分位数", ylabel="样本分位数")
    charts_html.append(fig5.to_html(full_html=False, include_plotlyjs=False))

    all_charts = "\n".join(charts_html)

    # 找出极端案例
    max_prompt_idx = prompt_lens.idxmax()
    min_prompt_idx = prompt_lens[prompt_lens > 0].idxmin() if (prompt_lens > 0).any() else None
    max_prompt_text = str(df.loc[max_prompt_idx, "prompt_text"])[:200] if pd.notna(df.loc[max_prompt_idx, "prompt_text"]) else "（缺失）"

    text_desc = f"""
    <div class="analysis-text">
        <h3>4.1 Prompt 字数统计描述</h3>
        <p>对全部 {len(df)} 条交互的 Prompt 文本字数进行描述性统计：</p>
        <ul>
            <li><strong>集中趋势</strong>：均值 {mean_p:.1f} 字，中位数 {med_p:.0f} 字。</li>
            <li><strong>离散程度</strong>：标准差 {std_p:.1f} 字，四分位距 IQR = {iqr_p:.0f} 字（Q1 = {q1_p:.0f}，Q3 = {q3_p:.0f}）。</li>
            <li><strong>范围</strong>：最小 {prompt_lens.min():.0f} 字，最大 {prompt_lens.max():.0f} 字。</li>
            <li><strong>分布形态</strong>：偏度 = {skew_p:.2f}（正偏/右偏），峰度 = {kurt_p:.2f}。与 Session 轮次类似，Prompt 字数分布明显偏离正态分布，呈右偏态。</li>
            <li><strong>缺失情况</strong>：{df['prompt_text'].isna().sum()} 条交互的 Prompt 文本缺失（占 {df['prompt_text'].isna().sum()/len(df)*100:.2f}%），缺失记录的 prompt_len 计为 0。</li>
        </ul>

        <h3>4.2 Prompt 长度分类</h3>
        <ul>
            <li>极短 Prompt（≤20 字）：{bin_counts.get('极短 (≤20字)', 0)} 条</li>
            <li>短 Prompt（21-60 字）：{bin_counts.get('短 (21-60字)', 0)} 条</li>
            <li>中等 Prompt（61-150 字）：{bin_counts.get('中 (61-150字)', 0)} 条</li>
            <li>长 Prompt（151+ 字）：{bin_counts.get('长 (151+字)', 0)} 条</li>
        </ul>

        <h3>4.3 极端案例</h3>
        <p><strong>最长 Prompt</strong>（{prompt_lens.max():.0f} 字）：</p>
        <blockquote>{max_prompt_text}...</blockquote>
    </div>
    """

    return f"<h2>4. Prompt 特征分析</h2>\n{text_desc}\n{all_charts}"


# ============================================================
# 第 5 节：图片上传与生成情况分析
# ============================================================
def section5_image_characteristics(df, sessions_df):
    """生成图片上传与生成情况分析的 4 张图表。"""
    charts_html = []

    img_counts = df["image_count"]
    has_img = (img_counts > 0).sum()
    no_img = (img_counts == 0).sum()

    # --- 5-1: 图片数量分布柱状图 ---
    vc = img_counts.value_counts().sort_index()
    fig1 = go.Figure()
    fig1.add_trace(go.Bar(
        x=[f"{i} 张" for i in vc.index],
        y=vc.values,
        text=[f"{v} ({v/len(df)*100:.1f}%)" for v in vc.values],
        textposition="outside",
        marker_color="#2E86AB",
    ))
    apply_common_layout(fig1, "图5-1: 上传图片数量分布", xlabel="图片数量（张）", ylabel="交互次数（次）")
    fig1.update_traces(textfont=dict(family=FONT_FAMILY, size=ANNOTATION_FONT_SIZE))
    charts_html.append(fig1.to_html(full_html=False, include_plotlyjs=False))

    # --- 5-2: 有图/无图环形图 ---
    fig2 = go.Figure()
    fig2.add_trace(go.Pie(
        labels=["有图片", "无图片"],
        values=[has_img, no_img],
        hole=0.55,
        marker_colors=["#2E86AB", "#C73E1D"],
        textinfo="label+percent+value",
        textfont=dict(family=FONT_FAMILY, size=14),
    ))
    apply_common_layout(fig2, "图5-2: 交互请求中有/无上传图片比例", ylabel="")
    charts_html.append(fig2.to_html(full_html=False, include_plotlyjs=False))

    # --- 5-3: 图片数量 vs Session 长度散点图 ---
    # 聚合到 session 级别
    session_img = df.groupby("session_id").agg(
        avg_images=("image_count", "mean"),
        round_count=("round_index_in_session", "max"),
    ).reset_index()

    r_pearson, p_pearson = stats.pearsonr(session_img["avg_images"], session_img["round_count"])
    r_spearman, p_spearman = stats.spearmanr(session_img["avg_images"], session_img["round_count"])

    fig3 = go.Figure()
    fig3.add_trace(go.Scatter(
        x=session_img["avg_images"], y=session_img["round_count"],
        mode="markers", marker=dict(size=8, opacity=0.5, color="#2E86AB"),
        name="Session",
    ))
    # 趋势线
    z = np.polyfit(session_img["avg_images"], session_img["round_count"], 1)
    p_line = np.poly1d(z)
    x_range = np.linspace(session_img["avg_images"].min(), session_img["avg_images"].max(), 100)
    fig3.add_trace(go.Scatter(
        x=x_range, y=p_line(x_range), mode="lines",
        name=f"线性拟合", line=dict(color="red", dash="dash"),
    ))
    apply_common_layout(
        fig3, "图5-3: 平均上传图片数 vs Session 轮次", xlabel="Session 平均上传图片数（张/轮）", ylabel="Session 轮次数（轮）"
    )
    fig3.add_annotation(
        x=0.95, y=0.95, xref="paper", yref="paper", showarrow=False,
        text=f"Pearson r={r_pearson:.3f}, p={p_pearson:.4f}<br>Spearman ρ={r_spearman:.3f}, p={p_spearman:.4f}",
        font=dict(size=ANNOTATION_FONT_SIZE, family=FONT_FAMILY),
        bgcolor="rgba(255,255,255,0.8)", bordercolor="#ccc",
    )
    charts_html.append(fig3.to_html(full_html=False, include_plotlyjs=False))

    # --- 5-4: 图片数量 vs Prompt 长度散点图 ---
    r2, p2 = stats.pearsonr(df["image_count"], df["prompt_len"])
    r2s, p2s = stats.spearmanr(df["image_count"], df["prompt_len"])

    fig4 = go.Figure()
    fig4.add_trace(go.Histogram2dContour(
        x=df["image_count"], y=df["prompt_len"],
        colorscale="Viridis", reversescale=False,
    ))
    fig4.add_trace(go.Scatter(
        x=df["image_count"], y=df["prompt_len"],
        mode="markers", marker=dict(size=3, opacity=0.15, color="#3B1F2B"),
        name="交互记录", showlegend=False,
    ))
    apply_common_layout(
        fig4, "图5-4: 上传图片数 vs Prompt 字数", xlabel="上传图片数（张）", ylabel="Prompt 字数（字）"
    )
    fig4.add_annotation(
        x=0.95, y=0.95, xref="paper", yref="paper", showarrow=False,
        text=f"Pearson r={r2:.3f}, p={p2:.4f}<br>Spearman ρ={r2s:.3f}, p={p2s:.4f}",
        font=dict(size=ANNOTATION_FONT_SIZE, family=FONT_FAMILY),
        bgcolor="rgba(255,255,255,0.8)", bordercolor="#ccc",
    )
    charts_html.append(fig4.to_html(full_html=False, include_plotlyjs=False))

    all_charts = "\n".join(charts_html)

    text_desc = f"""
    <div class="analysis-text">
        <h3>5.1 上传图片数量统计</h3>
        <p>对全部 {len(df)} 条交互的上传图片数量进行统计：均值 {img_counts.mean():.2f} 张，中位数 {img_counts.median():.0f} 张，标准差 {img_counts.std():.2f} 张。范围 0-{int(img_counts.max())} 张。</p>
        <p>绝大多数交互（{has_img/len(df)*100:.1f}%）包含至少 1 张上传参考图片，其中以单张图片最为常见（{vc.get(1, 0)} 条，{vc.get(1, 0)/len(df)*100:.1f}%）。</p>

        <h3>5.2 图片数量与 Session 特征的关系</h3>
        <p>在 Session 级别分析平均上传图片数量与 Session 轮次的关系：Pearson 相关系数 r = {r_pearson:.3f}（p = {p_pearson:.4f}），Spearman 秩相关系数 ρ = {r_spearman:.3f}（p = {p_spearman:.4f}）。</p>
        <p>在交互级别分析上传图片数与 Prompt 字数的关系：Pearson r = {r2:.3f}（p = {p2:.4f}），Spearman ρ = {r2s:.3f}（p = {p2s:.4f}）。</p>
        <p>相关系数均较低，表明在上传图片数量与 Session 轮次或 Prompt 字数之间，没有观察到明显的线性或单调相关关系。</p>
    </div>
    """

    return f"<h2>5. 图片上传与生成情况分析</h2>\n{text_desc}\n{all_charts}"


# ============================================================
# 第 6 节：用户层面的 Session 分布
# ============================================================
def section6_user_distribution(df, sessions_df, users_df):
    """生成用户层面分析的 4 张图表。"""
    charts_html = []

    # --- 6-1: 每用户 Session 数量直方图 ---
    sess_per_user = users_df["session_count"]
    mean_s = sess_per_user.mean()
    med_s = sess_per_user.median()
    fig1 = go.Figure()
    fig1.add_trace(go.Histogram(x=sess_per_user, nbinsx=25, marker_color="#2E86AB", opacity=0.8, name="用户数"))
    fig1.add_vline(x=mean_s, line_dash="dash", line_color="red", annotation_text=f"均值={mean_s:.1f}")
    fig1.add_vline(x=med_s, line_dash="dot", line_color="green", annotation_text=f"中位数={med_s:.0f}")
    apply_common_layout(fig1, "图6-1: 每用户 Session 数量分布", xlabel="Session 数（个）", ylabel="用户数（人）")
    fig1.add_annotation(
        x=0.95, y=0.95, xref="paper", yref="paper", showarrow=False,
        text=f"均值={mean_s:.1f}<br>中位数={med_s:.0f}<br>最大={sess_per_user.max():.0f}",
        font=dict(size=ANNOTATION_FONT_SIZE, family=FONT_FAMILY),
        bgcolor="rgba(255,255,255,0.8)", bordercolor="#ccc",
    )
    charts_html.append(fig1.to_html(full_html=False, include_plotlyjs=False))

    # --- 6-2: 每用户交互数直方图 ---
    inter_per_user = users_df["total_interactions"]
    mean_i = inter_per_user.mean()
    med_i = inter_per_user.median()
    fig2 = go.Figure()
    fig2.add_trace(go.Histogram(x=inter_per_user, nbinsx=25, marker_color="#A23B72", opacity=0.8, name="用户数"))
    fig2.add_vline(x=mean_i, line_dash="dash", line_color="red", annotation_text=f"均值={mean_i:.1f}")
    fig2.add_vline(x=med_i, line_dash="dot", line_color="green", annotation_text=f"中位数={med_i:.0f}")
    apply_common_layout(fig2, "图6-2: 每用户交互数量分布", xlabel="交互数（条）", ylabel="用户数（人）")
    fig2.add_annotation(
        x=0.95, y=0.95, xref="paper", yref="paper", showarrow=False,
        text=f"均值={mean_i:.1f}<br>中位数={med_i:.0f}<br>最大={inter_per_user.max():.0f}",
        font=dict(size=ANNOTATION_FONT_SIZE, family=FONT_FAMILY),
        bgcolor="rgba(255,255,255,0.8)", bordercolor="#ccc",
    )
    charts_html.append(fig2.to_html(full_html=False, include_plotlyjs=False))

    # --- 6-3: 用户级 Session 轮次箱线图 ---
    # 按 median session round count 排序用户
    user_median_rounds = df.groupby("short_uid")["session_round_count"].median().sort_values()
    sorted_uids = user_median_rounds.index.tolist()

    fig3 = go.Figure()
    for i, uid in enumerate(sorted_uids):
        user_rounds = df[df["short_uid"] == uid]["session_round_count"]
        fig3.add_trace(go.Box(
            y=user_rounds, name=str(uid), marker_color="#2E86AB",
            showlegend=False,
        ))
    apply_common_layout(
        fig3, "图6-3: 各用户参与 Session 的轮次分布（按中位数排序）",
        xlabel="用户", ylabel="Session 轮次数（轮）"
    )
    fig3.update_layout(height=550)
    charts_html.append(fig3.to_html(full_html=False, include_plotlyjs=False))

    # --- 6-4: 用户级 Prompt 长度箱线图 ---
    user_median_prompt = df.groupby("short_uid")["prompt_len"].median().sort_values()
    sorted_uids_p = user_median_prompt.index.tolist()

    fig4 = go.Figure()
    for i, uid in enumerate(sorted_uids_p):
        user_prompts = df[df["short_uid"] == uid]["prompt_len"]
        fig4.add_trace(go.Box(
            y=user_prompts, name=str(uid), marker_color="#A23B72",
            showlegend=False,
        ))
    apply_common_layout(
        fig4, "图6-4: 各用户 Prompt 字数分布（按中位数排序）",
        xlabel="用户", ylabel="Prompt 字数（字）"
    )
    fig4.update_layout(height=550)
    charts_html.append(fig4.to_html(full_html=False, include_plotlyjs=False))

    all_charts = "\n".join(charts_html)

    text_desc = f"""
    <div class="analysis-text">
        <h3>6.1 用户参与度统计</h3>
        <p>在 {len(users_df)} 位用户中：</p>
        <ul>
            <li>每用户 Session 数：均值 {mean_s:.1f} 个，中位数 {med_s:.0f} 个，范围 {int(sess_per_user.min())}-{int(sess_per_user.max())} 个。</li>
            <li>每用户交互次数：均值 {mean_i:.1f} 条，中位数 {med_i:.0f} 条，范围 {int(inter_per_user.min())}-{int(inter_per_user.max())} 条。</li>
        </ul>
        <p>用户参与度呈右偏分布：少数用户产生了大量 Session 和交互，大多数用户的 Session 数和交互数相对较低。</p>

        <h3>6.2 用户间差异</h3>
        <p>图6-3 和图6-4 分别展示了各用户在 Session 轮次和 Prompt 字数方面的分布差异。不同用户之间存在明显的个体差异：部分用户倾向于进行较多轮次的连续交互，部分用户的 Prompt 普遍较长。这种差异可能与用户的使用习惯、任务复杂度或设计需求有关。</p>
    </div>
    """

    return f"<h2>6. 用户层面的 Session 分布</h2>\n{text_desc}\n{all_charts}"


# ============================================================
# 第 7 节：时间分布分析
# ============================================================
def section7_time_distribution(df, sessions_df):
    """生成时间分布分析的 5 张图表。"""
    charts_html = []

    # --- 7-1: 星期分布 ---
    weekday_counts = df.groupby("weekday").size()
    colors_wd = ["#2E86AB" if d < 5 else "#C73E1D" for d in range(7)]
    fig1 = go.Figure()
    fig1.add_trace(go.Bar(
        x=WEEKDAY_NAMES_CN,
        y=[weekday_counts.get(d, 0) for d in range(7)],
        text=[f"{weekday_counts.get(d, 0)}" for d in range(7)],
        textposition="outside",
        marker_color=colors_wd,
    ))
    apply_common_layout(fig1, "图7-1: 星期分布（工作日 vs 周末）", xlabel="星期", ylabel="交互次数（次）")
    fig1.update_traces(textfont=dict(family=FONT_FAMILY, size=ANNOTATION_FONT_SIZE))
    # 添加图例
    fig1.add_trace(go.Scatter(
        x=[None], y=[None], mode="markers",
        marker=dict(size=12, color="#2E86AB"), name="工作日", showlegend=True,
    ))
    fig1.add_trace(go.Scatter(
        x=[None], y=[None], mode="markers",
        marker=dict(size=12, color="#C73E1D"), name="周末", showlegend=True,
    ))
    charts_html.append(fig1.to_html(full_html=False, include_plotlyjs=False))

    # --- 7-2: 小时分布 ---
    hour_counts = df.groupby("hour").size()
    fig2 = go.Figure()
    colors_h = ["#C73E1D" if 14 <= h <= 17 else "#2E86AB" for h in range(24)]
    fig2.add_trace(go.Bar(
        x=[f"{h:02d}:00" for h in range(24)],
        y=[hour_counts.get(h, 0) for h in range(24)],
        marker_color=colors_h,
    ))
    # 用 semi-transparent rectangle 标注高峰
    fig2.add_vrect(x0=13.5, x1=17.5, fillcolor="#C73E1D", opacity=0.1, line_width=0, annotation_text="高峰时段", annotation_position="top")
    apply_common_layout(fig2, "图7-2: 小时分布（14:00-17:00 为高峰时段）", xlabel="小时", ylabel="交互次数（次）")
    charts_html.append(fig2.to_html(full_html=False, include_plotlyjs=False))

    # --- 7-3: 轮次间隔时间直方图 ---
    gaps = df["time_gap_seconds"].dropna()
    # 分段
    gap_bins_edges = [0, 60, 300, 600, 1800, 3600, 7200, 86400, 1e6]
    gap_bins_labels = ["<1分钟", "1-5分钟", "5-10分钟", "10-30分钟", "30-60分钟", "1-2小时", "2-24小时", ">24小时"]
    gap_binned = pd.cut(gaps, bins=gap_bins_edges, labels=gap_bins_labels, right=True)
    gap_counts = gap_binned.value_counts().sort_index()

    fig3 = go.Figure()
    fig3.add_trace(go.Bar(
        x=gap_counts.index.tolist(),
        y=gap_counts.values,
        text=[f"{v} ({v/gap_counts.sum()*100:.1f}%)" for v in gap_counts.values],
        textposition="outside",
        marker_color="#F18F01",
    ))
    apply_common_layout(fig3, "图7-3: Session 内轮次间隔时间分布", xlabel="时间间隔", ylabel="次数（次）")
    fig3.update_traces(textfont=dict(family=FONT_FAMILY, size=ANNOTATION_FONT_SIZE))
    fig3.add_annotation(
        x=0.95, y=0.95, xref="paper", yref="paper", showarrow=False,
        text=f"中位数={gaps.median():.0f}秒<br>均值={gaps.mean():.0f}秒",
        font=dict(size=ANNOTATION_FONT_SIZE, family=FONT_FAMILY),
        bgcolor="rgba(255,255,255,0.8)", bordercolor="#ccc",
    )
    charts_html.append(fig3.to_html(full_html=False, include_plotlyjs=False))

    # --- 7-4: 热力图 星期 × 小时 ---
    heatmap_data = df.groupby(["weekday", "hour"]).size().unstack(fill_value=0)
    # 确保有完整的 7×24 矩阵
    heatmap_full = pd.DataFrame(0, index=range(7), columns=range(24))
    for wd in heatmap_data.index:
        for hr in heatmap_data.columns:
            heatmap_full.loc[wd, hr] = heatmap_data.loc[wd, hr] if hr in heatmap_data.columns else 0

    fig4 = go.Figure()
    fig4.add_trace(go.Heatmap(
        z=heatmap_full.values,
        x=[f"{h:02d}:00" for h in range(24)],
        y=WEEKDAY_NAMES_CN,
        colorscale="Viridis",
        colorbar=dict(title=dict(text="交互次数", font=dict(family=FONT_FAMILY))),
        hovertemplate="时间: %{x}<br>%{y}<br>交互次数: %{z}<extra></extra>",
    ))
    apply_common_layout(fig4, "图7-4: 星期 × 小时交互密度热力图", xlabel="小时", ylabel="星期")
    charts_html.append(fig4.to_html(full_html=False, include_plotlyjs=False))

    # --- 7-5: 每日交互量折线图 ---
    daily_counts = df.groupby("date").size().sort_index()
    fig5 = go.Figure()
    fig5.add_trace(go.Scatter(
        x=daily_counts.index.tolist(),
        y=daily_counts.values,
        mode="lines+markers",
        name="每日交互量",
        line=dict(color="#2E86AB", width=2),
        marker=dict(size=6),
    ))
    apply_common_layout(fig5, "图7-5: 每日交互量变化趋势", xlabel="日期", ylabel="交互次数（次）")
    fig5.update_xaxes(tickangle=45, tickformat="%m-%d")
    charts_html.append(fig5.to_html(full_html=False, include_plotlyjs=False))

    all_charts = "\n".join(charts_html)

    # 统计
    wkday_total = sum(weekday_counts.get(d, 0) for d in range(5))
    wkend_total = sum(weekday_counts.get(d, 0) for d in range(5, 7))
    peak_hour = hour_counts.idxmax()
    gap_median = gaps.median()

    text_desc = f"""
    <div class="analysis-text">
        <h3>7.1 星期分布</h3>
        <p>交互活动主要集中在工作日（周一至周五），共 {wkday_total} 条（{wkday_total/len(df)*100:.1f}%），周末的交互量（{wkend_total} 条，{wkend_total/len(df)*100:.1f}%）明显较低。周二（787 条）和周三（798 条）是交互最活跃的日子。</p>

        <h3>7.2 小时分布</h3>
        <p>交互活动在一天中的分布呈现明显的单峰形态。高峰时段为 14:00-17:00，其中 {peak_hour}:00 时段交互量最高（{hour_counts[peak_hour]} 条）。凌晨时段（00:00-06:00）交互极少，符合正常工作作息规律。</p>

        <h3>7.3 轮次间隔时间</h3>
        <p>同一 Session 内相邻轮次的时间间隔中位数为 {gap_median:.0f} 秒（约 {gap_median/60:.1f} 分钟）。大部分轮次间隔集中在 5-10 分钟以内。长时间间隔（&gt;24 小时）的轮次较少，可能反映了跨天延续的设计任务。</p>

        <h3>7.4 每日趋势</h3>
        <p>在 4 月 1 日至 4 月 29 日的观察期内，共覆盖 {daily_counts.index.nunique()} 个有效日期。每日交互量存在波动，未见明显的单调上升或下降趋势。</p>
    </div>
    """

    return f"<h2>7. 时间分布分析</h2>\n{text_desc}\n{all_charts}"


# ============================================================
# HTML 模板与组装
# ============================================================
def build_html_report(sections: dict) -> str:
    """将各章节 HTML 内容组装为完整的自包含 HTML 报告。"""

    # 生成目录
    toc_items = [
        ("1. 数据概览", "#sec1"),
        ("2. 数据清洗与 Session 划分方法", "#sec2"),
        ("3. Session 整体特征分析", "#sec3"),
        ("4. Prompt 特征分析", "#sec4"),
        ("5. 图片上传与生成情况分析", "#sec5"),
        ("6. 用户层面的 Session 分布", "#sec6"),
        ("7. 时间分布分析", "#sec7"),
    ]
    toc_html = "\n".join(f'<li><a href="{anchor}">{title}</a></li>' for title, anchor in toc_items)

    # 使用 CDN 引入 Plotly.js
    plotly_script = '<script src="https://cdn.plot.ly/plotly-latest.min.js"></script>'

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI 设计工具交互数据 —— 描述性统计分析报告</title>
    <style>
        :root {{
            --bg: #fafafa;
            --text: #222;
            --accent: #2E86AB;
            --border: #ddd;
            --card-bg: #fff;
            --code-bg: #f4f4f4;
            --sidebar-width: 250px;
        }}

        * {{ box-sizing: border-box; margin: 0; padding: 0; }}

        body {{
            font-family: "Microsoft YaHei", "PingFang SC", "Noto Sans SC", system-ui, sans-serif;
            background: var(--bg);
            color: var(--text);
            line-height: 1.8;
            display: flex;
        }}

        /* 侧边栏目录 */
        nav#toc {{
            position: fixed;
            left: 0;
            top: 0;
            width: var(--sidebar-width);
            height: 100vh;
            background: #1a1a2e;
            color: #ccc;
            padding: 30px 20px;
            overflow-y: auto;
            z-index: 100;
            font-size: 14px;
        }}
        nav#toc h3 {{
            color: #fff;
            margin-bottom: 20px;
            font-size: 16px;
            border-bottom: 2px solid var(--accent);
            padding-bottom: 10px;
        }}
        nav#toc ul {{
            list-style: none;
            padding: 0;
        }}
        nav#toc li {{
            margin-bottom: 8px;
        }}
        nav#toc a {{
            color: #aaa;
            text-decoration: none;
            transition: color 0.2s;
        }}
        nav#toc a:hover {{
            color: #fff;
        }}

        /* 主内容区 */
        main {{
            margin-left: var(--sidebar-width);
            padding: 40px 50px;
            max-width: 1100px;
            width: 100%;
        }}

        header {{
            text-align: center;
            padding: 60px 0 40px;
            border-bottom: 2px solid var(--accent);
            margin-bottom: 40px;
        }}
        header h1 {{
            font-size: 28px;
            font-weight: 700;
            color: #1a1a2e;
            margin-bottom: 10px;
        }}
        header p {{
            color: #666;
            font-size: 14px;
        }}

        h2 {{
            font-size: 22px;
            color: #1a1a2e;
            border-left: 4px solid var(--accent);
            padding-left: 15px;
            margin: 50px 0 25px;
        }}
        h3 {{
            font-size: 17px;
            color: #333;
            margin: 25px 0 12px;
        }}

        p, ul, ol {{ margin-bottom: 12px; }}
        ul, ol {{ padding-left: 24px; }}
        li {{ margin-bottom: 4px; }}

        code {{
            background: var(--code-bg);
            padding: 1px 5px;
            border-radius: 3px;
            font-size: 0.9em;
        }}
        blockquote {{
            background: var(--code-bg);
            border-left: 3px solid var(--accent);
            padding: 10px 15px;
            margin: 12px 0;
            color: #555;
            font-style: italic;
            word-break: break-all;
        }}

        /* 图表容器 */
        .chart-container {{
            margin: 25px 0;
            background: var(--card-bg);
            border: 1px solid var(--border);
            border-radius: 6px;
            padding: 10px;
            overflow-x: auto;
        }}

        /* 概览表格 */
        .overview-table {{
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
            font-size: 14px;
        }}
        .overview-table th, .overview-table td {{
            border: 1px solid var(--border);
            padding: 10px 14px;
            text-align: center;
        }}
        .overview-table th {{
            background: #1a1a2e;
            color: #fff;
            font-weight: 600;
        }}
        .overview-table tr:nth-child(even) td {{
            background: #f8f8f8;
        }}

        /* 统计卡片 */
        .stats-cards {{
            display: flex;
            flex-wrap: wrap;
            gap: 16px;
            margin: 20px 0;
        }}
        .stat-card {{
            flex: 1 1 150px;
            background: var(--card-bg);
            border: 1px solid var(--border);
            border-radius: 8px;
            padding: 20px;
            text-align: center;
            min-width: 140px;
        }}
        .stat-number {{
            font-size: 28px;
            font-weight: 700;
            color: var(--accent);
        }}
        .stat-label {{
            font-size: 13px;
            color: #666;
            margin-top: 6px;
        }}

        /* 方法文本 */
        .method-text {{
            background: var(--card-bg);
            border: 1px solid var(--border);
            border-radius: 6px;
            padding: 20px 25px;
            margin: 20px 0;
        }}
        .analysis-text {{
            margin: 15px 0;
        }}

        /* 响应式 */
        @media (max-width: 900px) {{
            nav#toc {{ display: none; }}
            main {{ margin-left: 0; padding: 20px; }}
        }}

        /* 打印 */
        @media print {{
            nav#toc {{ display: none; }}
            main {{ margin-left: 0; }}
            .chart-container {{ break-inside: avoid; }}
        }}
    </style>
</head>
<body>

<nav id="toc">
    <h3>目录</h3>
    <ul>
        {toc_html}
    </ul>
</nav>

<main>
    <header>
        <h1>AI 设计工具交互数据 —— 描述性统计分析报告</h1>
        <p>数据范围：2026年4月1日 — 2026年4月29日 | 生成时间：{pd.Timestamp.now().strftime('%Y-%m-%d %H:%M')}</p>
    </header>

    <section id="sec1">{sections['sec1']}</section>
    <hr>
    <section id="sec2">{sections['sec2']}</section>
    <hr>
    <section id="sec3">{sections['sec3']}</section>
    <hr>
    <section id="sec4">{sections['sec4']}</section>
    <hr>
    <section id="sec5">{sections['sec5']}</section>
    <hr>
    <section id="sec6">{sections['sec6']}</section>
    <hr>
    <section id="sec7">{sections['sec7']}</section>
</main>

{plotly_script}

</body>
</html>"""

    return html


# ============================================================
# 主函数
# ============================================================
def main():
    print("=" * 60)
    print("AI 设计工具交互数据 —— 描述性统计分析报告生成器")
    print("=" * 60)

    # 加载数据
    df, sessions_df, users_df, raw_df, raw_user_count = load_and_preprocess()

    # 生成各章节
    print("正在生成第 1 节：数据概览...")
    sec1 = section1_data_overview(raw_df, df, sessions_df, raw_user_count)

    print("正在生成第 2 节：数据清洗与 Session 划分方法...")
    sec2 = section2_cleaning_methods(df)

    print("正在生成第 3 节：Session 整体特征分析...")
    sec3 = section3_session_characteristics(df, sessions_df)

    print("正在生成第 4 节：Prompt 特征分析...")
    sec4 = section4_prompt_characteristics(df)

    print("正在生成第 5 节：图片上传与生成情况分析...")
    sec5 = section5_image_characteristics(df, sessions_df)

    print("正在生成第 6 节：用户层面的 Session 分布...")
    sec6 = section6_user_distribution(df, sessions_df, users_df)

    print("正在生成第 7 节：时间分布分析...")
    sec7 = section7_time_distribution(df, sessions_df)

    # 组装 HTML
    print("正在组装完整 HTML 报告...")
    sections = {"sec1": sec1, "sec2": sec2, "sec3": sec3, "sec4": sec4, "sec5": sec5, "sec6": sec6, "sec7": sec7}
    html = build_html_report(sections)

    # 写入文件
    OUTPUT_PATH.write_text(html, encoding="utf-8")
    file_size_mb = OUTPUT_PATH.stat().st_size / (1024 * 1024)
    print(f"\n报告已生成: {OUTPUT_PATH}")
    print(f"文件大小: {file_size_mb:.1f} MB")
    print("=" * 60)


if __name__ == "__main__":
    main()
