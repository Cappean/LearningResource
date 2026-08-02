# Plotly 交互式数据可视化（Plotly Interactive Visualization）

> 📌 **适用版本**：Python 3.10+ / plotly 5.18+
> 📖 **前置要求**：掌握 Python 基础、NumPy 数组操作、pandas DataFrame 基本概念；建议先看 python_numpy.md、python_pandas.md

---

## 〇、开篇：为什么需要交互式可视化？

设想两个真实场景：

场景一：你向老板汇报季度销售数据，用 Matplotlib 画了一张静态柱状图。老板指着图中第 7 根柱子问"这个月具体销售额多少？"——你看不清，得回去翻数据表才能回答。

场景二：你做了一份用户行为分析报告，里面有 10 张静态图。每张图只能从一个角度展示数据，想换维度（如按地区/按时间段/按产品类目分组）就得重新画图，无法现场探索。

Matplotlib 是 Python 可视化的奠基者，但它生成的是**静态图**（Static Plot）——图片一旦生成就固定了，无法缩放、无法悬停查看数值、无法点击切换图例。Plotly 从一开始就定位为**交互式可视化库**（Interactive Visualization Library），生成的图表天生支持鼠标悬停（hover）显示数值、滚轮缩放、点击图例切换显示、框选区域等交互操作，且可一键导出为 HTML 文件在浏览器中分享，无需安装任何环境即可探索数据。

Plotly 提供两套 API：
- **Plotly Express（高级 API）**：一行代码出图，参数即配置，适合快速探索和 90% 日常场景
- **Graph Objects（底层 API）**：精细控制每个元素，适合定制复杂图表

掌握这两套 API 的配合使用，你就能应对从"快速看数据"到"出版级定制图"的全流程需求。

### 横向对比：Plotly vs Matplotlib

| 维度 | Matplotlib | Plotly |
|------|-----------|--------|
| 定位 | 静态科学绘图 | 交互式 Web 可视化 |
| 输出 | 静态图片（PNG/SVG/PDF） | 交互 HTML + 静态图片 |
| 交互 | 无（静态） | 原生支持 hover/缩放/点击/图例切换 |
| API 风格 | 状态式（pyplot）+ 面向对象 | 声明式（Figure 结构） |
| 出图速度 | 一行 `plt.plot()` | 一行 `px.scatter()` |
| 美观度默认 | 朴素（需手动调） | 现代美观（默认主题好看） |
| 3D 图表 | 支持（mplot3d，笨重） | 原生支持，交互旋转 |
| 动画 | 需.FuncAnimation，繁琐 | `animation_frame=` 一参数 |
| 学习成本 | 低门槛，精通难 | 中等（两套 API） |
| 大数据性能 | 较好（静态渲染） | 一般（浏览器渲染有上限） |
| 中文支持 | 需配字体，常见坑 | 较好（但仍需注意） |
| 生态 | 科学出版主流 | 商业/仪表盘/Web 场景 |
| 衔接 Dash 仪表盘 | 不直接支持 | 原生支持（Dash 基于 Plotly） |
| 文件体积 | 小（图片） | 大（HTML 含 JS） |

**选型指南**：
- 科学论文、期刊投稿、LaTeX 嵌入 → 用 Matplotlib（静态、出版级）
- 数据探索、商业报告、Web 分享、交互分析 → 用 Plotly
- 需要鼠标悬停看数值、缩放、点击切换 → 用 Plotly
- 大数据量（>10 万点）静态散点 → 用 Matplotlib（性能更好）
- 仪表盘（Dashboard）→ Plotly + Dash 一站式
- 极简快速出图看分布 → 两者都行，看习惯
- 科学计算教学 → Matplotlib（更接近底层，利于理解绘图原理）

实际项目中两者常配合使用：探索阶段用 Plotly 快速交互查看，定稿后用 Matplotlib 输出出版级静态图。

---

## 一、Plotly 基础认知与 Plotly Express

### 1.1 为什么需要它

数据可视化最常见的需求是"快速看数据分布和关系"：散点图看两个变量的相关性、折线图看趋势、柱状图看对比、直方图看分布、饼图看占比。如果每种图都要手动创建 Figure、添加 Trace、配置 Layout，开发效率极低。Plotly Express（简称 px）把这些常用图表封装成一行函数调用，传入 DataFrame 即可出图，且默认带交互，覆盖 90% 的日常可视化场景。

### 1.2 怎么用

**安装**：`pip install plotly`

**核心模式**：`px.图表类型(data_frame, x='列名', y='列名', ...)` 返回 Figure 对象，`fig.show()` 显示。

**常用图表函数**：
- `px.scatter(df, x, y)`：散点图（Scatter Plot），看两变量关系
- `px.line(df, x, y)`：折线图（Line Chart），看趋势
- `px.bar(df, x, y)`：柱状图（Bar Chart），看分类对比
- `px.histogram(df, x)`：直方图（Histogram），看分布
- `px.pie(df, values, names)`：饼图（Pie Chart），看占比
- `px.box(df, x, y)`：箱线图（Box Plot），看统计分布

**参数约定**：`color='列名'` 按该列分组着色，`size='列名'` 按该列映射点大小，`hover_name='列名'` 悬停显示标题，`title='标题'` 设标题。

### 1.3 试一试

```python
import plotly.express as px  # 导入 Plotly Express，约定缩写 px
import plotly.data as pdata  # 内置数据集

# 1. 散点图：鸢尾花数据集（iris），看花萼长度 vs 花瓣长度
df_iris = pdata.iris()  # 加载内置鸢尾花数据集
fig = px.scatter(
    df_iris,  # 数据源 DataFrame
    x='sepal_length',  # x 轴列名
    y='petal_length',  # y 轴列名
    color='species',  # 按品种着色
    title='鸢尾花花萼长度 vs 花瓣长度'  # 标题
)
fig.show()  # 在浏览器/Jupyter 中显示交互图
# 交互行为：鼠标悬停每个点显示具体数值；点击右侧图例切换显示某品种；
# 滚轮缩放；拖动框选区域放大；双击复位

# 2. 折线图：模拟时间序列
import pandas as pd
dates = pd.date_range('2026-01-01', periods=12, freq='M')  # 12 个月
df_sales = pd.DataFrame({
    'month': dates,  # 月份
    'sales': [100, 120, 115, 140, 160, 180, 175, 190, 210, 230, 245, 260],  # 销售额
    'cost': [60, 70, 68, 80, 90, 100, 95, 105, 115, 125, 130, 140]  # 成本
})
fig = px.line(
    df_sales,  # 数据
    x='month',  # x 轴：月份
    y=['sales', 'cost'],  # y 轴：多列对比
    title='2026 年度销售额与成本趋势'
)
fig.show()
# 交互行为：悬停看每月具体数值；点击图例 'sales'/'cost' 切换显示

# 3. 柱状图：分类对比
df_bar = pd.DataFrame({
    'product': ['A', 'B', 'C', 'D'],  # 产品名
    'sales': [150, 230, 98, 170]  # 销量
})
fig = px.bar(df_bar, x='product', y='sales', title='各产品销量对比')
fig.show()
# 交互行为：悬停柱子看精确数值；点击图例切换

# 4. 直方图：看数据分布
import numpy as np
scores = np.random.normal(75, 10, 500)  # 模拟 500 个正态分布成绩
df_hist = pd.DataFrame({'score': scores})
fig = px.histogram(df_hist, x='score', nbins=20, title='考试成绩分布')
fig.show()
# 交互行为：悬停柱子看该分数段人数；拖动选区放大

# 5. 饼图：占比
df_pie = pd.DataFrame({
    'category': ['搜索', '直接', '社交', '推荐'],  # 流量来源
    'count': [450, 280, 180, 90]  # 访问量
})
fig = px.pie(df_pie, values='count', names='category', title='流量来源占比')
fig.show()
# 交互行为：悬停扇区看百分比；点击某类别将其"拉出"突出显示
```

**预期输出**：5 张交互图在浏览器或 Jupyter 中弹出，鼠标悬停显示数值，可缩放、点击图例切换。直方图右侧 Y 轴显示该分数段频数；饼图悬停显示百分比。

### 1.4 ⚠️ 常见坑

- **坑 1：`fig.show()` 在脚本中无反应** — 在纯 Python 脚本中运行会自动打开浏览器显示；Jupyter Notebook 中需确保安装 `nbformat`。正确做法：脚本运行后查看默认浏览器，Jupyter 中确保环境完整。
- **坑 2：列名写错不报错但出空图** — `x='sepal_lenght'`（拼写错误）不会报错，图表为空。正确做法：先用 `df.columns` 确认列名，或用 IDE 自动补全。
- **坑 3：DataFrame 不是"长格式"导致多列无法对比** — `px.line(df, x='month', y=['sales','cost'])` 要求 y 是列名列表，部分旧版本不支持，需 melt 成长格式。正确做法：升级 plotly 5.0+，或用 `df.melt(id_vars=['month'])` 转长格式。

### 1.5 进阶说明

- `px.scatter_matrix(df)`：散点矩阵，一次看多变量两两关系
- `px.treemap(df, path=[...], values=...)`：树状图，看层级占比
- `px.sunburst(df, path=[...], values=...)`：旭日图，层级+占比
- `px.imshow(matrix)`：热力图（Heatmap），看矩阵数据
- 内置数据集：`plotly.data.iris() / tips() / gapminder() / stocks()` 等

---

## 二、Graph Objects：底层 API 与精细控制

### 2.1 为什么需要它

Plotly Express 一行出图很爽，但当你需要"在一张图上叠加散点+折线+误差棒"、"子图之间共享 X 轴"、"自定义每条线的颜色和图例顺序"、"在指定坐标添加注释文字"时，Express 的参数不够用了。Graph Objects（go）是 Plotly 的底层 API，暴露了 Figure/Trace/Layout 三个核心对象，让你像搭积木一样精确控制图表的每个元素。Express 本质上也是生成 go.Figure，掌握 go 才能解锁 Plotly 的全部能力。

### 2.2 怎么用

**三大核心对象**：
- **Figure**（图）：最外层容器，包含 data 和 layout
- **Trace**（轨迹）：一条数据序列，如一条 Scatter、一条 Bar、一个 Surface
- **Layout**（布局）：全局配置，如标题、坐标轴、图例、背景色

**基本流程**：
```python
import plotly.graph_objects as go
trace = go.Scatter(x=[...], y=[...], mode='lines', name='序列1')  # 创建 Trace
layout = go.Layout(title='标题', xaxis_title='X轴')  # 创建 Layout
fig = go.Figure(data=[trace], layout=layout)  # 组装成 Figure
fig.show()
```

**Trace 的 mode 参数**（Scatter 专用）：
- `'markers'`：仅点
- `'lines'`：仅线
- `'lines+markers'`：点+线
- `'lines+markers+text'`：再加文字标签

### 2.3 试一试

```python
import plotly.graph_objects as go  # 导入 Graph Objects，缩写 go
import numpy as np

# 1. 单条折线
x = np.arange(0, 10, 0.1)  # x 数据
y = np.sin(x)  # y 数据
trace = go.Scatter(
    x=x, y=y,  # 数据
    mode='lines',  # 仅线
    name='sin(x)',  # 图例名
    line=dict(color='blue', width=2)  # 线样式
)
fig = go.Figure(data=[trace])  # 组装 Figure
fig.show()  # 显示
# 交互行为：悬停曲线显示 (x, y) 坐标

# 2. 多 Trace 叠加（散点+折线+参考线）
trace1 = go.Scatter(x=x, y=np.sin(x), mode='lines', name='sin(x)')  # 正弦曲线
trace2 = go.Scatter(x=x, y=np.cos(x), mode='markers', name='cos(x)',
                    marker=dict(size=4, color='red'))  # 余弦散点
trace3 = go.Scatter(x=[0, 10], y=[0, 0], mode='lines', name='y=0',
                    line=dict(dash='dash', color='gray'))  # 参考线 y=0
fig = go.Figure(data=[trace1, trace2, trace3])  # 三个 Trace 叠加
fig.show()
# 交互行为：分别悬停三条曲线；点击图例切换显示

# 3. 精细 Layout 控制
layout = go.Layout(
    title='正弦与余弦函数对比',  # 标题
    xaxis=dict(title='x 轴', range=[0, 10], gridcolor='lightgray'),  # X 轴配置
    yaxis=dict(title='y 轴', range=[-1.5, 1.5], gridcolor='lightgray'),  # Y 轴配置
    legend=dict(x=0.8, y=1),  # 图例位置
    plot_bgcolor='white'  # 绘图区背景
)
fig = go.Figure(data=[trace1, trace2, trace3], layout=layout)  # 应用 Layout
fig.show()
# 交互行为同上，但视觉样式更精细

# 4. 使用 update_layout 链式配置（更常用）
fig = go.Figure(data=[trace1])
fig.update_layout(
    title='动态更新标题',
    xaxis_title='横坐标',
    yaxis_title='纵坐标',
    template='plotly_white'  # 应用白色主题
)
fig.show()
```

**预期输出**：4 张交互图依次显示。第 2 张图叠加正弦曲线、余弦散点、y=0 参考线；第 3 张图精细控制标题、坐标轴范围、图例位置、背景色；第 4 张图展示链式 `update_layout` 用法。

### 2.4 ⚠️ 常见坑

- **坑 1：`mode` 写错不出图** — `'line'`（少 s）不会报错但只显示点。正确做法：`mode='lines'`（复数）或 `'markers'`。
- **坑 2：Trace 顺序与图例顺序不一致** — 图例按 Trace 在 `data` 列表中的顺序显示。正确做法：调整 `data=[...]` 中 Trace 的顺序即可。
- **坑 3：Layout 配置不生效** — `go.Layout(title=...)` 和 `fig.update_layout(title=...)` 不要混用，后者会覆盖前者。正确做法：统一用 `update_layout`，避免创建 Layout 对象再传给 Figure。

### 2.5 进阶说明

- `fig.add_trace(trace)`：向已有 Figure 追加 Trace，比重建 Figure 高效
- `fig.update_traces(...)`：批量更新所有 Trace 的属性
- `fig.for_each_trace(fn)`：遍历每个 Trace 做定制
- Trace 类型丰富：`go.Bar / go.Histogram / go.Box / go.Heatmap / go.Surface` 等

---

## 三、交互特性

### 3.1 为什么需要它

Plotly 区别于 Matplotlib 的核心价值就是"交互"。理解交互能力的边界，你才知道何时该用 Plotly、何时用 Matplotlib 即可。交互特性包括：鼠标悬停（hover）显示数据点详情、滚轮/双指缩放（zoom）、拖动平移（pan）、点击图例切换显示（legend click）、框选区域（box select/lasso select）、工具栏下载图片（download）。这些能力默认开启，无需额外代码。

### 3.2 怎么用

**交互模式默认开启**，常用自定义：

**悬停定制**：
- `hover_data={'col1': True, 'col2': ':.2f'}`：额外显示列，格式化
- `hover_name='列名'`：悬停标题
- `fig.update_traces(hovertemplate='x: %{x}<br>y: %{y}')`：自定义悬停模板

**图例交互**：
- 单击图例：隐藏/显示该 Trace
- 双击图例：仅显示该 Trace（隔离）

**工具栏**（右上角）：下载 PNG、缩放、平移、框选、套索、复位

### 3.3 试一试

```python
import plotly.express as px
import plotly.data as pdata

df = pdata.gapminder().query("year == 2007")  # 2007 年各国数据
# 列：country, continent, year, lifeExp, pop, gdpPercap

# 1. 自定义悬停信息
fig = px.scatter(
    df,
    x='gdpPercap',  # 人均 GDP
    y='lifeExp',  # 预期寿命
    size='pop',  # 点大小映射人口
    color='continent',  # 颜色映射大洲
    hover_name='country',  # 悬停标题为国家名
    hover_data={
        'gdpPercap': ':.0f',  # GDP 保留 0 位小数
        'lifeExp': ':.1f',  # 寿命保留 1 位小数
        'pop': ':,',  # 人口千分位分隔
        'continent': False  # 不显示大洲（已在颜色中体现）
    },
    title='2007 年各国 GDP 与预期寿命关系'
)
fig.show()
# 交互行为：悬停每个点显示"国家名 / GDP / 寿命 / 人口"；
# 点击右侧大洲图例切换显示；滚轮缩放；框选区域

# 2. 自定义悬停模板（Graph Objects 方式）
import plotly.graph_objects as go
fig = go.Figure(go.Scatter(
    x=[1, 2, 3, 4],  # x 数据
    y=[10, 20, 15, 25],  # y 数据
    mode='lines+markers',  # 点+线
    hovertemplate='月份: %{x}<br>销量: %{y} 万<br><extra></extra>'
    # %{x} %{y} 是占位符，<extra></extra> 隐藏默认的 Trace 名
))
fig.show()
# 交互行为：悬停显示"月份: 1\n销量: 10 万"

# 3. 关闭某些交互（如禁用缩放）
fig.update_layout(
    xaxis=dict(fixedrange=True),  # 固定 X 轴范围，禁止缩放
    dragmode='pan'  # 默认拖动模式改为平移
)
fig.show()
# 交互行为：X 轴无法缩放，鼠标拖动为平移

# 4. 点击事件（需 Dash 回调，此处仅概念演示）
# fig = go.Figure(...)
# fig.update_traces(selectedpoints=[0, 2],  # 默认选中第 0、2 个点
#                   selected=dict(marker=dict(color='red')),
#                   unselected=dict(marker=dict(opacity=0.3)))
```

**预期输出**：3 张交互图。第 1 张图为气泡图（Bubble Chart），悬停显示国家详情，点大小代表人口；第 2 张图悬停显示自定义模板文字；第 3 张图 X 轴固定不可缩放，拖动为平移模式。

### 3.4 ⚠️ 常见坑

- **坑 1：hover_data 列不存在报错** — `hover_data={'wrong_col': True}` 抛 KeyError。正确做法：确认列名存在，或用 `hover_data=['col1', 'col2']` 列表形式。
- **坑 2：hovertemplate 中 `%{x}` 显示原始索引而非数据** — 原因：x 轴为分类轴时 `%{x}` 是分类值，需 `%{x}` 配合 `text` 参数。正确做法：用 `%{text}` 显示自定义文本，通过 `text=` 列传入。
- **坑 3：禁用所有交互导致无法查看数据** — `staticPlot=True` 会完全关闭交互。正确做法：仅在导出静态预览时用，正常场景保持默认。

### 3.5 进阶说明

- `fig.update_layout(hovermode='x')`：悬停时高亮同一 X 值的所有 Trace
- `fig.update_layout(hoverdistance=10)`：调整悬停敏感距离
- Dash 框架：可绑定 `click_data / selected_data` 回调，实现点击触发后端逻辑
- `fig.write_html(include_plotlyjs='cdn')`：减小 HTML 体积（用 CDN 加载 JS）

---

## 四、子图与多图布局

### 4.1 为什么需要它

单张图只能展示一个维度的关系，但实际分析常常需要"多角度对比"：看销售额趋势的同时看地区分布、看产品销量的同时看利润率、看时间序列的同时看分布。把多张图并排排列形成子图（Subplot），既能对比又能节省屏幕空间。Plotly 的 `make_subplots` 函数支持灵活的子图布局，包括网格排列、共享坐标轴、混合子图类型（如折线+饼图）。

### 4.2 怎么用

**基本用法**：
```python
from plotly.subplots import make_subplots
fig = make_subplots(
    rows=2, cols=2,  # 2 行 2 列网格
    subplot_titles=('图1', '图2', '图3', '图4'),  # 每个子图标题
    shared_xaxes=True,  # 共享 X 轴
    specs=[[{'type': 'xy'}, {'type': 'xy'}],  # 每个格子支持的类型
           [{'type': 'xy'}, {'type': 'domain'}]]  # domain 用于饼图
)
fig.add_trace(trace, row=1, col=1)  # 向指定位置添加 Trace
```

**关键参数**：
- `rows / cols`：网格行列数
- `subplot_titles`：各子图标题
- `shared_xaxes / shared_yaxes`：是否共享坐标轴（'all' / 'rows' / 'cols' / False）
- `specs`：二维列表，指定每个格子的类型，如 `{'type': 'domain'}` 用于饼图、`{'type': 'scene'}` 用于 3D
- `row_heights / column_widths`：自定义行列高度/宽度比例

### 4.3 试一试

```python
from plotly.subplots import make_subplots
import plotly.graph_objects as go
import numpy as np

# 1. 2x2 子图
fig = make_subplots(
    rows=2, cols=2,  # 2 行 2 列
    subplot_titles=('正弦', '余弦', '二次函数', '绝对值'),  # 4 个子图标题
    shared_xaxes=False  # 不共享 X 轴
)

x = np.linspace(-5, 5, 100)  # 共享 x 数据

# 第 1 个子图：正弦
fig.add_trace(go.Scatter(x=x, y=np.sin(x), mode='lines', name='sin'), row=1, col=1)
# 第 2 个子图：余弦
fig.add_trace(go.Scatter(x=x, y=np.cos(x), mode='lines', name='cos'), row=1, col=2)
# 第 3 个子图：二次函数
fig.add_trace(go.Scatter(x=x, y=x**2, mode='lines', name='x²'), row=2, col=1)
# 第 4 个子图：绝对值
fig.add_trace(go.Scatter(x=x, y=np.abs(x), mode='lines', name='|x|'), row=2, col=2)

fig.update_layout(title='四个函数子图对比', height=600, width=800)  # 全局标题与尺寸
fig.show()
# 交互行为：每个子图独立悬停/缩放；图例点击切换；整体布局为 2x2 网格

# 2. 共享 X 轴的子图（如股价与成交量）
import pandas as pd
dates = pd.date_range('2026-01-01', periods=30)
np.random.seed(42)
price = 100 + np.cumsum(np.random.randn(30) * 2)  # 模拟股价
volume = np.random.randint(1000, 5000, 30)  # 模拟成交量

fig = make_subplots(
    rows=2, cols=1,  # 2 行 1 列（上下排列）
    shared_xaxes=True,  # 共享 X 轴（日期）
    vertical_spacing=0.1,  # 子图间距
    row_heights=[0.7, 0.3]  # 上图占 70%，下图占 30%
)
fig.add_trace(go.Scatter(x=dates, y=price, name='股价'), row=1, col=1)  # 上图
fig.add_trace(go.Bar(x=dates, y=volume, name='成交量'), row=2, col=1)  # 下图
fig.update_layout(title='股价与成交量（共享 X 轴）')
fig.show()
# 交互行为：上下两图共享 X 轴，缩放上图时下图同步联动

# 3. 混合类型子图（折线 + 饼图）
fig = make_subplots(
    rows=1, cols=2,  # 1 行 2 列
    specs=[[{'type': 'xy'}, {'type': 'domain'}]],  # 左：xy 坐标；右：饼图域
    subplot_titles=('销量趋势', '占比')
)
fig.add_trace(go.Scatter(x=[1, 2, 3, 4], y=[10, 20, 15, 25], name='销量'), row=1, col=1)
fig.add_trace(go.Pie(values=[30, 40, 30], labels=['A', 'B', 'C'], name='占比'), row=1, col=2)
fig.show()
```

**预期输出**：3 组子图。第 1 组为 2x2 四函数对比；第 2 组为上下两图共享 X 轴的股价+成交量；第 3 组为左折线右饼图的混合布局。

### 4.4 ⚠️ 常见坑

- **坑 1：饼图放在默认 specs 中报错** — `make_subplots` 默认 `type='xy'`，饼图需 `type='domain'`，否则报 `Pie is not compatible with xy`。正确做法：用 `specs=[[{'type': 'domain'}]]` 显式指定。
- **坑 2：`add_trace` 的 row/col 越界** — rows=2, cols=2 时写 `row=3` 不报错但 Trace 消失。正确做法：row 从 1 开始，最大等于 `rows` 参数值。
- **坑 3：子图标题与坐标轴标题混淆** — `subplot_titles` 是每个子图上方的标题；坐标轴标题需 `fig.update_xaxes(title=..., row=r, col=c)` 单独设。正确做法：分开配置。
- **坑 4：共享轴后子图高度比例不合理** — 默认等高，但股价图应高于成交量图。正确做法：用 `row_heights=[0.7, 0.3]` 调整。

### 4.5 进阶说明

- `specs` 中用 `None` 占位可跳过格子，实现不等列布局
- `insets`：在子图内嵌入小图（如地图角落放柱状图）
- `fig.update_xaxes(title_text=..., row=r, col=c)`：单独更新某子图的坐标轴
- 多子图共享 hover：`fig.update_layout(hovermode='x unified')`

---

## 五、样式美化与主题模板

### 5.1 为什么需要它

默认图表已经能用，但汇报、演讲、出版场景对美观度有更高要求：统一配色、专业字体、无干扰背景、清晰标签。Plotly 通过 `template`（模板/主题）机制提供了一键切换全局样式的能力，同时支持精细控制颜色、字号、边距等细节。掌握样式美化能让你的图表从"能看"升级到"专业"。

### 5.2 怎么用

**内置模板**（通过 `fig.update_layout(template='模板名')` 或 `px.xxx(template='模板名')` 切换）：
- `plotly`：默认（深色背景、亮色网格）
- `plotly_white`：白色背景、灰色网格（学术/报告推荐）
- `plotly_dark`：深色主题（演示/夜间）
- `ggplot2`：仿 R 语言 ggplot 风格
- `seaborn`：仿 seaborn 风格
- `simple_white`：极简白
- `presentation`：演讲用（字号大）

**查看所有模板**：`import plotly.io as pio; print(pio.templates)`

**常用样式参数**：
- `title_font_size`：标题字号
- `font_family`：全局字体
- `colorway`：默认配色序列
- `margin`：边距（l/r/t/b = 左右上下）
- `xaxis_gridcolor / yaxis_gridcolor`：网格线颜色

### 5.3 试一试

```python
import plotly.express as px
import plotly.data as pdata
import plotly.io as pio

df = pdata.iris()  # 鸢尾花数据集

# 1. 对比不同模板
fig_default = px.scatter(df, x='sepal_length', y='petal_length', color='species',
                         title='默认模板 (plotly)')
fig_default.show()  # 深色背景

fig_white = px.scatter(df, x='sepal_length', y='petal_length', color='species',
                       title='白色模板 (plotly_white)',
                       template='plotly_white')  # 切换白色模板
fig_white.show()  # 白色背景、灰色网格，更清爽

fig_dark = px.scatter(df, x='sepal_length', y='petal_length', color='species',
                      title='深色模板 (plotly_dark)',
                      template='plotly_dark')  # 深色主题
fig_dark.show()  # 深色背景，适合夜间演示

# 2. 精细样式控制
fig = px.scatter(df, x='sepal_length', y='petal_length', color='species',
                 title='精细样式控制示例', template='plotly_white')
fig.update_layout(
    title_font_size=20,  # 标题字号
    title_x=0.5,  # 标题居中（0-1 比例）
    font_family='Arial',  # 全局字体
    font_size=12,  # 全局字号
    colorway=['#1f77b4', '#ff7f0e', '#2ca02c'],  # 自定义配色
    margin=dict(l=60, r=40, t=80, b=60),  # 边距
    legend=dict(title='品种', x=0.8, y=0.95),  # 图例标题与位置
    plot_bgcolor='white',  # 绘图区背景
    paper_bgcolor='#f9f9f9'  # 整个画布背景
)
fig.update_xaxes(title_text='花萼长度 (cm)', gridcolor='lightgray')  # X 轴
fig.update_yaxes(title_text='花瓣长度 (cm)', gridcolor='lightgray')  # Y 轴
fig.show()
# 交互行为同前，但视觉更专业

# 3. 全局默认模板（影响所有后续图表）
pio.templates.default = 'plotly_white'  # 设为全局默认
# 此后所有新图自动用白色模板，无需每次指定

# 4. 自定义模板（高级）
custom_template = pio.templates['plotly_white']  # 基于白色模板
custom_template.layout.title_font_size = 24  # 标题字号
custom_template.layout.font_family = 'Microsoft YaHei'  # 中文字体
pio.templates['my_template'] = custom_template  # 注册自定义模板
pio.templates.default = 'my_template'  # 设为默认
```

**预期输出**：4 组图表。前 3 张对比不同模板的视觉风格；第 4 张展示精细控制后的专业样式（标题居中、自定义配色、中文字体）。

### 5.4 ⚠️ 常见坑

- **坑 1：中文标题乱码或显示为方框** — Plotly 默认字体不支持中文。正确做法：`fig.update_layout(font_family='Microsoft YaHei')`（Windows）或 `'SimHei'` / `'PingFang SC'`（macOS）。
- **坑 2：`template` 参数覆盖了 `update_layout` 的部分设置** — 模板会预设部分样式，单次 `update_layout` 可能被模板覆盖。正确做法：先切模板，再做精细 `update_layout`；或自定义模板统一管理。
- **坑 3：colorway 不生效** — 可能是 Trace 已显式指定 `marker_color`。正确做法：删除 Trace 级别的颜色指定，让 `colorway` 全局生效。

### 5.5 进阶说明

- `pio.templates` 对象可访问所有内置模板
- 自定义模板可保存为 JSON 文件复用：`pio.to_json(template)`
- `colorscale`：连续颜色映射（如 `'Viridis'`、`'RdBu'`），用于热力图、散点图颜色映射
- `fig.update_coloraxes(colorscale='Viridis')`：统一颜色映射

---

## 六、3D 图表

### 6.1 为什么需要它

二维图表看三个变量的关系靠颜色映射，但有局限：当第三个变量是空间坐标，或数据本身就是三维分布时（如地理数据、分子结构、空间点云），2D 表达力不足。3D 散点图能直观展示三维点分布并支持旋转查看；3D 曲面图（Surface）能可视化二元函数 `z = f(x, y)`，在数学建模、机器学习损失函数可视化中常用。Plotly 的 3D 图表原生支持鼠标拖动旋转、滚轮缩放，比 Matplotlib 的 mplot3d 流畅得多。

### 6.2 怎么用

**3D 散点**：
```python
px.scatter_3d(df, x='col1', y='col2', z='col3', color='col4')
# 或
go.Scatter3d(x=..., y=..., z=..., mode='markers')
```

**3D 曲面**：
```python
go.Surface(x=x_grid, y=y_grid, z=z_grid)
# z 必须是二维数组，z[i,j] 对应 (x[i], y[j])
```

**3D 网格**：
```python
go.Mesh3d(x=..., y=..., z=...)  # 三角剖分网格
```

### 6.3 试一试

```python
import plotly.express as px
import plotly.graph_objects as go
import numpy as np

# 1. 3D 散点图：鸢尾花三个特征维度
import plotly.data as pdata
df = pdata.iris()
fig = px.scatter_3d(
    df,
    x='sepal_length',  # X 轴：花萼长度
    y='sepal_width',  # Y 轴：花萼宽度
    z='petal_length',  # Z 轴：花瓣长度
    color='species',  # 颜色：品种
    title='鸢尾花三维特征散点图'
)
fig.show()
# 交互行为：鼠标拖动旋转视角；滚轮缩放；悬停查看数值；点击图例切换

# 2. 3D 曲面图：z = sin(sqrt(x²+y²))
x = np.linspace(-5, 5, 50)  # x 网格
y = np.linspace(-5, 5, 50)  # y 网格
X, Y = np.meshgrid(x, y)  # 生成网格坐标
Z = np.sin(np.sqrt(X**2 + Y**2))  # 计算 z 值（二维数组）

fig = go.Figure(data=[go.Surface(
    x=x, y=y, z=Z,  # 曲面数据
    colorscale='Viridis',  # 颜色映射
    colorbar=dict(title='z 值')  # 颜色条标题
)])
fig.update_layout(
    title='z = sin(√(x²+y²)) 三维曲面',
    scene=dict(  # 3D 场景配置
        xaxis_title='x',
        yaxis_title='y',
        zaxis_title='z',
        camera=dict(eye=dict(x=1.5, y=1.5, z=1))  # 相机位置
    )
)
fig.show()
# 交互行为：拖动旋转曲面；滚轮缩放；颜色条对应 z 值

# 3. 3D 线图：螺旋线
t = np.linspace(0, 4*np.pi, 100)  # 参数 t
x = np.cos(t)  # x = cos(t)
y = np.sin(t)  # y = sin(t)
z = t  # z = t（螺旋上升）

fig = go.Figure(data=[go.Scatter3d(
    x=x, y=y, z=z,  # 螺旋线坐标
    mode='lines',  # 仅线
    line=dict(color='blue', width=4)  # 线样式
)])
fig.update_layout(title='三维螺旋线', scene=dict(xaxis_title='x', yaxis_title='y', zaxis_title='z'))
fig.show()
# 交互行为：拖动旋转螺旋线；滚轮缩放
```

**预期输出**：3 张 3D 交互图。第 1 张为鸢尾花三维散点，可旋转查看品种在三维空间的分离情况；第 2 张为正弦函数的三维曲面（类似水波纹），颜色映射 z 值；第 3 张为蓝色三维螺旋线。

### 6.4 ⚠️ 常见坑

- **坑 1：`go.Surface` 的 z 不是二维数组报错** — z 必须是 shape `(len(y), len(x))` 的二维数组。正确做法：用 `np.meshgrid` 生成网格，或确保 z 是 2D。
- **坑 2：3D 图旋转后坐标轴标签重叠** — 默认相机角度可能让标签互相遮挡。正确做法：`scene_camera_eye=dict(x=1.5, y=1.5, z=1)` 调整相机位置。
- **坑 3：3D 散点数据量太大卡顿** — 浏览器渲染 3D 点 >1 万会明显卡顿。正确做法：抽样降采样（`df.sample(1000)`），或用 `go.Scatter3d` 的 `marker_size` 调小点。
- **坑 4：`scene` 配置不生效** — 3D 图的坐标轴配置在 `scene` 字典里，不是 `xaxis/yaxis`。正确做法：`fig.update_layout(scene=dict(xaxis_title=...))`。

### 6.5 进阶说明

- `go.Mesh3d`：3D 三角网格，可视化分子、地形
- `go.Cone`：3D 箭头/向量场
- `go.Streamtube`：流管图，可视化流体
- `scene_bgcolor` / `scene_xaxis_showgrid`：3D 场景背景与网格

---

## 七、动画图表

### 7.1 为什么需要它

静态图只能展示某一时刻的数据切片，而很多数据有时间维度：人口随年份变化、股价随交易日波动、模型训练损失随 epoch 下降。动画图表（Animation）能让你"播放"数据演变过程，直观展示趋势变化，在汇报演示中极具表现力。Plotly Express 通过 `animation_frame` 和 `animation_group` 两个参数即可生成动画，无需手写帧循环。

### 7.2 怎么用

**核心参数**：
- `animation_frame='列名'`：按该列的每个值生成一帧（如按年份）
- `animation_group='列名'`：标识每个数据点，确保跨帧追踪同一对象（如按国家）
- `animation_group` 必须配合 `animation_frame` 使用，否则点会随机闪烁

**动画控制**：图表下方自动出现播放/暂停按钮和进度条

**调整动画速度**：
```python
fig.layout.updatemenus[0].buttons[0].args[1]['frame']['duration'] = 500  # 每帧 500ms
```

### 7.3 试一试

```python
import plotly.express as px
import plotly.data as pdata

# 1. 经典 Gapminder 动画：各国 GDP vs 预期寿命随年份演变
df = pdata.gapminder()  # 加载完整 Gapminder 数据（1952-2007，每 5 年一帧）

fig = px.scatter(
    df,
    x='gdpPercap',  # X 轴：人均 GDP
    y='lifeExp',  # Y 轴：预期寿命
    size='pop',  # 点大小：人口
    color='continent',  # 颜色：大洲
    hover_name='country',  # 悬停标题：国家
    animation_frame='year',  # 按年份生成帧
    animation_group='country',  # 按国家追踪（同一国家跨帧移动）
    range_x=[0, 60000],  # 固定 X 轴范围（避免缩放跳动）
    range_y=[20, 90],  # 固定 Y 轴范围
    log_x=True,  # X 轴对数刻度（GDP 跨度大）
    title='全球发展与健康演变（1952-2007）'
)
fig.show()
# 交互行为：点击播放按钮看各国随年份演变；拖动进度条跳转年份；
# 悬停看具体国家数据；点击大洲图例切换显示

# 2. 调整动画速度
fig.layout.updatemenus[0].buttons[0].args[1]['frame']['duration'] = 800  # 每帧 800ms
fig.layout.updatemenus[0].buttons[0].args[1]['transition']['duration'] = 300  # 过渡 300ms
fig.show()
# 动画播放更慢，过渡更平滑

# 3. 简单动画：折线图逐步绘制
import pandas as pd
import numpy as np
np.random.seed(42)
months = pd.date_range('2026-01-01', periods=12, freq='M')
sales = np.cumsum(np.random.randint(50, 150, 12))  # 累计销售额
df_sales = pd.DataFrame({'month': months, 'sales': sales, 'frame': range(1, 13)})

fig = px.line(
    df_sales,
    x='month', y='sales',
    animation_frame='frame',  # 按 frame 列（1-12）生成帧
    range_y=[0, max(sales) * 1.1],  # 固定 Y 轴
    title='2026 年累计销售额逐月增长'
)
fig.show()
# 交互行为：播放查看折线逐月延伸
```

**预期输出**：3 张动画图。第 1 张为 Gapminder 经典动画，播放可见各国从左下（低 GDP 低寿命）向右上（高 GDP 高寿命）演变；第 2 张为减速版本；第 3 张为折线逐月延伸动画。

### 7.4 ⚠️ 常见坑

- **坑 1：动画中点闪烁而非平滑移动** — 缺少 `animation_group`，Plotly 无法识别"同一个点跨帧"。正确做法：必须设 `animation_group='唯一标识列'`（如国家名、ID）。
- **坑 2：坐标轴范围每帧跳动导致视觉混乱** — 默认每帧自动缩放。正确做法：固定 `range_x` 和 `range_y`，让数据在固定坐标系中演变。
- **坑 3：帧数太多（>50）导致 HTML 体积爆炸** — 每帧都存一份数据，100 帧的 HTML 可能几十 MB。正确做法：减少帧数（如每 2 年一帧），或导出后用 `include_plotlyjs='cdn'` 减小体积。
- **坑 4：动画播放太快看不清** — 默认每帧 500ms，可能太快。正确做法：调整 `frame.duration` 到 800-1500ms。

### 7.5 进阶说明

- `fig.frames`：手动构建帧列表，实现复杂动画逻辑
- `animation_frame` 配合 `facet_row / facet_col`：分面动画
- 导出动画为 GIF/视频需借助 `kaleido` + 其他工具
- Dash 中可绑定 `slider` 控件手动控制帧

---

## 八、导出：HTML 交互文件与静态图

### 8.1 为什么需要它

图表做出来了，怎么分享给别人？对方没装 Python 环境怎么办？Plotly 的优势正在于此：默认导出为 HTML 文件，对方用任何浏览器打开即可获得完整交互体验，无需安装任何东西。同时，论文、报告、PDF 文档场景需要静态图片（PNG/SVG/PDF），Plotly 通过 `kaleido` 引擎支持静态导出。掌握两种导出方式，覆盖"交互分享"和"静态嵌入"两类需求。

### 8.2 怎么用

**安装静态导出引擎**：`pip install kaleido`

**HTML 导出**（交互）：
```python
fig.write_html('output.html')  # 默认内嵌完整 JS（约 3MB）
fig.write_html('output.html', include_plotlyjs='cdn')  # 用 CDN（约几十KB，需联网）
```

**静态图导出**：
```python
fig.write_image('output.png')  # PNG 位图
fig.write_image('output.svg')  # SVG 矢量图
fig.write_image('output.pdf')  # PDF
fig.write_image('output.png', width=800, height=600, scale=2)  # 高分辨率
```

**其他格式**：
- `fig.write_json('fig.json')`：保存 Figure 结构，可后续加载修改
- `fig.show('png')`：在 Jupyter 中显示为静态 PNG（避免大 HTML 卡顿）

### 8.3 试一试

```python
import plotly.express as px
import plotly.data as pdata

df = pdata.iris()
fig = px.scatter(df, x='sepal_length', y='petal_length', color='species',
                 title='鸢尾花散点图', template='plotly_white')

# 1. 导出为 HTML（交互式，推荐分享用）
fig.write_html('iris_scatter.html')  # 完整内嵌，约 3MB，离线可用
print('已导出 iris_scatter.html（完整内嵌版）')

fig.write_html('iris_scatter_cdn.html', include_plotlyjs='cdn')  # CDN 版，约 50KB
print('已导出 iris_scatter_cdn.html（CDN 版，需联网）')
# 对方用浏览器打开即可交互操作

# 2. 导出静态图片（需 kaleido）
try:
    fig.write_image('iris_scatter.png', width=800, height=600, scale=2)
    # scale=2 表示 2 倍像素密度，适合 Retina 屏
    print('已导出 iris_scatter.png（2x 分辨率）')

    fig.write_image('iris_scatter.svg')  # 矢量图，无限缩放无失真
    print('已导出 iris_scatter.svg（矢量图）')

    fig.write_image('iris_scatter.pdf')  # PDF，适合论文嵌入
    print('已导出 iris_scatter.pdf')
except Exception as e:
    print(f'静态导出失败，请安装 kaleido: pip install kaleido\n错误: {e}')

# 3. 导出 JSON（可程序化加载）
fig.write_json('iris_scatter.json')
print('已导出 iris_scatter.json（Figure 结构）')

# 从 JSON 加载
import plotly.io as pio
fig_loaded = pio.from_json(open('iris_scatter.json').read())
print(f'从 JSON 加载成功，Trace 数: {len(fig_loaded.data)}')  # 输出：3（三个品种）

# 4. 在 Jupyter 中控制显示方式
# fig.show('html')  # 在新标签页打开交互 HTML
# fig.show('png')   # 显示为静态 PNG（需 kaleido）
# fig.show('svg')   # 显示为 SVG
# fig.show()        # 默认（Jupyter 内联交互）

print('\n所有导出完成')
```

**预期输出**：
```
已导出 iris_scatter.html（完整内嵌版）
已导出 iris_scatter_cdn.html（CDN 版，需联网）
已导出 iris_scatter.png（2x 分辨率）
已导出 iris_scatter.svg（矢量图）
已导出 iris_scatter.pdf
已导出 iris_scatter.json（Figure 结构）
从 JSON 加载成功，Trace 数: 3

所有导出完成
```

生成文件：`iris_scatter.html`（约 3MB，浏览器打开可交互）、`iris_scatter.png`（800x600 @2x）、`iris_scatter.svg`、`iris_scatter.pdf`、`iris_scatter.json`。

### 8.4 ⚠️ 常见坑

- **坑 1：`write_image` 报错 `kaleido not installed`** — 静态导出必须装 kaleido。正确做法：`pip install kaleido`，注意 kaleido 是独立引擎，不是 Python 包的纯依赖。
- **坑 2：HTML 文件太大** — 默认内嵌完整 plotly.js（约 3MB）。正确做法：用 `include_plotlyjs='cdn'` 减到几十 KB（需联网加载 JS），或 `include_plotlyjs='directory'` 把 JS 单独存文件。
- **坑 3：PNG 中文乱码或字体缺失** — kaleido 渲染时可能找不到中文字体。正确做法：在 Figure 中显式指定 `font_family='Microsoft YaHei'`，且系统已安装该字体。
- **坑 4：SVG/PDF 导出后颜色偏差** — 部分透明度效果在矢量格式中渲染不一致。正确做法：关键场景用 PNG 验证，或减少透明度依赖。
- **坑 5：kaleido 版本与 plotly 不兼容** — 偶发问题。正确做法：保持 `plotly` 和 `kaleido` 都为较新版本，查看官方兼容矩阵。

### 8.5 进阶说明

- `fig.to_html(include_plotlyjs=False, full_html=False)`：生成可嵌入网页的 HTML 片段
- `pio.to_image(fig, format='webp')`：WebP 格式（更小体积）
- `kaleido` 也可通过命令行批量转换：`kaleido --chart-format=png`
- 批量导出：循环调用 `write_image`，注意 kaleido 首次启动较慢，建议预热

---

## 九、📖 知识扩展：实战场景与 Dash 仪表盘衔接

### 9.1 为什么需要它

前面学的都是"单图绘制"，但真实数据项目通常需要"多图联动 + 用户交互控制"——比如选择日期范围后所有图表自动更新、点击柱状图某根柱子下钻详情、上传文件自动生成报告。这就是仪表盘（Dashboard）场景。Plotly 本身只解决"画一张图"的问题，而 Dash 是基于 Plotly 的 Web 应用框架，让你用纯 Python 搭建带下拉框、滑块、按钮的交互式仪表盘，无需写 HTML/JS。理解 Plotly 与 Dash 的衔接关系，是从"画图"到"做数据应用"的关键认知。

### 9.2 怎么用

**Plotly 在 DataFrame 场景的应用模式**：
```python
import pandas as pd
import plotly.express as px

df = pd.read_csv('sales.csv')  # 读取数据
fig = px.bar(df.groupby('region')['sales'].sum().reset_index(),
             x='region', y='sales', title='各区域销售额')
fig.show()
```

**Dash 仪表盘最小结构**：
```python
from dash import Dash, dcc, html, Input, Output
import plotly.express as px

app = Dash(__name__)  # 创建 Dash 应用

app.layout = html.Div([
    dcc.Dropdown(options=[...], id='my-dropdown'),  # 下拉框
    dcc.Graph(id='my-graph')  # 图表占位
])

@app.callback(
    Output('my-graph', 'figure'),  # 输出：更新图表
    Input('my-dropdown', 'value')  # 输入：下拉框值
)
def update_graph(selected_value):
    fig = px.scatter(df[df['col'] == selected_value], ...)
    return fig  # 根据选择动态返回图表

app.run_server(debug=True)  # 启动服务，浏览器访问 http://127.0.0.1:8050
```

**核心概念**：
- `app.layout`：页面结构（HTML 组件 + Graph 组件）
- `@app.callback`：回调函数，绑定输入（如下拉框值）和输出（如图表 Figure）
- 当输入变化时，回调自动触发，重新计算 Figure 并更新图表

### 9.3 试一试

```python
# 本节为概念演示，需 pip install dash 运行完整版
# 这里演示 Plotly + DataFrame 的典型工作流，以及 Dash 的最小代码骨架

import pandas as pd
import plotly.express as px
import plotly.data as pdata

# 1. DataFrame 数据可视化典型工作流
df = pdata.tips()  # 内置餐厅小费数据集
# 列：total_bill, tip, sex, smoker, day, time, size

# 按天统计小费总额
daily_tips = df.groupby('day', as_index=False)['tip'].sum()  # 聚合
fig1 = px.bar(daily_tips, x='day', y='tip', title='各天小费总额', template='plotly_white')
fig1.show()
# 输出：柱状图，Sat（周六）最高

# 散点图：账单 vs 小费，按用餐时间着色，点大小映射人数
fig2 = px.scatter(df, x='total_bill', y='tip', color='time', size='size',
                  hover_name='day', title='账单金额与小费关系',
                  template='plotly_white', trendline='ols')
# trendline='ols' 自动添加线性回归拟合线
fig2.show()
# 输出：散点图带回归线，Dinner/Lunch 用颜色区分

# 2. Dash 仪表盘骨架（概念演示，不实际运行）
dash_code = '''
from dash import Dash, dcc, html, Input, Output
import plotly.express as px
import plotly.data as pdata

df = pdata.tips()
app = Dash(__name__)

app.layout = html.Div([
    html.H1('餐厅小费分析仪表盘'),  # 标题
    dcc.Dropdown(
        id='day-filter',
        options=[{'label': d, 'value': d} for d in df['day'].unique()],
        value=df['day'].unique()[0]  # 默认选第一个
    ),
    dcc.Graph(id='tip-scatter')  # 图表占位
])

@app.callback(
    Output('tip-scatter', 'figure'),
    Input('day-filter', 'value')
)
def update_graph(selected_day):
    filtered = df[df['day'] == selected_day]  # 按选中的天筛选
    fig = px.scatter(filtered, x='total_bill', y='tip',
                     title=f'{selected_day} 的账单与小费关系')
    return fig  # 动态返回图表

app.run_server(debug=True)  # 启动服务
'''
print('Dash 仪表盘代码骨架（需 pip install dash 运行）：')
print(dash_code)
print('\n启动后浏览器访问 http://127.0.0.1:8050')
print('交互行为：下拉框选择某天，散点图自动更新为该天数据')
```

**预期输出**：
- 2 张 Plotly 图：各天小费柱状图（Sat 最高）、账单 vs 小费散点图（带回归线）
- 打印 Dash 仪表盘代码骨架，说明如何用 Plotly Figure 作为回调返回值

### 9.4 ⚠️ 常见坑

- **坑 1：DataFrame 聚合后列名丢失** — `df.groupby('day')['tip'].sum()` 返回 Series，列名没了。正确做法：加 `as_index=False` 或 `.reset_index()` 保留为 DataFrame。
- **坑 2：Dash 回调输入输出 ID 不匹配** — `Output('wrong-id', 'figure')` 找不到组件报错。正确做法：ID 必须与 layout 中定义的一致，建议用 IDE 全局搜索校验。
- **坑 3：Dash 回调函数名随意但参数顺序固定** — 第一个参数对应第一个 Input，不能乱序。正确做法：按 Input 顺序定义参数，或用 `@app.callback(Output(...), [Input(...), State(...)])` 明确区分。
- **坑 4：Plotly 图表在 Dash 中不显示** — 可能是 `dcc.Graph` 的 `figure` 属性未赋值或回调未触发。正确做法：检查回调返回值是否为 Figure 对象，用 `debug=True` 查看错误日志。

### 9.5 进阶说明

- Dash Enterprise：企业级部署方案，支持鉴权、多应用管理
- Dash DataTable：交互式表格组件，支持排序、筛选、编辑
- Dash Pages：多页面应用支持
- dcc.Location / dcc.Link：实现多页面路由
- 替代方案：Streamlit（更简洁，适合快速原型）、Voila（Jupyter Notebook 转应用）

---

## ✅ 你已经学会了什么

- [ ] 我能说出 Plotly 相比 Matplotlib 的核心优势（交互、Web 友好、3D/动画），并能根据场景选型
- [ ] 我知道 Plotly 有两套 API：Express（高级）和 Graph Objects（底层），并理解它们的关系
- [ ] 我能用 `px.scatter / line / bar / histogram / pie` 一行出图，并配置 `color / size / hover_name`
- [ ] 我能用 `go.Figure / go.Scatter / go.Layout` 构建图表，并理解 Trace 和 Layout 的作用
- [ ] 我会用 `fig.update_layout` 和 `fig.update_traces` 链式更新样式
- [ ] 我能定制 hover 信息（`hover_data / hover_name / hovertemplate`）
- [ ] 我知道交互能力包括 hover / 缩放 / 平移 / 图例点击 / 框选 / 工具栏下载
- [ ] 我能用 `make_subplots` 创建子图，配置 `rows/cols/specs/shared_xaxes/row_heights`
- [ ] 我知道饼图子图必须用 `type='domain'`，3D 子图用 `type='scene'`
- [ ] 我能切换内置模板（`plotly_white / plotly_dark / ggplot2`），并设为全局默认
- [ ] 我会配置中文字体避免乱码（`font_family='Microsoft YaHei'`）
- [ ] 我能用 `px.scatter_3d` 和 `go.Surface` 创建 3D 图表，并知道 `scene` 配置坐标轴
- [ ] 我能用 `animation_frame` 和 `animation_group` 创建动画，并知道固定坐标轴范围
- [ ] 我会调整动画帧时长（`frame.duration`）和过渡时长
- [ ] 我能用 `fig.write_html` 导出交互式 HTML，知道 `include_plotlyjs='cdn'` 减小体积
- [ ] 我能用 `fig.write_image` 导出 PNG/SVG/PDF，并知道需安装 kaleido
- [ ] 我会用 `scale=2` 导出高分辨率 PNG，并知道 SVG 是矢量图
- [ ] 我理解 Plotly 与 Dash 的衔接关系：Dash 用 Plotly Figure 作为回调返回值
- [ ] 我知道 DataFrame 可视化的典型工作流：`df.groupby().reset_index()` → `px.xxx()`

---

## 📚 延伸阅读

- **想深入了解**：
  - Plotly 官方文档：搜索 "plotly python docs"
  - Plotly 图表画廊：搜索 "plotly figure gallery"（各类图表示例大全）
  - Dash 教程：搜索 "dash python tutorial"
- **进阶主题**：
  - Dash 仪表盘：下拉框、滑块、日期选择器、表格等交互组件
  - Plotly Resampler：大数据量（>10万点）降采样渲染
  - plotly.graph_objects 的 `frames`：手动构建动画帧
  - Plotly Maps：`px.scatter_geo / px.choropleth / go.Scattergeo` 地理可视化
  - Plotly Subplots 的 `insets`：图内嵌图
- **相关知识点**：
  - Matplotlib：静态科学绘图（见 python_matplotlib.md）
  - pandas：DataFrame 数据处理（Plotly 的主要数据源）
  - NumPy：生成示例数据（见 python_numpy.md）
  - Jupyter Notebook：交互式开发环境（Plotly 的主要展示场景）
- **实战方向**：
  - 数据分析报告：Plotly 交互图嵌入 Jupyter / HTML 报告
  - 商业仪表盘：Dash + Plotly 构建企业级数据看板
  - 机器学习可视化：训练曲线、特征重要性、降维结果（3D 散点）
  - 金融数据：K 线图（`go.Candlestick`）、技术指标交互分析
  - 地理数据可视化：`px.scatter_geo` 可视化全球数据分布
