# 描述性统计分析报告 — 项目交接文档

## 1. 项目概述

从设计师与 GenAI 设计工具的交互日志（`session_data.xlsx`，3667 条记录、46 位用户、413 个 Session，覆盖 2026-04-01 至 2026-04-29）生成一份**自包含的离线 HTML 描述性统计报告**。

**输出物**：单个 5.0MB 的 `descriptive_analysis_report.html`，无任何外部依赖（Plotly.js 内嵌、字体使用系统栈），拷到任何电脑上双击即可打开。

---

## 2. 文件结构与数据流

```
data_analysis/
├── session_data.xlsx               # 输入：清洗后交互数据
├── 原始表2026-04.xlsx              # 输入：原始数据（仅用于第 1 节清洗前后对比）
│
├── 01_preprocess.py                # [1] 数据预处理 → 生成 processed_data/*.pkl
├── 02_section_overview.py          # [2] 第 1-2 节 → sections/sec_01_overview.html
├── 03_section_session.py           # [3] 第 3 节   → sections/sec_03_session.html
├── 04_section_prompt.py            # [3] 第 4 节   → sections/sec_04_prompt.html
├── 05_section_image.py             # [3] 第 5 节   → sections/sec_05_image.html
├── 06_section_user.py              # [3] 第 6 节   → sections/sec_06_user.html
├── 07_section_time.py              # [3] 第 7 节   → sections/sec_07_time.html
├── build_html.py                   # [4] 组装全部章节 → descriptive_analysis_report.html
│
├── processed_data/                 # 中间数据（pickle 格式）
│   ├── interactions.pkl            # 3667 行 × 30 列，交互级数据
│   ├── sessions.pkl                # 413 行，Session 级聚合
│   ├── users.pkl                   # 46 行，用户级聚合
│   └── shared.pkl                  # 清洗前后对比用共享数据
│
└── sections/                       # 各节 HTML 片段（中间产物）
    ├── sec_01_overview.html        # 第 1-2 节合并
    ├── sec_03_session.html
    ├── sec_04_prompt.html
    ├── sec_05_image.html
    ├── sec_06_user.html
    └── sec_07_time.html
```

**数据流**：`xlsx → 01_preprocess → .pkl → 02~07_section → .html 片段 → build_html → 最终报告`

---

## 3. 构建命令

```bash
# 完整构建（按顺序执行）
uv run --with pandas,openpyxl,numpy python 01_preprocess.py
uv run --with pandas,openpyxl,numpy,scipy,plotly python 02_section_overview.py
uv run --with pandas,openpyxl,numpy,scipy,plotly python 03_section_session.py
uv run --with pandas,openpyxl,numpy,scipy,plotly python 04_section_prompt.py
uv run --with pandas,openpyxl,numpy,scipy,plotly python 05_section_image.py
uv run --with pandas,openpyxl,numpy,scipy,plotly python 06_section_user.py
uv run --with pandas,openpyxl,numpy,scipy,plotly python 07_section_time.py
uv run --with pandas,openpyxl,numpy,scipy,plotly python build_html.py

# 如果仅修改某一节，只需重跑该节 + build_html
# 如果修改了预处理逻辑，必须从 01 开始全部重跑
```

依赖通过 `uv run --with` 内联声明，不需要 `pip install` 或 `requirements.txt`。依赖包：`pandas`, `openpyxl`, `numpy`, `scipy`, `plotly`。

---

## 4. 数据预处理（01_preprocess.py）

### 4.1 核心派生字段

| 字段 | 来源 | 说明 |
|------|------|------|
| `image_count` | `uploaded_image_local_path` | JSON 列表解析 → 数组长度 |
| `prompt_text` | `generation_params` | JSON 解析 → 提取 `messages[0].content[0].text` |
| `prompt_len` | `prompt_text` | **中英文混合计数**（见 4.2） |
| `prompt_len_bin` | `prompt_len` | 分箱：极短 ≤20 / 短 21-60 / 中 61-150 / 长 151+ |
| `success` | `success` 字段 | 布尔值 |
| `timestamp_dt` | `timestamp` | 解析为 datetime |
| `hour` / `weekday` / `date` / `is_weekend` | `timestamp_dt` | 时间派生 |

### 4.2 中英文混合字数计数（重要）

**规则**：汉字按字计，英文按单词计，数字串按一个词计。

```python
def count_mixed_length(text):
    cjk_chars = len(re.findall(r'[一-鿿㐀-䶿]', text))
    residual = re.sub(r'[一-鿿㐀-䶿]', ' ', text)
    word_count = len(re.findall(r'[a-zA-Z0-9]+', residual))
    return cjk_chars + word_count
```

**设计理由**：若用 `len()` 逐字符计数，英文 Prompt 会被严重高估（如 "This photograph captures..." 计为 756 字而非约 120 词）。混合计数后分布形态基本不变但长尾缩短（max 从 756 → 538）。

### 4.3 Session 级 / 用户级聚合

- **sessions 表**：`round_count`（轮次）、`round_bin`（轮次分箱 5 类）、`session_split_reason`
- **users 表**：`session_count`、`total_interactions`、`avg_prompt_len` 等

---

## 5. 各节分析内容与方法

### 第 1 节：数据概览
- 仅 HTML + 统计卡片，无图表
- 5 条摘要结论 + 清洗前后对比表（交互数、用户数）
- 数据来源：`shared.pkl`（原始数据指标）+ `processed_data/*.pkl`

### 第 2 节：数据清洗与 Session 划分
- 纯文字说明：清洗流程、Session 定义原则、剔除标准、有效性检验
- Session 划分原因分布：时间间隔超阈值 / Prompt 相似度低于阈值 / 首次记录 / 继续

### 第 3 节：Session 特征分析
- **3.1 Session 轮次分布**（柱状图）：对数分箱 [1, 2-4, 5-9, 10-19, 20-49, 50-99, 100-186]
- **3.2 Session 深度分布**（柱状图）：总 Prompt 字数，对数分箱
- **3.3 Session 长度分类**（HTML 表格）：5 类，含"对数等距分箱法"科学说明
- **3.4 交互成功率**（环形图）：成功/失败比例
- **Q-Q 图**（散点+参考线）：轮次正态性检验，标注 R²
- **3.5 异常案例分析**（3 组可折叠面板）：轮次异常 / 深度异常 / 时长异常，含 Prompt 摘录

统计量：均值、中位数、标准差、Q1/Q3/IQR、偏度、峰度

### 第 4 节：Prompt 特征分析
- **4.1 Prompt 字数分布**（柱状图）：6 个分箱 [1-20, 21-50, 51-100, 101-200, 201-400, 401-756]
- **4.2 Prompt 长度分类**（HTML 表格）：4 类，含分箱方法论说明
- **Q-Q 图**（散点+参考线）：正态性检验
- **4.3 异常案例分析**（2 组可折叠面板）：超长 Prompt Top 3 / Prompt 缺失记录
- 点击截断文本可弹窗查看全文（见第 7 节）

### 第 5 节：图片上传特征分析
- **5.1 上传图片数量分布**（柱状图）：0-5 张，标注百分比
- **5.2 有/无图片比例**（环形图）
- **5.2 图片与文本量相关性**（纯文本，3 组系数）：
  - Session 深度 vs 平均图片数
  - Session 轮次 vs 平均图片数
  - 交互级别：图片数 vs Prompt 字数
  - 每组报告 Pearson r 和 Spearman ρ 及 p 值
- **5.3 异常案例分析**（2 组可折叠面板）：高频图片 Session / 纯文本 Session

### 第 6 节：用户参与度分析
- **6.1 用户 Session 分布**（直方图）：标注均值/中位数
- **6.2 每用户 Session 轮次**（直方图）：标注均值/中位数
- **6.2 用户交互深度统计**（2 张 HTML 表格）：
  - 用户每 Session 平均字数分箱
  - 用户每 Prompt 平均字数分箱

### 第 7 节：时间分布分析
- **7.1 星期分布**（柱状图）：工作日/周末分色
- **7.2 小时分布**（柱状图）：高峰时段 14:00-17:00 高亮
- **7.3 轮次间隔时间分布**（柱状图）：8 个时间区间
- **7.4 Session 持续时间分布**（柱状图）：含"一次交互"类别
- **7.5 热力图**（星期 × 小时）：Plasma 色阶
- **7.6 每日交互量趋势**（折线图）

---

## 6. 统计规范

### 6.1 数值精度规则

| 数据类型 | 精度 | 示例 |
|----------|------|------|
| 计数变量均值/中位数/Q1/Q3/IQR | `.0f`（整数） | 均值 9 轮 |
| 字数均值/中位数 | `.0f`（整数） | 均值 87 字 |
| 计数变量标准差 | `.1f` | 标准差 12.3 轮 |
| 百分比 | `.1f` | 97.2% |
| 偏度、峰度 | `.2f` | 偏度 3.45 |
| 相关系数 r / ρ | `.3f` | r = 0.123 |
| p 值 | `.4f` | p = 0.0523 |
| R² | `.4f` | R² = 0.9876 |

**设计理由**：计数变量显示小数属于"虚假精度"——不存在 8.88 轮交互。标准差等连续测度保留 1 位小数，分布形态指标保留 2 位，推论统计量（r、p）遵循学科惯例。

### 6.2 对数等距分箱法

右偏分布（轮次、深度、字数）均采用**对数等距分箱**：阈值取几何级数，各区间在对数刻度上宽度大致相等。

- **Session 轮次**：1, 2, 5, 10, 20, 50, 100, 200（约 2-3 倍倍增）
- **Prompt 字数**：1, 20, 50, 100, 200, 400, 800（约 2-3 倍倍增）
- **Session 深度**：1, 100, 300, 1K, 3K, 10K, 30K, 100K, 300K

实现方式：`pd.cut()` 手动分箱 + `go.Bar` 柱状图，**不使用** Plotly 的 `go.Histogram` + `log` X 轴（该方式会导致低值区间柱体过细）。

### 6.3 Q-Q 图

使用 `scipy.stats.probplot` 检验变量偏离正态的程度。样本分位数 vs 理论正态分位数散点图 + 红色参考对角线，标注 R²（由 probplot 返回的回归系数换算）。

---

## 7. 交互功能设计

### 7.1 异常案例折叠面板

使用原生 `<details>` + `<summary>` 元素，无需 JavaScript。每个面板包含多张异常案例卡片，展示 Session ID、用户、时间范围、关键指标和 Prompt 文本摘录。

各节左边缘色条与章节主题色一致（紫/青/蓝）。

### 7.2 Prompt 全文弹窗

截断的 Prompt 文本带有虚线下划线，点击后弹出居中大窗显示完整文本。

- 实现：CSS 弹窗 + 少量 JS（`outlierModal` 内）
- 关闭方式：点击遮罩层 / 点击 × 按钮 / 按 Esc
- 弹窗尺寸：宽 90vw（最大 800px），高 85vh，内容区可滚动
- 文本通过隐藏的 `<span class="ex-tooltip">` 存储，JS 读取后填入弹窗
- 所有用户输入文本经 `html.escape()` 转义，防止 HTML 注入

### 7.3 页面进入动画

各 section 使用 `@keyframes fadeInUp` + 递增 `animation-delay`，页面加载时产生 7 个章节依次淡入上移的视觉效果。

---

## 8. 网页设计与排版

### 8.1 布局架构

```
┌──────────────────────────────────────────────┐
│  page-wrapper (max-width: 1480px, 居中)       │
│  ┌──────────┬─────────────────────────────┐  │
│  │  nav#toc │  <main>                      │  │
│  │  240px   │  7 个 <section> + 分隔线     │  │
│  │  sticky  │  max-width: 820px, 居中      │  │
│  │  100vh   │                              │  │
│  └──────────┴─────────────────────────────┘  │
└──────────────────────────────────────────────┘
```

- 左侧粘性导航栏（240px）始终可见，带圆点指示器 + hover 高亮
- 主内容区最大 820px，居中于剩余空间
- 响应式：≤1000px 时隐藏导航栏，主内容全宽

### 8.2 色彩系统

5 种章节主题色 + 灰度系统，通过 CSS 自定义属性（`--purple-*`、`--teal-*` 等）管理。

| 章节 | 主题色 | 色值 |
|------|--------|------|
| 第 1-3 节 | Purple | `#8B5CF6` |
| 第 4 节 | Teal | `#14B8A6` |
| 第 5 节 | Blue | `#3B82F6` |
| 第 6 节 | Amber | `#F59E0B` |
| 第 7 节 | Rose | `#F43F5E` |

灰度系统：从 `--gray-50`（`#FAFAFA`）到 `--gray-950`（`#0A0A0A`），背景色 `#FDFDFC`（暖白微偏暖）。

### 8.3 字体

使用纯系统字体栈，无外部字体依赖，确保离线可用：

```
"Helvetica Neue", "SF Pro Text", "Microsoft YaHei", "PingFang SC",
 system-ui, -apple-system, sans-serif
```

- macOS：优先 SF Pro Text → PingFang SC（中文）
- Windows：优先 Helvetica Neue → Microsoft YaHei（中文）
- 代码/等宽：`"SF Mono", "JetBrains Mono", "Cascadia Code", monospace`

### 8.4 排版尺度

| 元素 | 规格 |
|------|------|
| 正文 | 15px / 1.65 行高 |
| 标题 h2 | 24px / 700 weight |
| 标题 h3 | 18px / 600 weight |
| 统计指标卡片数字 | 28px / 700 weight |
| 图表注释 | 12px / 灰色 / 左边框 |
| Section 间距 | 56px padding |
| 圆角 | 4px (sm) / 6px (md) |

### 8.5 Plotly 图表统一配置

所有图表通过 `layout()` 函数统一设置：
- 模板：`plotly_white`
- 高度：500px
- 字体：`Microsoft YaHei, SimHei, PingFang SC, sans-serif`
- 标题 18px / 坐标轴 13px / 刻度 11px
- Margin：l=80, r=40, t=80, b=60

### 8.6 其他细节

- **图表容器**（`.chart-container`）：1px 边框 + hover 加深，`overflow-x: auto` 防止移动端溢出
- **统计卡片**（`.stat-card`）：顶部 3px 彩色装饰条，多色轮播
- **表格**（`.overview-table`）：居中排列，hover 行高亮，最后一行无底部边框
- **Blockquote**：淡灰背景 + 紫色左边框
- **`.chart-note`**：灰色背景 + 左边框，标注数据处理细节
- **过渡动画**：`cubic-bezier(0.16, 1, 0.3, 1)`（类似 ease-out-expo），250ms

---

## 9. 关键设计决策与经验

### 9.1 为什么不用 Plotly 直方图的 log X 轴

`go.Histogram(x=..., nbinsx=...)` 配合 `update_xaxes(type="log")` 会导致：低值区间数据范围窄 → 柱体在视觉上极细。改用 `pd.cut()` 手动对数分箱 + `go.Bar` 柱状图，X 轴是分类标签而非连续数值，柱宽均匀。

### 9.2 为什么单独建立 `prompt_len` 而非直接复用原始数据

原始数据中无此字段。且中英文混合场景下 `len()` 字符计数会高估英文 Prompt。定义统一的 `count_mixed_length()` 函数，在预处理阶段一次性计算，所有后续分析复用同一口径。

### 9.3 为什么文本描述和图表内容放在一起

初版将所有分析文字集中在图表之前，用户反馈"很割裂"。改为每张图前放置对应的 `<div class="analysis-text">`，图文一一对应，阅读体验连贯。

### 9.4 为什么 Session 长度分类和 Prompt 长度分类用表格而非图表

直方图已展示分布，表格补充精确数量和占比，且提供"对数等距分箱法"的方法论说明，增强报告的科学严谨性。

### 9.5 `<details>` 面板 vs 自定义 JS 组件

异常案例折叠面板使用原生 `<details>` 而非 JS 组件——零 JS 依赖，所有浏览器原生支持，不会因 JS 加载失败而损坏。

### 9.6 关于 `include_plotlyjs` 的优化

`build_html.py` 从本地 Plotly 包目录读取 `plotly.min.js`（约 3.5MB 压缩后），在首张图之前以 `<script>` 标签嵌入。各节脚本调用 `to_html(include_plotlyjs=False)` 避免重复嵌入。这是生成 5.0MB 自包含 HTML 的关键——若不嵌入，离线无法打开。

---

## 10. 修改指南

### 修改某一节的内容或图表

1. 编辑对应的 `0X_section_*.py` 脚本
2. 运行该脚本 + `build_html.py`
3. 刷新浏览器查看效果

### 修改全局样式

编辑 `build_html.py` 中的 `<style>` 块（约 120-900 行），重新运行 `build_html.py` 即可（不需要重跑各节脚本）。

### 添加新的分析维度

1. 如需新的派生字段 → 修改 `01_preprocess.py`，从步骤 1 开始全量重跑
2. 仅需现有字段的聚合 → 直接在对应 section 脚本中添加，重跑该节 + `build_html.py`

### 调试某个图表

在对应 section 脚本末尾临时添加：
```python
fig.show()  # Plotly 会在浏览器中打开交互式图表
```

### 修改分箱阈值

需同步修改两处：
1. `01_preprocess.py` 中的 bin edges（影响 `.pkl` 中的分箱字段）
2. 对应 section 脚本中的 bin edges（影响图表渲染）

---

## 11. 已知注意事项

- **时间戳格式**：从 pickle 读回后是字符串，使用前需 `pd.to_datetime()` 转换
- **f-string 中文引号**：中文字符 `""`（U+201C/U+201D）在 f-string 内可能与 Python 的 `"` 分隔符冲突，改用单引号包裹或使用非 f-string
- **section 脚本间独立**：各脚本各自读取 `.pkl`，不共享 Python 运行时状态，因此修改一个脚本不影响其他
- **报告文件较大（5MB）**：因为 Plotly.js 完整嵌入。如需减小体积可改为 CDN 引用，但会失去离线可打开的能力
- **`uv` 包管理器**：项目使用 `uv run --with` 声明临时依赖，如果环境没有 `uv`，需先安装 `pip install uv`，或改为 `pip install pandas openpyxl numpy scipy plotly && python xxx.py`
