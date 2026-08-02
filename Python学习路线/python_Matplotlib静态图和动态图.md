# Matplotlib 静态图与动态图（Matplotlib Static Plots & Animation）

> 📌 **适用版本**：Python 3.10+ / Matplotlib 3.7+（截至 2026 年主流稳定版）
> 📖 **前置要求**：掌握 Python 基础语法、列表与字典操作；建议先看 python_basic.md、python_numpy.md（绘图数据常来自 NumPy 数组）

---

## 〇、开篇：为什么数据可视化离不开 Matplotlib

设想一个真实场景：你刚做完一份销售数据分析，老板问你"上季度华东区销售额趋势怎么样，有没有异常"。你面前是一张 12000 行的 Excel 表，肉眼看数字根本看不出趋势；但只要画成一张折线图，下跌的那个月立刻一目了然——这就是可视化的力量：**让数据变成眼睛能直接理解的形状**。

Matplotlib（读作"mat-plot-lib"）是 Python 生态里历史最久、用得最广的绘图库，诞生于 2003 年，模仿 MATLAB 的绘图接口。几乎所有 Python 数据分析师都从它入门。它的定位是"静态、出版级质量的图表"，画出来的图能直接塞进论文、报告、PPT。

它有两个最常用的子模块：
- `pyplot`（简称 `plt`）：函数式接口，像画笔一样一步步画，初学者首选
- `Figure` / `Axes` 对象：面向对象接口，适合复杂布局和精细控制

本文件会带你从第一张折线图开始，画完 15 种常用静态图，再进阶到动态图（Animation），最后给一份与 Plotly 的横向选型指南。

---

## 一、第一张图：折线图 plot

### 1.1 为什么需要它

> 💡 **为什么需要折线图？**
> 当你想看一个量"随时间或顺序怎么变化"时，折线图是最直觉的选择。比如股票每天的收盘价、服务器每小时的 CPU 占用率、用户每月的活跃数——把点连成线，趋势、波动、突变一眼可见。

### 1.2 怎么用

最小用法只有三步：导入 `matplotlib.pyplot`、调用 `plt.plot(x, y)` 画线、调用 `plt.show()` 弹出窗口显示。先跑通这最简单的一版，再逐步加标题、坐标轴标签、颜色等修饰。

### 1.3 试一试

```python
# 画一周气温变化的最小例子
import matplotlib.pyplot as plt        # 导入绘图模块，约定俗成缩写为 plt

days = ['周一','周二','周三','周四','周五','周六','周日']   # x 轴数据：星期
temps = [22, 25, 28, 27, 24, 26, 30]   # y 轴数据：最高气温（摄氏度）

plt.plot(days, temps)                  # 画折线，第一个参数是 x，第二个是 y
plt.title('一周最高气温变化')           # 图表标题
plt.xlabel('星期')                     # x 轴标签
plt.ylabel('气温 (℃)')                 # y 轴标签
plt.show()                             # 弹窗显示图表（在脚本中必须调用，否则不显示）
```

**预期输出**：弹出一个窗口，显示一条折线连接 7 个点，标题"一周最高气温变化"，横轴周一到周日，纵轴气温值。

如果是在 Jupyter Notebook 里，`plt.show()` 可以省略，图表会直接嵌在单元格下方输出。但在 `.py` 脚本中，`plt.show()` 是必须的，它会阻塞当前进程直到你关掉图窗口。

### 1.4 ⚠️ 常见坑

**坑1：中文显示成方框□□□**
- 原因：Matplotlib 默认字体不支持中文
- 正确做法：在画图前设置中文字体，Windows 用 `SimHei`，Mac 用 `Arial Unicode MS`
```python
plt.rcParams['font.sans-serif'] = ['SimHei']   # 设置中文字体为黑体
plt.rcParams['axes.unicode_minus'] = False     # 解决负号'-'显示成方块的问题
```

**坑2：plt.show() 不调用，图一闪而过或根本不显示**
- 原因：`plt.plot()` 只是往"当前画布"添加图层，要 `plt.show()` 才会渲染并阻塞
- 正确做法：脚本末尾务必 `plt.show()`；交互环境（Jupyter）可省略

**坑3：多条线看不出谁是谁**
- 原因：没加图例
- 正确做法：每次 plot 时传 `label=` 参数，最后调 `plt.legend()`
```python
plt.plot(days, temps, label='实际气温')
plt.plot(days, [t+2 for t in temps], label='体感气温')
plt.legend()   # 显示图例
```

### 1.5 进阶说明

`plt.plot` 的第三个参数是"格式字符串"，用一两个字符同时指定颜色、线型、标记。比如 `'r--o'` 表示红色（r）虚线（--）圆点标记（o）。这是模仿 MATLAB 的简写，熟练后能少敲很多字。完整样式也可用命名参数：`color='red'`、`linestyle='--'`、`marker='o'`、`linewidth=2`。

---

## 二、15 张常用图表类型

### 2.1 为什么需要它

> 💡 **为什么需要这么多图表类型？**
> 不同形状的数据适合不同的图。用饼图看"占比"、用柱状图比"大小"、用散点图找"相关性"、用直方图看"分布"——选错图类型，再准的数据也讲不出故事。下面把日常分析 90% 场景的 15 种图一次讲透。

### 2.2 怎么用

所有图表函数都在 `plt` 命名空间下，函数名就是图类型英文名。规律是：`plt.图类型(x, y, ...)`。先看每种图"解决什么问题、最小代码长啥样"，再按需组合。下面按"对比类、分布类、占比类、关系类、结构类"五组来讲。

### 2.3 试一试

#### 对比类：比大小

**① 柱状图 bar** —— 比较离散类别数值大小
```python
import matplotlib.pyplot as plt
plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False

products = ['手机','电脑','平板','耳机']           # 类别
sales = [150, 80, 60, 120]                        # 销量（万台）
plt.bar(products, sales, color=['#4C72B0','#55A868','#C44E52','#8172B3'])  # 柱状图，指定每根柱子颜色
plt.title('各产品线季度销量')
plt.ylabel('销量（万台）')
plt.show()
```
**预期输出**：4 根彩色柱子，高度对应销量，最高是"手机"那根。

**② 横向柱状图 barh** —— 类别名很长时用横向，避免文字重叠
```python
plt.barh(products, sales)   # 把 bar 换成 barh 即可，坐标轴自动互换
plt.title('各产品线季度销量')
plt.show()
```

**③ 分组柱状图** —— 同一类别下比多组数据
```python
import numpy as np
x = np.arange(len(products))           # 类别位置
width = 0.35                           # 每根柱子宽度
q1 = [150, 80, 60, 120]
q2 = [180, 70, 75, 110]
plt.bar(x - width/2, q1, width, label='Q1')   # Q1 柱子往左挪半个宽度
plt.bar(x + width/2, q2, width, label='Q2')   # Q2 柱子往右挪半个宽度
plt.xticks(x, products)                       # 把 x 轴刻度换成产品名
plt.legend()
plt.title('Q1 vs Q2 销量对比')
plt.show()
```

#### 分布类：看数据怎么散布

**④ 直方图 hist** —— 看连续数据落在各区间的频次（比如成绩分布）
```python
import numpy as np
scores = np.random.normal(75, 10, 200)   # 模拟 200 个学生成绩，均值75标准差10
plt.hist(scores, bins=20, color='skyblue', edgecolor='black')  # bins=分箱数，edgecolor=边框色
plt.title('学生成绩分布')
plt.xlabel('分数')
plt.ylabel('人数')
plt.show()
```
**预期输出**：中间高两边低的钟形（正态分布）柱子。

**⑤ 箱线图 boxplot** —— 一眼看出中位数、四分位数、异常值
```python
class_a = np.random.normal(70, 8, 50)
class_b = np.random.normal(75, 12, 50)
plt.boxplot([class_a, class_b], labels=['A班','B班'])  # 一次画多个箱体
plt.title('两班成绩分布对比')
plt.ylabel('分数')
plt.show()
```
**预期输出**：两个箱子，箱子中间的横线是中位数，上下边是四分位数，箱子外的"胡须"是正常范围，单独的点是异常值。

**⑥ 小提琴图 violinplot** —— 箱线图+密度图，既看统计量又看分布形状
```python
plt.violinplot([class_a, class_b], showmeans=True)
plt.xticks([1,2], ['A班','B班'])
plt.title('成绩分布（小提琴图）')
plt.show()
```
**预期输出**：两个像小提琴轮廓的对称形状，越宽表示该分数段人越多。

#### 占比类：看部分占整体

**⑦ 饼图 pie** —— 看各类别占百分比
```python
sizes = [150, 80, 60, 120]
plt.pie(sizes, labels=products, autopct='%1.1f%%', startangle=90)  # autopct=显示百分比格式，startangle=起始角度
plt.title('产品线销量占比')
plt.axis('equal')   # 让饼图是正圆而不是椭圆
plt.show()
```
**预期输出**：一个圆被分成 4 块扇形，每块标产品名和百分比。

#### 关系类：找两个变量的关联

**⑧ 散点图 scatter** —— 看两个变量有没有相关性
```python
import numpy as np
study_hours = np.random.uniform(1, 10, 50)          # 学习时长（小时）
scores = study_hours * 8 + np.random.normal(0, 5, 50)  # 分数与时长正相关，加噪声
plt.scatter(study_hours, scores, alpha=0.7, color='green')  # alpha=透明度（0~1），点重叠时能看出密度
plt.title('学习时长与成绩关系')
plt.xlabel('学习时长（小时）')
plt.ylabel('成绩')
plt.show()
```
**预期输出**：一群从左下到右上散布的点，说明正相关。

**⑨ 气泡图 scatter** —— 散点图加第三维（点大小代表另一变量）
```python
sizes = np.random.uniform(20, 200, 30)   # 第三个变量，控制点大小
plt.scatter(np.random.rand(30), np.random.rand(30), s=sizes, alpha=0.5)  # s=点面积
plt.title('气泡图（点大小=第三维）')
plt.show()
```

#### 结构类：看多维/结构数据

**⑩ 热力图 imshow** —— 用颜色深浅表示矩阵数值，常用于相关系数矩阵
```python
import numpy as np
data = np.random.rand(5, 5)            # 5x5 矩阵
plt.imshow(data, cmap='YlOrRd')        # cmap=配色方案，YlOrRd=黄橙红
plt.colorbar()                         # 显示颜色条
plt.title('5x5 矩阵热力图')
plt.show()
```
**预期输出**：5x5 的彩色方格，数值越大颜色越红，右侧有颜色条对照。

**⑪ 等高线图 contour** —— 表示三维地形/概率密度
```python
x = np.linspace(-3, 3, 100)
y = np.linspace(-3, 3, 100)
X, Y = np.meshgrid(x, y)               # 生成网格坐标
Z = np.sin(X) * np.cos(Y)              # 计算每个网格点的Z值
plt.contour(X, Y, Z, 20, cmap='RdBu')  # 20=等高线数量
plt.colorbar()
plt.title('等高线图')
plt.show()
```

**⑫ 面积图 stackplot** —— 看各部分堆叠的总量变化
```python
months = range(1, 13)
product_a = [10,12,15,14,16,18,20,19,17,15,13,11]
product_b = [5,6,8,9,11,12,13,14,12,10,8,6]
plt.stackplot(months, product_a, product_b, labels=['产品A','产品B'], alpha=0.7)
plt.legend(loc='upper left')
plt.title('各产品月度销量堆叠')
plt.xlabel('月份')
plt.show()
```

**⑬ 极坐标图 polar** —— 用角度+半径表示数据（如雷达方向图）
```python
theta = np.linspace(0, 2*np.pi, 100)   # 角度 0~2π
r = np.cos(4*theta)                    # 半径随角度变化，画花瓣
plt.polar(theta, r)                    # polar=极坐标系
plt.title('极坐标花瓣图')
plt.show()
```

**⑭ 雷达图** —— 多维打分对比（用极坐标实现）
```python
labels = ['速度','力量','技巧','耐力','智力']   # 5 个维度
stats_a = [8, 7, 9, 6, 8]                      # A 选手各项得分
stats_b = [6, 9, 7, 8, 7]
angles = np.linspace(0, 2*np.pi, len(labels), endpoint=False).tolist()  # 计算每个维度角度
stats_a += stats_a[:1]                         # 闭合：首尾相连
stats_b += stats_b[:1]
angles += angles[:1]
ax = plt.subplot(111, polar=True)
ax.plot(angles, stats_a, label='选手A')
ax.fill(angles, stats_a, alpha=0.2)            # 填充
ax.plot(angles, stats_b, label='选手B')
ax.fill(angles, stats_b, alpha=0.2)
ax.set_xticks(angles[:-1])
ax.set_xticklabels(labels)
plt.legend()
plt.title('选手能力雷达图')
plt.show()
```

**⑮ 3D 图** —— 三维散点/曲面
```python
ax = plt.subplot(111, projection='3d')         # 创建 3D 坐标系
x = np.random.rand(50)
y = np.random.rand(50)
z = np.random.rand(50)
ax.scatter(x, y, z, c=z, cmap='viridis')       # c=颜色随z变化
ax.set_xlabel('X'); ax.set_ylabel('Y'); ax.set_zlabel('Z')
plt.title('3D 散点图')
plt.show()
```
**预期输出**：一个可拖拽旋转的三维空间，散布着彩色点。

### 2.4 ⚠️ 常见坑

**坑1：饼图类别太多（>7个）变成"披萨碎渣"**
- 原因：饼图适合 2~5 类，类别多了每块太窄看不清
- 正确做法：超过 7 类改用横向柱状图，或把小占比合并为"其他"

**坑2：直方图 bins 设太大或太小看不出分布**
- 原因：bins 太少数据被压扁，太多全是毛刺
- 正确做法：经验值取 `bins=数据量的平方根`，或用 `'auto'` 让算法自动选
```python
plt.hist(scores, bins='auto')
```

**坑3：散点图点太多糊成一团（overplotting）**
- 原因：几千个点叠在一起看不出密度
- 正确做法：调小 `alpha`（如 0.1~0.3）让重叠区颜色加深，或改用 `plt.hexbin` 蜂窝图

---

## 三、子图与布局 subplot

### 3.1 为什么需要它

> 💡 **为什么需要子图？**
> 做数据分析报告时，老板想"一屏看全：销售额趋势图 + 地区占比饼图 + TOP10 产品柱状图"。如果画成 3 张独立图片，翻来翻去没法对照；画在同一张画布上分区域排开，对比关系立刻清晰。这就是子图（subplot）的作用——在一张 Figure 里切出多个小坐标系。

### 3.2 怎么用

两种写法：
- 简单场景用 `plt.subplot(行数, 列数, 第几个)`，指定"把画布分成几行几列，当前画第几格"
- 复杂布局用 `plt.subplots(行数, 列数)` 一次性拿到所有子图坐标轴，返回 `(figure, axes二维数组)`

### 3.3 试一试

```python
import matplotlib.pyplot as plt
import numpy as np
plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False

# 一次性创建 2行2列 共4个子图
fig, axes = plt.subplots(2, 2, figsize=(10, 8))   # figsize=整张画布宽高（英寸）

x = np.linspace(0, 10, 100)

axes[0,0].plot(x, np.sin(x))                       # 左上：正弦
axes[0,0].set_title('正弦曲线')

axes[0,1].plot(x, np.cos(x), color='orange')       # 右上：余弦
axes[0,1].set_title('余弦曲线')

axes[1,0].scatter(x, np.random.rand(100), color='green', s=10)  # 左下：散点
axes[1,0].set_title('随机散点')

axes[1,1].hist(np.random.normal(0,1,200), bins=20, color='purple')  # 右下：直方图
axes[1,1].set_title('正态分布')

plt.tight_layout()   # 自动调整子图间距，防止标题/标签重叠
plt.show()
```

**预期输出**：一张大图里 2×2 排列 4 个小图，每个有独立标题，间距均匀不重叠。

### 3.4 ⚠️ 常见坑

**坑1：子图标题/坐标轴标签互相挤压重叠**
- 原因：默认间距没考虑标签长度
- 正确做法：末尾加 `plt.tight_layout()` 或 `plt.subplots_adjust(hspace=0.4, wspace=0.3)` 手动调间距

**坑2：用 plt.subplot 时搞错"第几个"的编号**
- 原因：编号从 1 开始（不是 0），按行优先排列，容易和 0 起始的索引混淆
- 正确做法：优先用 `plt.subplots()` 返回 axes 数组的写法，用 `[i,j]` 索引直观不易错

### 3.5 进阶说明

不规则布局（比如第一行整行一个图、第二行两个图）用 `gridspec` 模块，或 `subplot2grid`。例如：
```python
ax1 = plt.subplot2grid((3,3), (0,0), colspan=3)   # 第一行横跨3列
ax2 = plt.subplot2grid((3,3), (1,0), colspan=2)   # 第二行占2列
ax3 = plt.subplot2grid((3,3), (1,2), rowspan=2)   # 右侧跨2行
```

---

## 四、样式美化

### 4.1 为什么需要它

> 💡 **为什么需要美化？**
> 默认蓝线图能传达信息，但放进汇报材料里显得"业余"。同一份数据，配上协调的配色、清晰的网格、合适的字体，专业度立刻提升一个档次。尤其做给非技术读者看的图表，可读性比"信息密度"更重要。

### 4.2 怎么用

三个层次：①用内置样式表一键换肤（最省事）；②单独设颜色/字体/线宽；③改全局配置 `plt.rcParams` 让所有图统一风格。

### 4.3 试一试

```python
import matplotlib.pyplot as plt
import numpy as np

# 层次1：一键换肤，可选 'seaborn-v0_8','ggplot','bmh','dark_background' 等
plt.style.use('seaborn-v0_8-whitegrid')   # 用 seaborn 风格+白底网格

x = np.linspace(0, 10, 100)

# 层次2：单独设样式
plt.plot(x, np.sin(x), color='#E63946', linewidth=2.5, linestyle='--', label='sin')
plt.plot(x, np.cos(x), color='#2A9D8F', linewidth=2.5, marker='o', markersize=3, label='cos')

plt.title('美化后的曲线图', fontsize=16, fontweight='bold')   # 标题字号加粗
plt.xlabel('x', fontsize=12)
plt.ylabel('y', fontsize=12)
plt.legend(fontsize=11, frameon=True, shadow=True)            # 图例加阴影
plt.grid(True, alpha=0.3)                                      # 浅色网格
plt.show()

# 层次3：查看所有可用样式
print(plt.style.available)   # 打印所有内置样式名，挑一个喜欢的
```

**预期输出**：带浅灰网格的白底图，红色虚线正弦曲线和绿色圆点余弦曲线，标题加粗字号大，图例带阴影。

### 4.4 ⚠️ 常见坑

**坑1：颜色选了"红配绿"，色盲读者完全分不清**
- 原因：约 8% 男性是红绿色盲
- 正确做法：用色盲友好配色（如 `viridis`、`tab10`），或除颜色外加线型/标记区分

**坑2：`plt.style.use` 设了一次后，后续所有图都变了风格想不回去**
- 原因：样式是全局生效的
- 正确做法：用上下文管理器临时生效
```python
with plt.style.context('dark_background'):
    plt.plot(x, np.sin(x))
    plt.show()
# 出了 with 块自动恢复原样式
```

---

## 五、动态图 FuncAnimation

### 5.1 为什么需要它

> 💡 **为什么需要动态图？**
> 静态图看的是"某一刻"，动态图看的是"过程"。比如：实时监控服务器 CPU 曲线不断滚动更新、训练神经网络时损失值逐 epoch 下降的过程、模拟传染病在人群中的传播扩散——这些"随时间演变"的故事，只有动起来才讲得清楚。一张 GIF 动图塞进汇报，比 10 张静态截图更有说服力。

### 5.2 怎么用

Matplotlib 做动画的核心是 `FuncAnimation`（函数式动画）。思路三步：
1. 先画一帧静态图，拿到"画笔对象"（比如那条线 `line,`）
2. 定义一个 `update(frame)` 函数，根据帧号更新画笔的数据
3. 把画布、update 函数、帧数传给 `FuncAnimation`，它会循环调用 update 生成每一帧

关键：`FuncAnimation` 不是"录屏"，而是"每一帧重新画"，所以 update 里要返回被修改的画笔对象列表（用 `blit=True` 加速时必须返回）。

### 5.3 试一试

**示例1：正弦波相位滚动（最经典入门动画）**
```python
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
import numpy as np

fig, ax = plt.subplots()
x = np.linspace(0, 2*np.pi, 200)
line, = ax.plot(x, np.sin(x), color='blue')   # 画第一帧，注意 line 后面的逗号（解包单个元素）
ax.set_ylim(-1.2, 1.2)                         # 固定 y 轴范围，否则会随数据跳动
ax.set_title('正弦波相位滚动')

def update(frame):
    # frame 是当前帧号（0,1,2,...），FuncAnimation 每帧自动传入
    line.set_ydata(np.sin(x + frame * 0.1))    # 只更新 y 数据，相位随帧偏移
    return line,                                # 返回被改动的画笔对象（blit 模式必须）

# 创建动画：fig=画布, func=更新函数, frames=总帧数, interval=帧间隔(毫秒), blit=是否只重绘变化部分
ani = FuncAnimation(fig, update, frames=100, interval=50, blit=True)

plt.show()
# 预期输出：窗口里一条蓝色正弦波不断向左滚动，持续循环
```

**示例2：保存为 GIF（汇报常用）**
```python
# 保存动画需要先装 pillow：pip install pillow
ani.save('sine_wave.gif', writer='pillow', fps=20)   # fps=每秒帧数
# 预期：当前目录生成 sine_wave.gif 动图文件
```

**示例3：实时滚动监控（模拟服务器 CPU）**
```python
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
import numpy as np
from collections import deque

plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False

fig, ax = plt.subplots()
ax.set_title('实时 CPU 监控')
ax.set_ylim(0, 100)
ax.set_xlabel('时间（最近100帧）')
ax.set_ylabel('CPU 占用率 (%)')

data = deque(maxlen=100)             # 只保留最近 100 个点，自动滚动
line, = ax.plot([], [], color='red')

def update(frame):
    data.append(np.random.uniform(20, 80))              # 模拟新采样的 CPU 值
    line.set_data(range(len(data)), list(data))         # 更新 x 和 y
    ax.set_xlim(0, len(data))                           # x 轴跟着扩展
    return line,

ani = FuncAnimation(fig, update, interval=200, blit=True)   # 每 200ms 刷新一次
plt.show()
# 预期输出：红色曲线像心电监护仪一样从左到右不断滚动更新
```

### 5.4 ⚠️ 常见坑

**坑1：动画一闪而过、窗口立刻关闭**
- 原因：`FuncAnimation` 返回的对象 `ani` 被垃圾回收了，动画随之停止
- 正确做法：把 `ani` 存到变量并保持引用（别让变量离开作用域），脚本里配合 `plt.show()` 阻塞

**坑2：blit=True 时图不更新或报错**
- 原因：blit 模式要求 update 返回所有"变化的画笔对象"，漏了或返回了固定对象（如标题）
- 正确做法：update 末尾 `return line,` 返回元组；若要更新标题等，用 `ax.set_title()` 后把 `ax` 也返回，或干脆 `blit=False`（慢但稳）

**坑3：保存 GIF 报错 "no writer"**
- 原因：缺依赖
- 正确做法：`pip install pillow`（存 GIF）或 `pip install ffmpeg`（存 MP4）

### 5.5 进阶说明

`FuncAnimation` 适合"每帧重新算数据"的场景。如果是"已经有一堆图、逐帧切换"，用 `ArtistAnimation` 更方便——把每帧的画笔对象列表收集起来传给它即可。动画的性能瓶颈通常是 `set_data` 后的重绘，`blit=True` 只重绘变化区域能快 5~10 倍，数据量大时务必开启。

---

## 六、横向对比：Matplotlib vs Plotly 选型指南

学完 Matplotlib，初学者最常问："既然还有个 Plotly，我该用哪个？"下面给一份实战选型指南（Plotly 的详细用法见同目录 `python_plotly.md`）。

| 维度 | Matplotlib | Plotly |
|------|-----------|--------|
| 图表类型 | 静态为主，动画靠 FuncAnimation | 原生交互式，支持 3D/动画 |
| 交互性 | 无（静态图，需鼠标事件手写） | 内置悬浮提示、缩放、拖拽、图例点击 |
| 输出格式 | PNG/PDF/SVG（静态）+ GIF/MP4（动画） | HTML（网页可交互）+ PNG/静态 |
| 学习曲线 | API 较底层，控制精细但代码长 | 一行 plotly.express 出图，高级用法也简单 |
| 美观度（默认） | 朴素，需手动美化 | 默认就很现代漂亮 |
| 性能（大数据量） | 散点 10万点流畅 | 10万点会卡，需用 WebGL 或降采样 |
| 生态集成 | Jupyter/报告/论文/PPT 通用 | 适合网页、仪表盘（Dash）|
| 中文支持 | 需手动设字体 | 部分场景需配置 |
| 典型场景 | 论文配图、PDF报告、批量出图 | 交互式仪表盘、网页展示、探索性分析 |

**选型口诀**：
- **要打印/塞论文/批量生成静态图** → Matplotlib
- **要放网页/可交互/给非技术人看** → Plotly
- **要实时滚动监控动画** → Matplotlib FuncAnimation（够用且轻）
- **要拖拽缩放探索数据** → Plotly

两者不是互斥关系：日常分析里 `plotly.express` 快速探索 → 定稿后用 Matplotlib 精修成出版级静态图，是常见组合拳。

---

## ✅ 你已经学会了什么

- [ ] 理解 Matplotlib 的两种接口（pyplot 函数式 / Figure-Axes 面向对象）
- [ ] 能画第一张折线图并加标题、坐标轴标签、图例
- [ ] 解决中文显示方框的问题（设置 `font.sans-serif`）
- [ ] 掌握 15 种常用图表：柱状图/横向柱状图/分组柱状图、直方图/箱线图/小提琴图、饼图、散点图/气泡图、热力图/等高线图/面积图/极坐标图/雷达图/3D图
- [ ] 会用 `subplots` 画多子图布局并 `tight_layout` 防重叠
- [ ] 会用样式表 `plt.style.use` 一键美化，并避开红绿色盲坑
- [ ] 理解 FuncAnimation 三步法：画第一帧 → 定义 update → 创建动画
- [ ] 能把动画保存成 GIF
- [ ] 知道 Matplotlib 与 Plotly 的差异，能根据场景选型

## 📚 延伸阅读

- **Seaborn**：基于 Matplotlib 的统计图封装，一行画出漂亮的统计图，关键词 `seaborn distplot / pairplot`
- **Plotly / Plotly Express**：交互式图表，见 `python_plotly.md`
- **Bokeh**：另一个交互式库，擅长流式大数据可视化
- **数据降采样**：大数据量绘图性能优化，关键词 `plt.hexbin / datashader`
- **嵌入 GUI**：把 Matplotlib 嵌入 PyQt/Tkinter，关键词 `FigureCanvasQTAgg`
- **动画进阶**：`ArtistAnimation`、动画性能优化 `blit`
