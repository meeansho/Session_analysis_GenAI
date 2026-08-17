# GenAI 辅助设计交互数据 — 描述性统计分析报告

## 项目目的

从设计师与 GenAI 图像生成工具的完整交互日志中，生成一份**自包含的离线 HTML 可视化描述性统计报告**，系统性刻画设计师使用 AI 工具的行为特征、任务模式与策略差异。

**最终产出**：`分析报告.html`（约 5.7MB），无任何外部依赖，双击即可在浏览器中打开浏览。

---

## 数据概况

| 维度 | 数值 | 说明 |
|------|------|------|
| 时间范围 | 2026-04-01 — 2026-04-29 | 27 个有效工作日 |
| 用户数 | 46 位设计师 | 清洗后保留 |
| Session 数 | 413 个 | 以人工判断意图连续性为主，时间间隔与文本相似度辅助初筛与校验 |
| Prompt 数 | 3,667 条（其中已打标 3,562 条） | 每条 = 一次用户输入 + AI 生成；仅生成成功的交互纳入打标 |
| 设计领域 | 建筑 / 景观 / 规划 | C1 / C2 / C3 |

---

## 分析层级

```
Session 层级（413 个）
├── C 标签（设计领域）：同一 Session 内所有 Prompt 共享
├── Session 轮次、时长、用户归属
└── 用于：交互结构、用户策略、聚类画像

Prompt 层级（3,667 条；打标子集 3,562 条）
├── A 标签（任务阶段）：概念探索 / 方案深化 / 视觉后期
├── B 标签（干预通道）：纯语义 / 风格迁移 / 空间结构 / 局部重绘
├── D 标签（操作对象）：具体设计元素
├── 文本长度、参考图数量
└── 用于：任务分布、干预方式、文本特征
```

---

## 报告结构

| Part | 主题 | 对应章节 |
|------|------|----------|
| **Part 1** | Session 处理与统计分析 | 1.1 数据清洗 → 1.7 时间分布 |
| **Part 2** | 标签处理与统计分析 | 2.1 标签概览 → 2.8 交叉分析 |
| **Part 3** | 行为模式初步分析 | 3.1 状态转移 → 3.3 学习曲线 |

---

## 文件结构

```
data_analysis/
├── 分析报告.html                       # ★ 最终报告（自包含）
│
├── scripts/                            # 分析脚本
│   ├── 01_preprocess.py                # 数据预处理 → processed_data/*.pkl
│   ├── 02_section_overview.py          # Sec 1.1-1.2 数据清洗与 Session 划分
│   ├── 03_section_session.py           # Sec 1.3 Session 特征
│   ├── 04_section_prompt.py            # Sec 1.4 Prompt 特征
│   ├── 05_section_image.py             # Sec 1.5 图片特征
│   ├── 06_section_user.py              # Sec 1.6 用户特征
│   ├── 07_section_time.py              # Sec 1.7 时间分布
│   ├── 08_section_tagging_overview.py  # Sec 2.1 标签总览
│   ├── 09_section_task_stage.py        # Sec 2.2 任务阶段 (A)
│   ├── 10_section_gen_method.py        # Sec 2.3 干预通道 (B)
│   ├── 11_section_domain_object.py     # Sec 2.4 设计领域 (C) + 对象 (D)
│   ├── 12_section_confidence.py        # Sec 2.5 标注置信度
│   ├── 13_section_annotation_tags.py   # Sec 2.6 附注标签
│   ├── 14_section_special_cases.py     # Sec 2.7 特殊类别
│   ├── 15_section_special_behavioral.py # Sec 2.8 特殊行为特征
│   ├── 16_section_markov.py            # Sec 3.1 状态转移
│   ├── 17_section_clustering.py        # Sec 3.2 用户聚类
│   ├── 18_section_learning_curve.py    # Sec 3.3 学习曲线
│   ├── 19_section_cross_analysis.py    # Sec 2.6 交叉分析
│   └── generate_report.py             # 一键生成：运行所有脚本并组装报告
│
├── build_html.py                       # 将 sections/*.html 拼接为完整报告
│
├── processed_data/                     # 预处理中间数据
│   ├── interactions.pkl                # Prompt 级 DataFrame
│   ├── sessions.pkl                    # Session 级 DataFrame
│   ├── users.pkl                       # User 级 DataFrame
│   └── shared.pkl                      # 共享变量（颜色映射等）
│
├── sections/                           # 各章节 HTML 片段
│   └── sec_01_overview.html ... sec_19_cross_analysis.html
│
├── 全量数据_ABCD_全类全量复核订正版_人工抽检订正合并版.xlsx  # 主数据源（打标）
├── session_data.xlsx                   # Session 划分后数据
├── 原始表2026-04.xlsx                  # 原始导出数据
├── codebook.xlsx                       # 标签编码手册
└── 分析报告框架.doc                     # 分析框架设计文档
```

---

## 分析方法

| 分析类型 | 方法 | 应用章节 |
|----------|------|----------|
| 分布描述 | 频数表、百分比、直方图、箱线图 | 全部 |
| 分箱策略 | 对数等距分箱（5 档：极短/短/中/长/极长） | 1.3 Session、1.4 Prompt |
| 有效性验证 | 双人盲测 Kappa/F1、Prompt 相似度、时间间隔 | 1.2 |
| 标签分析 | 多级分类体系（ABCD）、交叉列联表、卡方检验 | Part 2 |
| 行为序列 | Markov 链状态转移矩阵 | 3.1 |
| 用户画像 | K-Means / 层次聚类 | 3.2 |
| 纵向分析 | 固定队列学习曲线（≥12 Session 用户、5 等宽分箱） | 3.3 |
| 特殊案例 | 极端分位数筛选 + 多维对比 | 2.7 |

---

## 使用方式

### 快速查看报告

直接打开 `分析报告.html` 即可。

### 重新生成报告

```bash
# 安装依赖
pip install pandas numpy plotly openpyxl scipy scikit-learn

# 一键生成（依次运行所有脚本并组装）
python scripts/generate_report.py

# 或分步执行
python scripts/01_preprocess.py          # 预处理
python scripts/02_section_overview.py    # 生成各 section（依次运行 02~19）
# ...
python build_html.py                     # 组装为完整报告
```

### 修改单个章节

```bash
python scripts/04_section_prompt.py      # 重新生成该 section 的 HTML
python build_html.py                     # 重新组装报告
```

---

## 技术栈

- **Python 3.10+**：数据处理与分析
- **Pandas / NumPy**：数据操作
- **Plotly**：交互式图表（内嵌为 JSON，无需联网）
- **SciPy / scikit-learn**：统计检验与聚类
- **HTML/CSS**：报告呈现（单文件自包含，系统字体栈）
