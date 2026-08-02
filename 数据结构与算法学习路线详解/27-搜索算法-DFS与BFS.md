# 搜索算法——DFS 与 BFS（Depth-First Search & Breadth-First Search）

> 📌 **适用版本**：Python 3.10+
> 📖 **前置要求**：图基础（见 13-图基础.md）、栈（见 05-栈.md）、递归（见 23-递归与分治.md）、回溯（见 25-回溯与枚举.md）

---

## 1. 深度优先搜索（DFS / Depth-First Search）

### 1.1 「为什么需要它」

> 💡 **为什么需要深度优先搜索（DFS）？**

想象你在探索一个地下迷宫。你从入口出发，遇到岔路时选择一条路一直走到尽头（死胡同或出口），如果走不通就退回到上一个岔路口，换另一条路继续走。这就是 DFS 的直觉——**一条路走到黑，不行再回头**。

DFS 在计算机科学中的应用极为广泛：（1）文件系统中搜索某个文件时，操作系统从根目录出发，深入每个子目录，这就是 DFS 的体现；（2）编译器解析代码时，用 DFS 构建抽象语法树（AST）的遍历；（3）社交网络中寻找两个人之间的"共同好友链"，可以用 DFS 探索图的连通关系；（4）游戏 AI 中评估棋局的全部走法（如国际象棋的 MinMax 算法），本质是对博弈树做 DFS。

与 BFS 相比，DFS 的优势在于内存开销更低——只需存储当前路径上的节点，而非一整层的节点。当搜索树很深但解可能在深处时，DFS 往往更高效。

### 1.2 「怎么用」

DFS 的核心操作只有两个字：**深入** + **回溯**。实现方式有两种：递归（最自然）和迭代（显式栈）。

**（1）递归实现（最常用）**

递归实现 DFS 就像让函数"自己走迷宫"——每到一个新节点，先标记为已访问，然后对其每个未访问的邻居递归调用自己。当所有邻居都被访问过后，函数自动返回，实现"回溯"。

**DFS 递归模板（适用于图/树）：**
```
def dfs(node):
    标记 node 为已访问
    对 node 的每个邻居 neighbor:
        如果 neighbor 未被访问:
            dfs(neighbor)
```

**（2）迭代实现（显式栈）**

递归本质是语言帮你维护了一个调用栈。当递归深度过大导致栈溢出（Python 默认递归深度限制约 1000），就需要手动用栈来模拟：

```
def dfs_iterative(start):
    stack = [start]
    while stack:
        node = stack.pop()        # 弹出栈顶
        如果 node 未访问:
            标记 node 为已访问
            对 node 的每个邻居 neighbor:
                如果 neighbor 未被访问:
                    stack.append(neighbor)
```

**关键区别：** 递归版实际上是系统自动维护调用栈，不需要显式判断 `visited`（通过递归的层级自然保证不会重复访问同一路径）；迭代版必须显式维护 `visited` 集合，并在入栈时或出栈时做去重判断。

**（3）DFS 的三种遍历序（以二叉树为例）**

在树的场景下，DFS 根据"处理节点"相对于"遍历子树"的顺序分为三种：

| 遍历方式 | 顺序 | 口诀 |
|---------|------|------|
| 前序遍历（Pre-order） | 根 → 左 → 右 | 一见到就处理 |
| 中序遍历（In-order） | 左 → 根 → 右 | 从左回来再处理（二叉搜索树得有序序列）|
| 后序遍历（Post-order） | 左 → 右 → 根 | 处理完左和右再处理自己 |

图的 DFS 一般没有这三种区分，因为图的节点之间没有"左/右"的概念。

### 1.3 「试一试」

**示例 1：递归 DFS 遍历图——找出所有从起点可达的节点**

```python
def dfs_recursive(graph, node, visited=None):
    """递归 DFS 遍历图，返回访问过的所有节点"""
    if visited is None:
        visited = set()              # 用集合记录已访问节点
    visited.add(node)                # 标记当前节点为已访问
    
    for neighbor in graph.get(node, []):  # 遍历所有邻居
        if neighbor not in visited:       # 跳过已访问的邻居
            dfs_recursive(graph, neighbor, visited)
    
    return visited

# 构建一个示例图（邻接表）
#    0 —— 1 —— 3
#    |    |
#    2 —— 4
graph = {
    0: [1, 2],
    1: [0, 3, 4],
    2: [0, 4],
    3: [1],
    4: [1, 2]
}

result = dfs_recursive(graph, 0)
print(f"从节点 0 出发可达的节点：{sorted(result)}")
```

**预期输出：**
```
从节点 0 出发可达的节点：[0, 1, 2, 3, 4]
```

**示例 2：迭代 DFS（用显式栈）**

```python
def dfs_iterative(graph, start):
    """迭代 DFS（栈），返回访问顺序"""
    visited = set()                    # 记录已访问节点
    stack = [start]                   # 显式栈，从起点开始
    order = []                        # 记录访问顺序
    
    while stack:
        node = stack.pop()            # 弹出栈顶节点
        if node not in visited:
            visited.add(node)          # 标记为已访问
            order.append(node)         # 记录访问顺序
            # 将邻居入栈（反向入栈可保持与递归相同的顺序）
            for neighbor in reversed(graph.get(node, [])):
                if neighbor not in visited:
                    stack.append(neighbor)
    
    return order

print(f"迭代 DFS 访问顺序：{dfs_iterative(graph, 0)}")
```

**预期输出（注：DFS 不保证唯一顺序，取决于邻居遍历顺序）：**
```
迭代 DFS 访问顺序：[0, 1, 3, 4, 2]
```

**示例 3：二叉树的三种 DFS 遍历**

```python
class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val = val        # 节点值
        self.left = left      # 左子节点
        self.right = right    # 右子节点

#       1
#      / \
#     2   3
#    / \
#   4   5
root = TreeNode(1,
    TreeNode(2, TreeNode(4), TreeNode(5)),
    TreeNode(3)
)

def preorder(node, result=None):
    """前序遍历：根 → 左 → 右"""
    if result is None:
        result = []
    if node:
        result.append(node.val)          # 先处理根
        preorder(node.left, result)       # 再左子树
        preorder(node.right, result)      # 再右子树
    return result

def inorder(node, result=None):
    """中序遍历：左 → 根 → 右"""
    if result is None:
        result = []
    if node:
        inorder(node.left, result)        # 先左子树
        result.append(node.val)           # 再根
        inorder(node.right, result)       # 再右子树
    return result

def postorder(node, result=None):
    """后序遍历：左 → 右 → 根"""
    if result is None:
        result = []
    if node:
        postorder(node.left, result)      # 先左子树
        postorder(node.right, result)     # 再右子树
        result.append(node.val)           # 最后根
    return result

print(f"前序遍历：{preorder(root)}")
print(f"中序遍历：{inorder(root)}")
print(f"后序遍历：{postorder(root)}")
```

**预期输出：**
```
前序遍历：[1, 2, 4, 5, 3]
中序遍历：[4, 2, 5, 1, 3]
后序遍历：[4, 5, 2, 3, 1]
```

### 1.4 「⚠️ 常见坑」

- **坑 1：忘记标记 visited 导致死循环** — 图中存在环（如 0→1→0）时，不标记 visited 会无限递归直到栈溢出。**正确做法**：无论是递归版还是迭代版，到达一个节点后立即标记为已访问。迭代版中必须在 `stack.pop()` 后立刻标记，而不是在 `stack.append()` 时标记——因为后者可能导致同一个节点被多次入栈。

- **坑 2：递归深度超限导致 RecursionError** — Python 默认递归深度限制约 1000。如果图的深度超过此限制（如一条很长的链表式图），递归 DFS 会崩溃。**正确做法**：（1）使用 `sys.setrecursionlimit()` 调高限制（治标）；（2）改用迭代 DFS（治本）。在刷题时优先使用迭代法，避免因为数据规模问题被卡。

- **坑 3：在迭代版中入栈和标记时机不一致** — 很多初学者会写成：入栈时就标记 visited，但出栈后发现有些本该访问的节点因为被提前标记而被跳过。**正确做法**：统一在出栈时标记 visited。如果你想要"入栈时标记"的效果，需要在每一个入栈的地方都同步标记，不能漏。

- **坑 4：混淆图的 DFS 和树的 DFS** — 树的 DFS 通常不需要 `visited` 集合（因为树没有环），但图的 DFS 必须带 `visited`。很多人从树的 DFS 过渡到图的 DFS 时，忘记加入 `visited` 检查，导致死循环。

### 1.5 「进阶说明：DFS 的应用——拓扑排序与连通分量」

DFS 不仅仅是遍历，它的帧结构还蕴含着重要信息。

**（1）拓扑排序（Topological Sort）**

对于有向无环图（DAG），DFS 的"后序遍历逆序"就是拓扑序。核心原理：当一个节点的所有后继节点都被访问完后（后序），该节点才能"安全地"放在序列的最前面。

```python
def topological_sort_dfs(graph):
    """用 DFS 实现拓扑排序（仅适用于 DAG）"""
    visited = set()
    stack = []           # 存拓扑序（后序入栈）
    
    def dfs(node):
        visited.add(node)
        for neighbor in graph.get(node, []):
            if neighbor not in visited:
                dfs(neighbor)
        stack.append(node)   # 后序：处理完所有后继再把自己加进去
    
    for node in graph:
        if node not in visited:
            dfs(node)
    
    return stack[::-1]       # 反转即为拓扑序

# 示例：课程依赖图
# 0→1→3, 0→2→3
graph_dag = {0: [1, 2], 1: [3], 2: [3], 3: []}
print(f"拓扑序：{topological_sort_dfs(graph_dag)}")
```

**预期输出：**
```
拓扑序：[0, 2, 1, 3]  （或 [0, 1, 2, 3]，取决于邻接顺序）
```

**（2）连通分量（Connected Components）**

无向图中，从任意节点做一次 DFS，能访问到的所有节点构成一个连通分量。对所有未访问节点重复此操作，就能找出图中的所有连通分量。

```python
def connected_components(graph):
    """找出无向图的所有连通分量"""
    visited = set()
    components = []
    
    for node in graph:
        if node not in visited:
            # 从当前未访问节点开始，做一次 DFS 得到一个连通分量
            comp = dfs_recursive(graph, node)
            visited.update(comp)
            components.append(comp)
    
    return components

# 不连通图：{0,1,2} 和 {3,4} 是两个分量
graph_disconnected = {
    0: [1], 1: [0, 2], 2: [1],
    3: [4], 4: [3]
}
print(f"连通分量：{connected_components(graph_disconnected)}")
```

**预期输出：**
```
连通分量：[{{0, 1, 2}}, {{3, 4}}]
```

---

## 2. 广度优先搜索（BFS / Breadth-First Search）

### 2.1 「为什么需要它」

> 💡 **为什么需要广度优先搜索（BFS）？**

仍用迷宫做比喻：BFS 不选一条路走到黑，而是"一层一层"向外探索——先从入口把一步能到的地方全部探一遍，再探两步能到的地方，三步、四步……就像水波纹从中心向外扩散。

BFS 在"最短路径"类问题上是天然利器：（1）社交网络中计算你和某个人的"最短好友距离"（几度人脉），用 BFS 从你出发，第一个找到目标的人就是最短路径；（2）地图导航中计算两个路口之间的最少红绿灯数量，BFS 是无权图（每条边权重相同）的最短路径算法；（3）爬虫中从种子 URL 出发，按层级爬取网页，BFS 确保浅层页面优先被处理；（4）国际象棋中寻找"将死对方"的最少步数，BFS 在状态空间中搜索最短操作序列。

**BFS 的核心优势：** 在无权图中（所有边的代价相同），BFS 找到的第一个解一定是步骤最少（层数最浅）的解。DFS 做不到这一点——它可能钻到很深的地方才找到解，步骤远非最优。

### 2.2 「怎么用」

BFS 的核心数据结构是**队列（Queue）**——先进先出，恰好实现了"一层一层"展开的效果。

**BFS 标准模板：**
```
def bfs(start):
    queue = deque([start])
    visited = {start}
    
    while queue:
        node = queue.popleft()     # 从队首取出
        处理 node
        for neighbor in node的邻居:
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append(neighbor)   # 从队尾加入
```

**（1）BFS 的"层级"概念**

BFS 的一个常见需求是知道当前处于第几层（距离起点多远）。标准做法是用一个变量追踪：

```
level = 0
while queue:
    size = len(queue)         # 当前层的节点数
    for _ in range(size):     # 处理完当前层的所有节点
        node = queue.popleft()
        ...
    level += 1                # 每处理完一层，层数 +1
```

**（2）Python 中的队列**

BFS 推荐使用 `collections.deque`（双端队列），因为 `popleft()` 的时间复杂度是 O(1)。不要用 `list.pop(0)`，因为它是 O(N) 的（所有元素需要前移）。

### 2.3 「试一试」

**示例 1：BFS 遍历图——按层级输出**

```python
from collections import deque

def bfs(graph, start):
    """BFS 遍历图，按层级返回访问顺序"""
    visited = {start}                  # 起点标记为已访问
    queue = deque([start])             # 起点入队
    levels = []                        # 每层一个列表
    
    while queue:
        level_size = len(queue)        # 当前层的节点数
        current_level = []
        for _ in range(level_size):
            node = queue.popleft()     # 从队首出队
            current_level.append(node)
            for neighbor in graph.get(node, []):
                if neighbor not in visited:
                    visited.add(neighbor)    # 入队即标记
                    queue.append(neighbor)   # 从队尾入队
        levels.append(current_level)
    
    return levels

# 使用相同的图
#    0 —— 1 —— 3
#    |    |
#    2 —— 4
graph = {
    0: [1, 2],
    1: [0, 3, 4],
    2: [0, 4],
    3: [1],
    4: [1, 2]
}

result = bfs(graph, 0)
for i, level in enumerate(result):
    print(f"第 {i} 层：{level}")
```

**预期输出：**
```
第 0 层：[0]
第 1 层：[1, 2]
第 2 层：[3, 4]
```

**示例 2：BFS 求无权图最短路径**

```python
def bfs_shortest_path(graph, start, target):
    """BFS 求无权图中 start 到 target 的最短路径"""
    if start == target:
        return [start]
    
    visited = {start}
    queue = deque([(start, [start])])  # 队列元素：(节点, 从 start 到该节点的路径)
    
    while queue:
        node, path = queue.popleft()
        for neighbor in graph.get(node, []):
            if neighbor == target:
                return path + [neighbor]    # 找到目标，返回完整路径
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append((neighbor, path + [neighbor]))
    
    return None  # 不存在路径

graph = {0: [1, 2], 1: [0, 3, 4], 2: [0, 4], 3: [1], 4: [1, 2]}
print(f"0→3 的最短路径：{bfs_shortest_path(graph, 0, 3)}")
print(f"0→4 的最短路径：{bfs_shortest_path(graph, 0, 4)}")
```

**预期输出：**
```
0→3 的最短路径：[0, 1, 3]
0→4 的最短路径：[0, 1, 4]  （或 [0, 2, 4]，取决于邻接表顺序）
```

**示例 3：BFS 在网格（二维矩阵）中的应用——迷宫最短路径**

```python
def maze_shortest_path(maze, start, end):
    """BFS 求二维迷宫中的最短步数
    maze: 二维矩阵，0 表示可走，1 表示墙
    start, end: (row, col) 坐标
    """
    rows, cols = len(maze), len(maze[0])
    directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]  # 上下左右
    
    queue = deque([(start[0], start[1], 0)])  # (行, 列, 步数)
    visited = {start}
    
    while queue:
        r, c, steps = queue.popleft()
        
        if (r, c) == end:                    # 到达终点
            return steps
        
        for dr, dc in directions:            # 探索四个方向
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols:        # 不越界
                if maze[nr][nc] == 0 and (nr, nc) not in visited:  # 可走且未访问
                    visited.add((nr, nc))
                    queue.append((nr, nc, steps + 1))
    
    return -1  # 无法到达终点

# 迷宫：
# S = (0, 0)  0=可走  1=墙
# 0 0 1 0
# 1 0 0 0
# 0 0 0 0
maze = [
    [0, 0, 1, 0],
    [1, 0, 0, 0],
    [0, 0, 0, 0]
]
print(f"迷宫最短步数：{maze_shortest_path(maze, (0, 0), (2, 3))}")
```

**预期输出：**
```
迷宫最短步数：5
```

### 2.4 「⚠️ 常见坑」

- **坑 1：用 list 当队列导致性能灾难** — `list.pop(0)` 是 O(N) 操作，在 BFS 的大量出队操作中会导致代码从 O(V+E) 退化为 O(V^2)。**正确做法**：始终使用 `collections.deque` 的 `popleft()`。

- **坑 2：visited 标记时机不当导致重复入队** — 如果写成"出队时标记 visited"而非"入队时标记"，同一个节点可能被多次入队，导致队列膨胀。**正确做法**：BFS 中应该在 `queue.append(neighbor)` 的同时就 `visited.add(neighbor)`。这和 DFS 迭代版的规则不同。

- **坑 3：误认为 BFS 一定找到最优路径** — BFS 只在无权图中（所有边代价相同）才保证最短路径。如果边有权重（如道路有长度），BFS 找到的不一定是总代价最小的路径，应该改用 Dijkstra 算法。

- **坑 4：网格 BFS 的越界判断不完整** — 遍历四个方向时，检查 `(nr, nc)` 是否在网格范围内必须放在检查 `maze[nr][nc]` 之前，否则会因索引越界而报错。

### 2.5 「进阶说明：双端 BFS（Bidirectional BFS）」

当起点和终点都已知时，可以同时从两端向中间做 BFS，一端的层次扩展和另一端相遇时即找到最短路径。双端 BFS 将搜索空间从 O(b^d) 降低到 O(b^(d/2))，其中 b 是分支因子，d 是最短距离。

```python
def bidirectional_bfs(graph, start, target):
    """双端 BFS 求最短路径长度（无权图）"""
    if start == target:
        return 0
    
    # 两边分别维护 queue 和 visited
    q_start = deque([start])
    q_target = deque([target])
    visited_start = {start: 0}   # 节点 → 距离
    visited_target = {target: 0}
    
    while q_start and q_target:
        # 从起点方向扩展一层
        for _ in range(len(q_start)):
            node = q_start.popleft()
            for neighbor in graph.get(node, []):
                if neighbor in visited_target:  # 相遇！
                    return visited_start[node] + 1 + visited_target[neighbor]
                if neighbor not in visited_start:
                    visited_start[neighbor] = visited_start[node] + 1
                    q_start.append(neighbor)
        
        # 从终点方向扩展一层
        for _ in range(len(q_target)):
            node = q_target.popleft()
            for neighbor in graph.get(node, []):
                if neighbor in visited_start:   # 相遇！
                    return visited_target[node] + 1 + visited_start[neighbor]
                if neighbor not in visited_target:
                    visited_target[neighbor] = visited_target[node] + 1
                    q_target.append(neighbor)
    
    return -1  # 无法到达

graph = {0: [1, 2], 1: [0, 3, 4], 2: [0, 4], 3: [1], 4: [1, 2]}
print(f"双端 BFS 最短距离 (0→3)：{bidirectional_bfs(graph, 0, 3)}")
```

**预期输出：**
```
双端 BFS 最短距离 (0→3)：2
```

---

## 3. DFS 与 BFS 的横向对比

### 3.1 「图遍历与树遍历的核心区别」

| 维度 | 树（Tree） | 图（Graph） |
|------|-----------|------------|
| 有无环 | 无环 | 可能有环 |
| visited 标记 | 不需要 | **必须**（防止循环） |
| 节点入度 | 每个节点只有一个父节点 | 可能有多个父节点 |
| DFS 实现 | 递归最自然，分前/中/后序 | 递归 + visited 或迭代 + 栈 |
| BFS 实现 | 层序遍历（Level Order） | 队列 + visited |
| 经典应用 | BST 中序遍历得有序序列 | 连通分量、拓扑排序、最短路径 |

### 3.2 「DFS vs BFS 全面对比」

| 维度 | DFS（深度优先） | BFS（广度优先） |
|------|----------------|----------------|
| 数据结构 | 栈（Stack）— 递归调用栈或显式栈 | 队列（Queue）— `deque` |
| 实现复杂度 | 递归最简单 | 需要显式维护队列 |
| 空间复杂度 | O(h)，h 为深度 | O(w)，w 为最大宽度 |
| 适合场景 | 解空间很深、路径问题、连通性判断 | 最短路径、层序遍历 |
| 是否保证最短路径 | 否（无权图中不保证） | 是（无权图中保证） |
| 树遍历 | 前序/中序/后序 | 层序 |
| 典型应用 | 拓扑排序、连通分量、迷宫所有路径 | 最短步数、社交距离、网页爬取 |

### 3.3 「选型指南」

- 求**无权图最短路径 / 最少步数** → **BFS**。DFS 无法保证这点。
- 求**所有可行路径**（如迷宫的全部路线）→ **DFS + 回溯**。BFS 也可以做但需要存储所有路径，内存开销极大。
- 树的**有序遍历**（如前序/中序/后序）→ **DFS（递归）**。BFS 的层序遍历是另一种"序"。
- 问题涉及**图是否连通 / 连通分量** → **DFS** 或 **BFS** 都可以，DFS 通常代码更简洁。
- 搜索空间**极其宽广且深度未知** → **DFS + 迭代加深（IDA*）**，先用深度限制避免钻入无限深的分支。
- **起点和终点都已知**且希望加速 → **双端 BFS**。
- **图特别宽**（如社交网络中每个用户好友很多）→ **DFS**，BFS 的内存会随层数指数增长。

---

## 4. DFS/BFS 中的剪枝与回溯

### 4.1 「DFS 回溯的模板强化」

DFS 和回溯的关系紧密：DFS 提供了"深度优先遍历"的骨架，回溯在此基础上增加了"做出选择 → 递归 → 撤销选择"，用于在解空间树中搜索。"剪枝"则是提前判断某个分支不可能是答案，直接跳过。

**DFS + 回溯 + 剪枝 的标准模板：**
```
def dfs_with_backtrack(state):
    if 达到终止条件:
        记录结果
        return
    
    for 每个可能的选择:
        if 不满足约束（剪枝）:
            continue
        做出选择
        dfs_with_backtrack(新状态)
        撤销选择    ← 回溯的精髓
```

### 4.2 「BFS 中的剪枝（去重 / 状态压缩）」

BFS 的剪枝主要是"去重"——确保同一个状态不会多次入队。但有些问题中，即使状态不同，也可能指向同一个 BFS 层中"等价"的结果。更高级的 BFS 剪枝包括：

- **状态哈希去重**：将复杂状态（如棋盘布局）用一个可哈希的元组或字符串表示，放入 `visited` 集合。
- **对称性剪枝**：利用问题本身的对称性，对称状态只算一次。
- **A* 启发式剪枝**：在 BFS 的基础上加入优先级（代价 + 启发值），优先探索更有希望的节点。

### 4.3 「试一试：全排列——用 DFS 回溯的视角重看」

回溯中的全排列问题（见 25-回溯与枚举.md），本质是在一个隐式树结构上做 DFS + 撤销。对照上面的模板，全排列的剪枝条件是 `used[i] == True`。

## 📖 知识扩展：迭代加深搜索（IDS / Iterative Deepening Search）与双向搜索

**迭代加深搜索（IDS）**

IDS 结合了 DFS 的内存优势和 BFS 的最短路径保证。做法是：设定一个深度限制 `limit`，从 0 开始递增，每次做限深 DFS；如果在限制深度内找到了解，则一定是最短路径（因为是依次递增深度找到的第一个解）。

```python
def ids(start, target, graph):
    """迭代加深搜索——逐层增加深度限制做 DFS"""
    def dls(node, target, limit, visited):
        """深度受限的 DFS（Depth-Limited Search）"""
        if node == target:
            return True
        if limit <= 0:
            return False
        for neighbor in graph.get(node, []):
            if neighbor not in visited:
                visited.add(neighbor)
                if dls(neighbor, target, limit - 1, visited):
                    return True
                visited.remove(neighbor)
        return False
    
    depth = 0
    while True:
        if dls(start, target, depth, {start}):
            return depth
        depth += 1
        if depth > 100:  # 防止无限搜索
            return -1

# 测试
graph = {0: [1, 2], 1: [0, 3, 4], 2: [0, 4], 3: [1], 4: [1, 2]}
print(f"IDS 最短距离 (0→3)：{ids(0, 3, graph)}")
```

**预期输出：**
```
IDS 最短距离 (0→3)：2
```

IDS 在博弈树搜索（国际象棋、围棋等）中非常常用，因为它既能保证找到最优解，又不会像 BFS 一样占用大量内存。

**双向搜索（Bidirectional Search）**

上述双端 BFS 是双向搜索的典型形式。在更复杂的搜索场景中（如 A* 算法），也可以从起点和目标同时进行启发式搜索，当两个前端相遇时停止。这在路径规划（如游戏寻路）中非常有效。

## 「✅ 你已经学会了什么」

- [ ] 我能解释 DFS 的核心思想——"一条路走到黑，不行再回头"，并用递归和迭代两种方式实现图的 DFS 遍历
- [ ] 我能解释 BFS 的核心思想——"层层扩散"的涟漪扩展，并用队列实现按层遍历
- [ ] 我能区分图的 DFS/BFS 和树的 DFS/BFS 的核心区别，知道图遍历必须用 visited 集合防止循环
- [ ] 我能手写二叉树的三种 DFS 遍历（前序、中序、后序），并理解各自的访问顺序
- [ ] 我能用 BFS 求无权图中两点之间的最短路径，包括路径记录和迷宫中的应用
- [ ] 我理解 BFS 中"层级"的概念，能追踪当前处于第几层
- [ ] 我能横向对比 DFS 和 BFS 的数据结构（栈 vs 队列）、空间复杂度（O(h) vs O(w)）、最短路径保证等
- [ ] 我知道 DFS+BFS 的选型指南：最短路径用 BFS、所有路径用 DFS+回溯、连通用 DFS 等
- [ ] 我理解回溯就是"DFS + 做出选择 + 撤销选择"，能结合 DFS 框架解决排列组合问题
- [ ] 我知道 DFS 的常见坑：忘记 visited 导致死循环、递归深度超限、迭代版标记时机不一致
- [ ] 我知道 BFS 的常见坑：用 list 当队列性能差、visited 标记时机错误导致重复入队、网格越界
- [ ] 我了解迭代加深搜索（IDS）的基本思想，知道它结合了 DFS 和 BFS 的优势
- [ ] 我了解双端 BFS（Bidirectional BFS）的概念，知道它可以大幅缩小搜索空间

### 「📚 延伸阅读」

- 想深入了解最短路径算法：Dijkstra 和 A* 算法（见 14-最短路径.md），BFS 是它们"所有边代价相同"的特例
- 想深入回溯和剪枝：见 25-回溯与枚举.md，DFS 是回溯算法的底层骨架
- 想了解图的更多遍历应用：拓扑排序、强连通分量（Tarjan 算法）、欧拉路径
- 实战练习：LeetCode 搜索专题（题号 200, 695, 733, 994, 542, 1091, 127, 752, 547, 417）
- 进阶方向：双向 BFS 的泛化（Meet-in-the-Middle），在竞赛中常用于将指数问题降为次方开根号
- 经典教材：《算法导论》第 22 章——基本的图算法
