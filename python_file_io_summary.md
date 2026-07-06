# Python 文件 IO 模式总结

## 基础打开模式

| 模式 | 说明 | 文件存在 | 文件不存在 | 文件指针 | 典型用途 |
|------|------|----------|------------|----------|----------|
| `'r'` | **只读**（默认） | 正常打开 | 报错 `FileNotFoundError` | 开头 | 读取文本文件 |
| `'w'` | **只写** | **清空**原内容 | 创建新文件 | 开头 | 创建/覆盖文件 |
| `'a'` | **追加** | 在末尾追加 | 创建新文件 | 末尾 | 日志记录 |
| `'x'` | **创建** | 报错 `FileExistsError` | 创建新文件 | 开头 | 确保不覆盖 |

## 组合模式

### 二进制模式 `'b'`
- 与基础模式组合：`'rb'`, `'wb'`, `'ab'`, `'xb'`
- 处理非文本文件（图片、音频、视频等）
- **注意**：二进制模式下**不能**指定 `encoding` 参数

### 读写模式 `'+'`
- 与基础模式组合：`'r+'`, `'w+'`, `'a+'`, `'x+'`
- 可读可写，但行为有差异：
  - `'r+'`：文件必须存在，可读写，不会清空
  - `'w+'`：创建/清空文件，可读写
  - `'a+'`：追加模式，可读写，指针在末尾
  - `'x+'`：创建新文件，可读写

## 编码参数

```python
# 文本文件常用编码
with open('file.txt', 'r', encoding='utf-8') as f:  # 推荐
    content = f.read()

# 其他编码（中文环境常见）
with open('file.txt', 'r', encoding='gbk') as f:     # GBK编码
    content = f.read()
```

## 实用示例

### 1. 安全读取
```python
try:
    with open('data.txt', 'r', encoding='utf-8') as f:
        data = f.read()
except FileNotFoundError:
    print("文件不存在")
```

### 2. 安全写入（不覆盖）
```python
try:
    with open('data.txt', 'x', encoding='utf-8') as f:
        f.write('新内容')
except FileExistsError:
    print("文件已存在，使用追加模式")
    with open('data.txt', 'a', encoding='utf-8') as f:
        f.write('\n追加内容')
```

### 3. 二进制文件
```python
# 读取图片
with open('image.jpg', 'rb') as f:
    image_data = f.read()

# 写入二进制数据
with open('data.bin', 'wb') as f:
    f.write(b'\x00\x01\x02')
```

## 记忆技巧

1. **字母含义**：
   - `r` = read（读）
   - `w` = write（写）
   - `a` = append（追加）
   - `x` = exclusive（独占创建）
   - `b` = binary（二进制）
   - `+` = plus（增加读写能力）

2. **默认行为**：
   - 不指定模式时，默认为 `'r'`（文本只读）
   - 不指定编码时，使用系统默认编码（Windows 可能是 `gbk`）

3. **最佳实践**：
   - **总是**使用 `with` 语句（自动关闭文件）
   - **总是**指定 `encoding='utf-8'`（除非明确需要其他编码）
   - 处理二进制文件时用 `'b'` 模式
   - 不确定文件是否存在时用 `try...except`

## 常见误区

❌ `'w'` 模式会**清空**文件，不是"修改"
❌ `'a'` 模式**只能追加**，不能读取之前内容（除非用 `'a+'`）
❌ `'r+'` 要求文件必须存在
❌ 二进制模式下**不能**用 `encoding` 参数