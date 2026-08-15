# -*- coding: utf-8 -*-
"""
HTML 报告组装脚本 —— 将所有章节的 HTML 片段拼接为完整报告。
设计风格：多色点缀 + 居中宽布局 + 左侧粘性导航
"""

import re
import os
from pathlib import Path
import pandas as pd
import plotly

_plotly_pkg_dir = os.path.dirname(plotly.__file__)
_plotly_js_path = os.path.join(_plotly_pkg_dir, "package_data", "plotly.min.js")
PLOTLY_JS = open(_plotly_js_path, "r", encoding="utf-8").read()
print(f"  已加载 Plotly.js ({len(PLOTLY_JS)/1024/1024:.1f} MB)")

DATA_DIR = Path(__file__).parent
SECTIONS_DIR = DATA_DIR / "sections"
OUTPUT_PATH = DATA_DIR / "descriptive_analysis_report.html"

print("组装 HTML 报告...")

def read_section(filename):
    path = SECTIONS_DIR / filename
    if path.exists():
        content = path.read_text(encoding="utf-8")
        def wrap_chart(m):
            return f'<div class="chart-container">\n{m.group(0)}\n</div>'
        content = re.sub(
            r'<div style="height:\d+px; width:[\d%]+;">\s*<div[^>]*class="plotly-graph-div"[^>]*>.*?</script>\s*</div>',
            wrap_chart, content, flags=re.DOTALL
        )
        return content
    print(f"  警告: {filename} 不存在，跳过")
    return ""

sec_overview = read_section("sec_01_overview.html")
sec_session = read_section("sec_03_session.html")
sec_prompt = read_section("sec_04_prompt.html")
sec_image = read_section("sec_05_image.html")
sec_user = read_section("sec_06_user.html")
sec_time = read_section("sec_07_time.html")

# Part 2: 语料打标数据
sec_tagging_overview = read_section("sec_08_tagging_overview.html")
sec_task_stage = read_section("sec_09_task_stage.html")
sec_gen_method = read_section("sec_10_gen_method.html")
sec_domain_object = read_section("sec_11_domain_object.html")
sec_annotation_tags = read_section("sec_13_annotation_tags.html")
sec_cross_analysis = read_section("sec_19_cross_analysis.html")
sec_special_cases = read_section("sec_14_special_cases.html")
sec_special_behavioral = read_section("sec_15_special_behavioral.html")
sec_confidence = read_section("sec_12_confidence.html")

# Part 3: 行为模式初步分析
sec_markov = read_section("sec_16_markov.html")
sec_clustering = read_section("sec_17_clustering.html")
sec_learning_curve = read_section("sec_18_learning_curve.html")

html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>GenAI辅助设计-交互数据分析</title>
    <style>
        /* ============================================================
           Color System — 多色点缀体系
           ============================================================ */
        :root {{
            --purple-700: #6D28D9;
            --purple-600: #7C3AED;
            --purple-500: #8B5CF6;
            --purple-400: #A78BFA;
            --purple-100: #EDE9FE;
            --purple-50: #F5F3FF;

            --teal-700: #0F766E;
            --teal-600: #0D9488;
            --teal-500: #14B8A6;
            --teal-400: #5EEAD4;
            --teal-100: #CCFBF1;
            --teal-50: #F0FDFA;

            --blue-700: #1D4ED8;
            --blue-600: #2563EB;
            --blue-500: #3B82F6;
            --blue-400: #93C5FD;
            --blue-100: #DBEAFE;
            --blue-50: #EFF6FF;

            --amber-700: #B45309;
            --amber-600: #D97706;
            --amber-500: #F59E0B;
            --amber-400: #FCD34D;
            --amber-100: #FEF3C7;
            --amber-50: #FFFBEB;

            --rose-700: #BE123C;
            --rose-600: #E11D48;
            --rose-500: #F43F5E;
            --rose-400: #FDA4AF;
            --rose-100: #FFE4E6;
            --rose-50: #FFF1F2;

            --indigo-700: #4338CA;
            --indigo-600: #4F46E5;
            --indigo-500: #6366F1;
            --indigo-400: #A5B4FC;
            --indigo-100: #E0E7FF;
            --indigo-50: #EEF2FF;

            --gray-950: #0A0A0A;
            --gray-900: #171717;
            --gray-800: #262626;
            --gray-700: #404040;
            --gray-600: #525252;
            --gray-500: #737373;
            --gray-400: #A3A3A3;
            --gray-300: #D4D4D4;
            --gray-200: #E5E5E5;
            --gray-100: #F5F5F5;
            --gray-50: #FAFAFA;

            --bg: #FDFDFC;
            --surface: #FAFAFA;
            --text-primary: #171717;
            --text-secondary: #737373;
            --text-muted: #A3A3A3;
            --border: #E5E5E5;
            --border-light: #F0F0F0;

            --accent: var(--purple-600);
            --accent-dark: var(--purple-700);
            --accent-light: var(--purple-50);

            --sidebar-w: 240px;
            --page-max-w: 1480px;
            --radius-sm: 4px;
            --radius-md: 6px;
        }}

        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        html {{ scroll-behavior: smooth; -webkit-font-smoothing: antialiased; background: var(--gray-50); }}

        body {{
            font-family: "Helvetica Neue", "SF Pro Text", "Microsoft YaHei", "PingFang SC", system-ui, -apple-system, sans-serif;
            background: var(--gray-50);
            color: var(--text-primary);
            line-height: 1.65;
            display: flex;
            justify-content: center;
            min-height: 100vh;
            font-size: 15px;
        }}

        /* ============================================================
           页面外容器 —— 居中 + 限宽
           ============================================================ */
        .page-wrapper {{
            display: flex;
            width: 100%;
            max-width: var(--page-max-w);
            background: var(--bg);
            box-shadow: 0 0 0 1px var(--border);
        }}

        /* ============================================================
           动画关键帧
           ============================================================ */
        @keyframes fadeInUp {{
            from {{ opacity: 0; transform: translateY(18px); }}
            to   {{ opacity: 1; transform: translateY(0); }}
        }}
        @keyframes fadeInLeft {{
            from {{ opacity: 0; transform: translateX(-12px); }}
            to   {{ opacity: 1; transform: translateX(0); }}
        }}
        section, hr {{
            animation: fadeInUp 0.55s cubic-bezier(0.16, 1, 0.3, 1) both;
        }}
        section:nth-of-type(1) {{ animation-delay: 0.00s; }}
        section:nth-of-type(2) {{ animation-delay: 0.08s; }}
        section:nth-of-type(3) {{ animation-delay: 0.16s; }}
        section:nth-of-type(4) {{ animation-delay: 0.24s; }}
        section:nth-of-type(5) {{ animation-delay: 0.32s; }}
        section:nth-of-type(6) {{ animation-delay: 0.40s; }}
        section:nth-of-type(7) {{ animation-delay: 0.48s; }}
        section:nth-of-type(8) {{ animation-delay: 0.56s; }}
        section:nth-of-type(9) {{ animation-delay: 0.64s; }}
        section:nth-of-type(10) {{ animation-delay: 0.72s; }}
        section:nth-of-type(11) {{ animation-delay: 0.80s; }}
        section:nth-of-type(12) {{ animation-delay: 0.88s; }}
        section:nth-of-type(13) {{ animation-delay: 0.96s; }}

        /* ============================================================
           侧边栏 —— 粘性定位 + 浅灰基底
           ============================================================ */
        nav#toc {{
            position: sticky; top: 0;
            width: var(--sidebar-w); height: 100vh;
            background: var(--gray-50);
            border-right: 1px solid var(--border);
            padding: 36px 24px;
            overflow-y: auto; z-index: 100;
            font-size: 13px; flex-shrink: 0;
            animation: fadeInLeft 0.55s cubic-bezier(0.16, 1, 0.3, 1) both;
        }}
        nav#toc h3 {{
            color: var(--gray-400);
            margin-bottom: 28px;
            font-size: 11px;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 1.8px;
        }}
        nav#toc ul {{ list-style: none; padding: 0; }}
        nav#toc li {{ margin-bottom: 1px; }}
        nav#toc a {{
            color: var(--gray-600);
            text-decoration: none;
            display: flex; align-items: center;
            padding: 7px 12px;
            border-radius: var(--radius-sm);
            transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1);
            font-weight: 450;
            position: relative;
        }}
        nav#toc a::before {{
            content: "";
            width: 5px; height: 5px;
            border-radius: 50%;
            background: var(--gray-300);
            margin-right: 10px;
            flex-shrink: 0;
            transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1);
        }}
        nav#toc a:hover {{
            color: var(--purple-600);
            background: var(--purple-50);
        }}
        nav#toc a:hover::before {{
            background: var(--purple-600);
            box-shadow: 0 0 0 3px var(--purple-100);
        }}
        nav#toc a:active {{
            transform: scale(0.97);
        }}

        /* ============================================================
           主内容区
           ============================================================ */
        main {{
            flex: 1; min-width: 0;
            padding: 48px 60px 80px;
            background: var(--bg);
        }}

        /* ============================================================
           页面头部
           ============================================================ */
        header {{
            padding: 36px 0 44px;
            margin-bottom: 44px;
            border-bottom: 1px solid var(--border);
            position: relative;
            animation: fadeInUp 0.55s cubic-bezier(0.16, 1, 0.3, 1) both;
            animation-delay: 0.04s;
        }}
        header::after {{
            content: "";
            position: absolute; bottom: -1px; left: 0;
            width: 60px; height: 3px;
            background: linear-gradient(90deg, var(--purple-600), var(--teal-500), var(--amber-500));
            border-radius: 2px;
        }}
        header h1 {{
            font-size: 32px;
            font-weight: 700;
            color: var(--gray-900);
            margin-bottom: 6px;
            letter-spacing: -0.5px;
            line-height: 1.2;
        }}
        header p {{
            color: var(--text-secondary);
            font-size: 14px;
            font-weight: 400;
        }}

        /* ============================================================
           章节标题 —— 每节不同颜色竖条
           ============================================================ */
        h2 {{
            font-size: 23px;
            font-weight: 650;
            color: var(--gray-900);
            margin: 56px 0 20px;
            padding-bottom: 10px;
            border-bottom: 1px solid var(--border);
            letter-spacing: -0.3px;
            display: flex; align-items: center; gap: 12px;
        }}
        h2::before {{
            content: "";
            width: 4px; height: 20px;
            border-radius: 2px;
            flex-shrink: 0;
        }}
        #sec3 h2::before {{ background: var(--purple-600); }}
        #sec4 h2::before {{ background: var(--teal-600); }}
        #sec5 h2::before {{ background: var(--blue-600); }}
        #sec6 h2::before {{ background: var(--amber-600); }}
        #sec7 h2::before {{ background: var(--rose-600); }}
        #sec8 h2::before {{ background: var(--teal-600); }}
        #sec9 h2::before {{ background: var(--purple-600); }}
        #sec10 h2::before {{ background: var(--blue-600); }}
        #sec11 h2::before {{ background: var(--amber-600); }}
        #sec13 h2::before {{ background: var(--indigo-600); }}
        #sec14 h2::before {{ background: var(--teal-600); }}
        #sec15 h2::before {{ background: var(--amber-600); }}
        #sec12 h2::before {{ background: var(--rose-600); }}

        h3 {{
            font-size: 16px;
            font-weight: 600;
            color: var(--gray-800);
            margin: 28px 0 10px;
            letter-spacing: -0.2px;
        }}
        hr {{
            border: none;
            border-top: 1px solid var(--border);
            margin: 56px 0;
        }}

        /* ============================================================
           概览摘要 —— 五段主要发现
           ============================================================ */
        .overview-summary {{
            margin: 20px 0 32px;
        }}
        .overview-summary h3 {{
            font-size: 17px;
            font-weight: 650;
            color: var(--gray-900);
            margin-bottom: 20px;
            letter-spacing: -0.2px;
        }}
        .summary-grid {{
            display: flex;
            flex-direction: column;
            gap: 0;
            border: 1px solid var(--border);
            border-radius: var(--radius-md);
            overflow: hidden;
        }}
        .summary-item {{
            display: flex;
            align-items: flex-start;
            gap: 16px;
            padding: 16px 22px;
            border-bottom: 1px solid var(--border-light);
            transition: background 0.2s;
        }}
        .summary-item:last-child {{
            border-bottom: none;
        }}
        .summary-item:hover {{
            background: var(--gray-50);
        }}
        .summary-icon {{
            width: 32px; height: 32px;
            border-radius: 6px;
            display: flex; align-items: center; justify-content: center;
            font-size: 15px; font-weight: 700;
            flex-shrink: 0;
            margin-top: 1px;
        }}
        .summary-text {{
            font-size: 14.5px;
            color: var(--gray-700);
            line-height: 1.65;
        }}
        .summary-text strong {{
            color: var(--gray-900);
            font-weight: 650;
        }}

        /* ============================================================
           清洗说明
           ============================================================ */
        .cleaning-note {{
            margin: 16px 0 20px;
            padding: 14px 18px;
            background: var(--gray-50);
            border: 1px solid var(--border);
            border-radius: var(--radius-md);
            font-size: 14px;
            color: var(--gray-600);
            line-height: 1.65;
        }}
        .cleaning-note strong {{
            color: var(--gray-900);
            font-weight: 600;
        }}

        /* ============================================================
           段落与文本
           ============================================================ */
        p, ul, ol {{ margin-bottom: 8px; color: var(--gray-700); }}
        ul, ol {{ padding-left: 22px; }}
        li {{ margin-bottom: 2px; }}
        strong {{ color: var(--gray-900); font-weight: 600; }}
        code {{
            background: var(--gray-100);
            color: var(--purple-600);
            padding: 1px 6px;
            border-radius: 3px;
            font-size: 0.88em;
            font-family: "SF Mono", "JetBrains Mono", "Cascadia Code", monospace;
            font-weight: 500;
        }}
        blockquote {{
            background: var(--gray-50);
            border-left: 3px solid var(--purple-500);
            padding: 12px 18px;
            margin: 14px 0;
            color: var(--gray-600);
            border-radius: 0 var(--radius-sm) var(--radius-sm) 0;
            font-size: 13.5px;
        }}

        /* ============================================================
           图表容器
           ============================================================ */
        .chart-container {{
            margin: 18px 0;
            background: var(--bg);
            border: 1px solid var(--border);
            border-radius: var(--radius-md);
            padding: 14px 10px;
            overflow-x: auto;
            transition: border-color 0.25s cubic-bezier(0.16, 1, 0.3, 1);
        }}
        .chart-container:hover {{
            border-color: var(--gray-300);
        }}
        .chart-container > div {{
            max-width: 100%;
        }}

        /* ============================================================
           概览表格
           ============================================================ */
        .overview-table {{
            width: 100%;
            border-collapse: collapse;
            margin: 24px 0;
            font-size: 14px;
        }}
        .overview-table th, .overview-table td {{
            padding: 13px 20px;
            text-align: center;
            border-bottom: 1px solid var(--border);
        }}
        .overview-table th {{
            background: var(--gray-50);
            color: var(--gray-600);
            font-weight: 600;
            font-size: 12px;
            letter-spacing: 0.5px;
            text-transform: uppercase;
            border-bottom: 2px solid var(--gray-300);
        }}
        .overview-table td {{
            color: var(--gray-700);
            font-size: 14px;
        }}
        .overview-table tr:last-child td {{ border-bottom: none; }}
        .overview-table tbody tr:hover td {{
            background: var(--purple-50);
            transition: background 0.2s cubic-bezier(0.16, 1, 0.3, 1);
        }}

        /* ============================================================
           统计指标卡片 —— 多彩顶部色条
           ============================================================ */
        .stats-cards {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 14px;
            margin: 22px 0;
        }}
        .stat-card {{
            background: var(--bg);
            border: 1px solid var(--border);
            border-radius: var(--radius-md);
            padding: 22px 16px;
            text-align: center;
            transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1);
            position: relative;
            overflow: hidden;
        }}
        .stat-card::before {{
            content: "";
            position: absolute; top: 0; left: 0; right: 0;
            height: 3px;
            opacity: 1;
            border-radius: var(--radius-md) var(--radius-md) 0 0;
        }}
        .stat-card:nth-child(1)::before {{ background: var(--purple-500); }}
        .stat-card:nth-child(2)::before {{ background: var(--teal-500); }}
        .stat-card:nth-child(3)::before {{ background: var(--blue-500); }}
        .stat-card:nth-child(4)::before {{ background: var(--amber-500); }}
        .stat-card:nth-child(5)::before {{ background: var(--rose-500); }}
        .stat-card:hover {{
            border-color: var(--gray-300);
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(0,0,0,0.04);
        }}
        .stat-card:active {{
            transform: scale(0.98);
        }}
        .stat-number {{
            font-size: 34px;
            font-weight: 700;
            color: var(--gray-900);
            letter-spacing: -0.5px;
            line-height: 1.1;
            font-feature-settings: "tnum";
            font-variant-numeric: tabular-nums;
        }}
        .stat-card:nth-child(1) .stat-number {{ color: var(--purple-600); }}
        .stat-card:nth-child(2) .stat-number {{ color: var(--teal-600); }}
        .stat-card:nth-child(3) .stat-number {{ color: var(--blue-600); }}
        .stat-card:nth-child(4) .stat-number {{ color: var(--amber-600); }}
        .stat-card:nth-child(5) .stat-number {{ color: var(--rose-600); }}
        .stat-label {{
            font-size: 11.5px;
            color: var(--text-muted);
            margin-top: 5px;
            font-weight: 500;
            letter-spacing: 0.5px;
            text-transform: uppercase;
        }}

        /* ============================================================
           章节摘要面板 —— 每节不同色调
           ============================================================ */
        .section-summary {{
            display: grid;
            grid-template-columns: 1fr auto;
            gap: 32px;
            align-items: center;
            border-left: 3px solid;
            border-radius: 0 var(--radius-md) var(--radius-md) 0;
            padding: 22px 28px;
            margin: 18px 0 32px;
        }}
        #sec3 .section-summary {{
            background: var(--purple-50);
            border-color: var(--purple-600);
            border-top: 1px solid var(--purple-100);
            border-right: 1px solid var(--purple-100);
            border-bottom: 1px solid var(--purple-100);
        }}
        #sec4 .section-summary {{
            background: var(--teal-50);
            border-color: var(--teal-600);
            border-top: 1px solid var(--teal-100);
            border-right: 1px solid var(--teal-100);
            border-bottom: 1px solid var(--teal-100);
        }}
        #sec5 .section-summary {{
            background: var(--blue-50);
            border-color: var(--blue-600);
            border-top: 1px solid var(--blue-100);
            border-right: 1px solid var(--blue-100);
            border-bottom: 1px solid var(--blue-100);
        }}
        #sec6 .section-summary {{
            background: var(--amber-50);
            border-color: var(--amber-600);
            border-top: 1px solid var(--amber-100);
            border-right: 1px solid var(--amber-100);
            border-bottom: 1px solid var(--amber-100);
        }}
        #sec7 .section-summary {{
            background: var(--rose-50);
            border-color: var(--rose-600);
            border-top: 1px solid var(--rose-100);
            border-right: 1px solid var(--rose-100);
            border-bottom: 1px solid var(--rose-100);
        }}
        #sec8 .section-summary {{
            background: var(--teal-50);
            border-color: var(--teal-600);
            border-top: 1px solid var(--teal-100);
            border-right: 1px solid var(--teal-100);
            border-bottom: 1px solid var(--teal-100);
        }}
        #sec9 .section-summary {{
            background: var(--purple-50);
            border-color: var(--purple-600);
            border-top: 1px solid var(--purple-100);
            border-right: 1px solid var(--purple-100);
            border-bottom: 1px solid var(--purple-100);
        }}
        #sec10 .section-summary {{
            background: var(--blue-50);
            border-color: var(--blue-600);
            border-top: 1px solid var(--blue-100);
            border-right: 1px solid var(--blue-100);
            border-bottom: 1px solid var(--blue-100);
        }}
        #sec11 .section-summary {{
            background: var(--amber-50);
            border-color: var(--amber-600);
            border-top: 1px solid var(--amber-100);
            border-right: 1px solid var(--amber-100);
            border-bottom: 1px solid var(--amber-100);
        }}
        #sec13 .section-summary {{
            background: var(--indigo-50);
            border-color: var(--indigo-600);
            border-top: 1px solid var(--indigo-100);
            border-right: 1px solid var(--indigo-100);
            border-bottom: 1px solid var(--indigo-100);
        }}
        #sec12 .section-summary {{
            background: var(--rose-50);
            border-color: var(--rose-600);
            border-top: 1px solid var(--rose-100);
            border-right: 1px solid var(--rose-100);
            border-bottom: 1px solid var(--rose-100);
        }}
        .summary-insight p {{
            font-size: 16px;
            color: var(--gray-700);
            line-height: 1.6;
            max-width: 58ch;
        }}
        .summary-insight p strong {{
            font-weight: 700;
            font-size: 16px;
        }}
        #sec3 .summary-insight p strong {{ color: var(--purple-700); }}
        #sec4 .summary-insight p strong {{ color: var(--teal-700); }}
        #sec5 .summary-insight p strong {{ color: var(--blue-700); }}
        #sec6 .summary-insight p strong {{ color: var(--amber-700); }}
        #sec7 .summary-insight p strong {{ color: var(--rose-700); }}
        #sec8 .summary-insight p strong {{ color: var(--teal-700); }}
        #sec9 .summary-insight p strong {{ color: var(--purple-700); }}
        #sec10 .summary-insight p strong {{ color: var(--blue-700); }}
        #sec11 .summary-insight p strong {{ color: var(--amber-700); }}
        #sec13 .summary-insight p strong {{ color: var(--indigo-700); }}
        #sec14 .summary-insight p strong {{ color: var(--teal-700); }}
        #sec15 .summary-insight p strong {{ color: #92400e; }}
        #sec12 .summary-insight p strong {{ color: var(--rose-700); }}
        .summary-metrics {{
            display: flex;
            gap: 24px;
            align-items: center;
        }}
        .summary-metric {{
            text-align: center;
            min-width: 64px;
        }}
        .summary-metric .metric-value {{
            font-size: 34px;
            font-weight: 700;
            letter-spacing: -0.5px;
            line-height: 1.1;
            font-feature-settings: "tnum";
            font-variant-numeric: tabular-nums;
        }}
        #sec3 .summary-metric .metric-value {{ color: var(--purple-600); }}
        #sec4 .summary-metric .metric-value {{ color: var(--teal-600); }}
        #sec5 .summary-metric .metric-value {{ color: var(--blue-600); }}
        #sec6 .summary-metric .metric-value {{ color: var(--amber-600); }}
        #sec7 .summary-metric .metric-value {{ color: var(--rose-600); }}
        #sec8 .summary-metric .metric-value {{ color: var(--teal-600); }}
        #sec9 .summary-metric .metric-value {{ color: var(--purple-600); }}
        #sec10 .summary-metric .metric-value {{ color: var(--blue-600); }}
        #sec11 .summary-metric .metric-value {{ color: var(--amber-600); }}
        #sec13 .summary-metric .metric-value {{ color: var(--indigo-600); }}
        #sec14 .summary-metric .metric-value {{ color: var(--teal-600); }}
        #sec15 .summary-metric .metric-value {{ color: #d97706; }}
        #sec12 .summary-metric .metric-value {{ color: var(--rose-600); }}
        .summary-metric .metric-label {{
            font-size: 11px;
            color: var(--text-muted);
            margin-top: 4px;
            font-weight: 500;
            letter-spacing: 0.5px;
            text-transform: uppercase;
        }}
        .summary-metric + .summary-metric {{
            padding-left: 24px;
            border-left: 1px solid var(--gray-200);
        }}
        @media (max-width: 768px) {{
            .section-summary {{
                grid-template-columns: 1fr;
                gap: 16px;
            }}
            .summary-metrics {{
                flex-wrap: wrap;
                gap: 14px;
            }}
            .summary-metric + .summary-metric {{
                padding-left: 14px;
            }}
        }}

        /* ============================================================
           方法说明面板
           ============================================================ */
        .method-text {{
            background: var(--gray-50);
            border: 1px solid var(--border);
            border-radius: var(--radius-md);
            padding: 24px 28px;
            margin: 18px 0;
        }}
        .method-text h3 {{
            color: var(--purple-700);
            margin-top: 0;
        }}
        .validity-figure {{
            margin: 16px 0 4px;
            padding: 14px;
            background: var(--bg);
            border: 1px solid var(--border);
            border-radius: var(--radius-md);
            text-align: center;
        }}
        .validity-figure img {{
            max-width: 100%;
            height: auto;
            border-radius: var(--radius-sm);
        }}
        .validity-figure .chart-note {{
            margin: 10px 0 0;
            text-align: left;
        }}

        /* ============================================================
           分析文本 & 图表结论
           ============================================================ */
        .analysis-text {{
            margin: 12px 0 4px;
        }}
        .analysis-text p {{
            color: var(--gray-600);
            font-size: 14.5px;
            line-height: 1.65;
        }}
        .analysis-text p strong {{
            color: var(--gray-900);
            font-weight: 600;
            font-size: 14.5px;
        }}
        .analysis-text h3 {{
            font-size: 17px;
            font-weight: 600;
            color: var(--gray-900);
            margin: 28px 0 10px;
            letter-spacing: -0.2px;
        }}

        /* ============================================================
           图表数据处理备注 —— 每节不同色调
           ============================================================ */
        .chart-note {{
            margin: 6px 0 26px;
            padding: 9px 14px;
            border-left: 2px solid;
            border-radius: 0 var(--radius-sm) var(--radius-sm) 0;
            font-size: 12px;
            line-height: 1.55;
            background: var(--gray-50);
            color: var(--gray-600);
            border-color: var(--gray-300);
        }}
        .chart-note strong {{
            font-weight: 600;
            color: var(--gray-700);
        }}

        /* ============================================================
           异常案例面板
           ============================================================ */
        .outlier-panel {{
            margin: 12px 0;
            border: 1px solid var(--gray-200);
            border-radius: var(--radius-md);
            background: #fff;
            overflow: hidden;
            transition: box-shadow 0.2s;
        }}
        .outlier-panel[open] {{
            box-shadow: 0 2px 12px rgba(0,0,0,0.06);
        }}
        .outlier-toggle {{
            display: flex;
            align-items: center;
            gap: 8px;
            padding: 12px 16px;
            font-size: 14px;
            font-weight: 600;
            color: var(--gray-800);
            background: var(--gray-50);
            cursor: pointer;
            list-style: none;
            user-select: none;
            border-bottom: 1px solid transparent;
            transition: background 0.15s, border-color 0.15s;
        }}
        .outlier-toggle::-webkit-details-marker {{ display: none; }}
        .outlier-toggle::before {{
            content: '+';
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 20px; height: 20px;
            font-size: 16px;
            font-weight: 700;
            color: var(--gray-500);
            border-radius: 4px;
            background: var(--gray-200);
            transition: transform 0.2s;
            flex-shrink: 0;
        }}
        .outlier-panel[open] > .outlier-toggle::before {{
            content: '−';
        }}
        .outlier-panel[open] > .outlier-toggle {{
            border-bottom-color: var(--gray-200);
            background: #fafafa;
        }}
        .outlier-toggle:hover {{
            background: #f5f5f5;
        }}
        #sec3 .outlier-panel {{ border-left: 3px solid var(--purple-400); }}
        #sec4 .outlier-panel {{ border-left: 3px solid var(--teal-400); }}
        #sec5 .outlier-panel {{ border-left: 3px solid var(--blue-400); }}
        #sec9 .outlier-panel {{ border-left: 3px solid var(--purple-400); }}
        #sec10 .outlier-panel {{ border-left: 3px solid var(--blue-400); }}
        #sec11 .outlier-panel {{ border-left: 3px solid var(--amber-400); }}
        #sec13 .outlier-panel {{ border-left: 3px solid var(--indigo-400); }}

        .outlier-cards {{
            display: flex;
            flex-direction: column;
            gap: 10px;
            padding: 14px 16px;
        }}
        .outlier-card {{
            border: 1px solid var(--gray-150);
            border-radius: var(--radius-sm);
            padding: 12px 14px;
            background: #fafbfc;
            transition: box-shadow 0.15s;
        }}
        .outlier-card:hover {{
            box-shadow: 0 1px 6px rgba(0,0,0,0.05);
        }}
        .oc-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 12px;
            margin-bottom: 6px;
            flex-wrap: wrap;
        }}
        .oc-sid {{
            font-size: 13px;
            font-weight: 600;
            color: var(--gray-700);
            background: var(--gray-100);
            padding: 2px 8px;
            border-radius: 3px;
        }}
        .oc-metric {{
            font-size: 13px;
            color: var(--gray-600);
        }}
        .oc-metric strong {{
            color: var(--gray-900);
        }}
        .oc-meta {{
            font-size: 12px;
            color: var(--gray-500);
            margin-bottom: 10px;
        }}
        .oc-excerpts {{
            display: grid;
            grid-template-columns: 60px 1fr;
            gap: 4px 8px;
            font-size: 12px;
            line-height: 1.5;
            max-height: 240px;
            overflow-y: auto;
        }}
        .ex-round {{
            color: var(--gray-400);
            text-align: right;
            flex-shrink: 0;
            padding-top: 1px;
        }}
        .ex-text {{
            color: var(--gray-700);
            word-break: break-all;
        }}
        .ex-text.has-fulltext {{
            cursor: pointer;
            border-bottom: 1px dashed var(--gray-400);
        }}
        .ex-text.has-fulltext:hover {{
            color: var(--gray-900);
            border-bottom-color: var(--gray-600);
        }}
        .ex-tooltip {{ display: none; }}

        /* 全文弹窗 */
        .outlier-modal {{
            display: none;
            position: fixed;
            inset: 0;
            z-index: 9999;
            background: rgba(15,23,42,0.5);
            backdrop-filter: blur(4px);
            align-items: center;
            justify-content: center;
        }}
        .outlier-modal.show {{
            display: flex;
        }}
        .outlier-modal-box {{
            position: relative;
            width: min(90vw, 800px);
            max-height: 85vh;
            background: #fff;
            border-radius: 12px;
            box-shadow: 0 8px 40px rgba(0,0,0,0.2);
            display: flex;
            flex-direction: column;
            overflow: hidden;
        }}
        .outlier-modal-head {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 16px 20px;
            border-bottom: 1px solid var(--gray-200);
            flex-shrink: 0;
        }}
        .outlier-modal-head strong {{
            font-size: 15px;
            color: var(--gray-800);
        }}
        .outlier-modal-close {{
            width: 32px; height: 32px;
            display: flex;
            align-items: center;
            justify-content: center;
            border: none;
            background: var(--gray-100);
            border-radius: 6px;
            font-size: 18px;
            cursor: pointer;
            color: var(--gray-500);
            transition: background 0.15s, color 0.15s;
        }}
        .outlier-modal-close:hover {{
            background: var(--gray-200);
            color: var(--gray-800);
        }}
        .outlier-modal-body {{
            padding: 20px 24px;
            overflow-y: auto;
            font-size: 14px;
            line-height: 1.85;
            color: var(--gray-800);
            white-space: pre-wrap;
            word-break: break-word;
            flex: 1;
        }}

        /* ============================================================
           响应式
           ============================================================ */
        @media (max-width: 1000px) {{
            nav#toc {{ display: none; }}
            main {{
                padding: 28px 24px 60px;
            }}
            .page-wrapper {{
                box-shadow: none;
            }}
            header h1 {{ font-size: 24px; }}
            .stats-cards {{ grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); }}
        }}
        @media print {{
            nav#toc {{ display: none; }}
            main {{ padding: 20px 0; }}
            .page-wrapper {{ box-shadow: none; }}
            .chart-container {{ break-inside: avoid; }}
        }}

        @page {{
            margin: 2cm;
        }}
    </style>
    <script>
    {PLOTLY_JS}
    </script>
</head>
<body>

<div class="page-wrapper">

<nav id="toc">
    <h3>Contents</h3>
    <ul>
        <li style="margin-top:8px;margin-bottom:4px;"><strong style="color:var(--purple-600);font-size:12px;letter-spacing:0.5px;">PART 1 &middot; SESSION处理和统计分析</strong></li>
        <li><a href="#sec1">1.1 数据概览</a></li>
        <li><a href="#sec2">1.2 数据清洗与Session 划分</a></li>
        <li><a href="#sec3">1.3 Session 特征分析</a></li>
        <li><a href="#sec4">1.4 Prompt 特征分析</a></li>
        <li><a href="#sec5">1.5 图片上传特征分析</a></li>
        <li><a href="#sec6">1.6 用户参与度分析</a></li>
        <li><a href="#sec7">1.7 时间分布分析</a></li>
        <li style="margin-top:16px;margin-bottom:4px;"><strong style="color:var(--teal-600);font-size:12px;letter-spacing:0.5px;">PART 2 &middot; 标签处理和统计分析</strong></li>
        <li><a href="#sec8">2.1 打标概览</a></li>
        <li><a href="#sec9">2.2 任务阶段分析</a></li>
        <li><a href="#sec10">2.3 干预通道分析</a></li>
        <li><a href="#sec11">2.4 设计领域与操作对象</a></li>
        <li><a href="#sec13">2.5 附注标签分析</a></li>
        <li><a href="#sec19">2.6 标签交叉分析</a></li>
        <li><a href="#sec14">2.7 特殊类别分析（统计意义）</a></li>
        <li><a href="#sec15">2.8 特殊类别分析（行为意义）</a></li>
        <li><a href="#sec12">2.9 打标质量与置信度</a></li>
        <li style="margin-top:16px;margin-bottom:4px;"><strong style="color:#d97706;font-size:12px;letter-spacing:0.5px;">PART 3 &middot; 行为模式初步分析</strong></li>
        <li><a href="#sec16">3.1 任务阶段转移分析</a></li>
        <li><a href="#sec17">3.2 Session聚类画像</a></li>
        <li><a href="#sec18">3.3 用户学习曲线</a></li>
    </ul>
</nav>

<main>
    <header>
        <h1>GenAI辅助设计-交互数据分析</h1>
        <p>描述性统计分析报告 &middot; 2026-04-01 &mdash; 2026-04-29&middot; 生成于 {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M')}</p>
    </header>

    <!-- Part 1分隔 -->
    <div class="part-header" style="margin:0 0 48px;padding:28px 0;border-top:3px solid var(--purple-500);border-bottom:1px solid var(--border);">
        <h1 style="font-size:26px;font-weight:700;color:var(--purple-700);margin:0 0 4px;letter-spacing:-0.3px;">Part 1 &middot; Session处理和统计分析</h1>
        <p style="color:var(--text-secondary);font-size:14px;margin:0;">基于原始交互日志的Session划分与描述性统计分析</p>
    </div>

    {sec_overview}
    <hr>
    {sec_session}
    <hr>
    {sec_prompt}
    <hr>
    {sec_image}
    <hr>
    {sec_user}
    <hr>
    {sec_time}

    <!-- Part 2分隔 -->
    <div class="part-header" style="margin:72px 0 48px;padding:28px 0;border-top:3px solid var(--teal-500);border-bottom:1px solid var(--border);">
        <h1 style="font-size:26px;font-weight:700;color:var(--teal-700);margin:0 0 4px;letter-spacing:-0.3px;">Part 2 &middot; 标签处理和统计分析</h1>
        <p style="color:var(--text-secondary);font-size:14px;margin:0;">基于四维标签体系（任务阶段 / 干预通道 / 方案类型 / 操作对象）对每条交互记录的描述性统计分析</p>
    </div>

    {sec_tagging_overview}
    <hr>
    {sec_task_stage}
    <hr>
    {sec_gen_method}
    <hr>
    {sec_domain_object}
    <hr>
    {sec_annotation_tags}
    <hr>
    {sec_cross_analysis}
    <hr>
    {sec_special_cases}
    <hr>
    {sec_special_behavioral}
    <hr>
    {sec_confidence}

    <!-- Part 3: 行为模式初步分析 -->
    <div style="margin-top:48px;padding:24px 32px;background:linear-gradient(135deg,#fffbeb 0%,#fef3c7 100%);border-radius:16px;border:1px solid #fcd34d;">
        <h1 style="font-size:26px;font-weight:700;color:#92400e;margin:0 0 4px;letter-spacing:-0.3px;">Part 3 &middot; 行为模式初步分析</h1>
        <p style="color:#78350f;font-size:14px;margin:0;">基于 Markov 转移矩阵、聚类分析与用户历程追踪的深度行为挖掘</p>
    </div>
    <hr>
    {sec_markov}
    <hr>
    {sec_clustering}
    <hr>
    {sec_learning_curve}
</main>

</div><!-- .page-wrapper -->

<div class="outlier-modal" id="outlierModal" onclick="closeOutlierModal()">
    <div class="outlier-modal-box" onclick="event.stopPropagation()">
        <div class="outlier-modal-head">
            <strong id="outlierModalTitle">Prompt 全文</strong>
            <button class="outlier-modal-close" onclick="closeOutlierModal()">&times;</button>
        </div>
        <div class="outlier-modal-body" id="outlierModalBody"></div>
    </div>
</div>

<script>
(function() {{
    var modal = document.getElementById('outlierModal');
    var body = document.getElementById('outlierModalBody');
    var title = document.getElementById('outlierModalTitle');

    document.querySelectorAll('.ex-text').forEach(function(el) {{
        var tip = el.querySelector('.ex-tooltip');
        if (!tip) return;
        el.classList.add('has-fulltext');
        el.addEventListener('click', function(e) {{
            var roundEl = el.parentElement.querySelector('.ex-round');
            title.textContent = roundEl ? roundEl.textContent + ' Prompt' : 'Prompt 全文';
            body.textContent = tip.textContent;
            modal.classList.add('show');
            document.body.style.overflow = 'hidden';
        }});
    }});

    window.closeOutlierModal = function() {{
        modal.classList.remove('show');
        document.body.style.overflow = '';
    }};

    document.addEventListener('keydown', function(e) {{
        if (e.key === 'Escape') closeOutlierModal();
    }});
}})();
</script>

</body>
</html>"""

OUTPUT_PATH.write_text(html, encoding="utf-8")
file_size_mb = OUTPUT_PATH.stat().st_size / (1024 * 1024)
print(f"报告已生成: {OUTPUT_PATH}")
print(f"文件大小: {file_size_mb:.1f} MB (含内嵌 Plotly.js ~3.5MB)")
