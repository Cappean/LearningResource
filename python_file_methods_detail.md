# Python 文件对象方法详解

## 核心方法分类

### 1. 读取方法

#### `read(size=-1)`
**参数**：
- `size`：读取的字符数（文本模式）或字节数（二进制模式）
  - `-1` 或省略：读取整个文件
  - `n`：读取 n 个字符/字节

**返回值**：
- 文本模式：字符串
- 二进制模式：字节对象

**示例**：
```python
with open('file.txt', 'r') as f:
    # 读取前100个字符
    part = f.read(100)
    
    # 读取剩余所有内容
    rest = f.read()
```

#### `readline(size=-1)`
**参数**：
- `size`：可选，最大读取字符数（遇到换行符会提前停止）

**返回值**：
- 包含换行符的字符串（除非是文件末尾）

**示例**：
```python
with open('file.txt', 'r') as f:
    line1 = f.readline()      # 读取第一行（包含\n）
    line2 = f.readline(50)    # 最多读取50个字符
```

#### `readlines(hint=-1)`
**参数**：
- `hint`：可选，控制读取的数据量（字符数）

**返回值**：
- 字符串列表，每个元素是一行（包含换行符）

**示例**：
```python
with open('file.txt', 'r') as f:
    # 读取所有行
    all_lines = f.readlines()
    
    # 读取大约1000个字符的行
    some_lines = f.readlines(1000)
```

#### `for line in file:`（迭代器）
**特点**：
- 内存效率高，一次读取一行
- 自动处理换行符（可通过参数控制）

**示例**：
```python
with open('file.txt', 'r') as f:
    for line in f:          # 推荐：内存友好
        print(line.strip())
```

### 2. 写入方法

#### `write(string)`
**参数**：
- `string`：要写入的字符串（文本模式）或字节对象（二进制模式）

**返回值**：
- 写入的字符数/字节数

**示例**：
```python
with open('file.txt', 'w') as f:
    count = f.write('Hello\n')      # 返回6（包含\n）
    count += f.write('World')       # 返回5
```

#### `writelines(lines)`
**参数**：
- `lines`：字符串/字节对象的可迭代对象

**返回值**：
- `None`

**注意**：**不会自动添加换行符**

**示例**：
```python
lines = ['Line 1\n', 'Line 2\n', 'Line 3\n']
with open('file.txt', 'w') as f:
    f.writelines(lines)  # 需要自己加\n
```

### 3. 位置控制方法

#### `tell()`
**返回值**：
- 当前文件指针位置（整数）
- 文本模式：字符数
- 二进制模式：字节数

**示例**：
```python
with open('file.txt', 'r') as f:
    f.read(10)
    pos = f.tell()  # 返回10
```

#### `seek(offset, whence=0)`
**参数**：
- `offset`：移动的偏移量
- `whence`：参考位置
  - `0`（默认）：文件开头
  - `1`：当前位置
  - `2`：文件末尾

**返回值**：
- 新的文件位置

**注意**：文本模式下，`offset` 必须是 `f.tell()` 的返回值或0

**示例**：
```python
with open('file.bin', 'rb') as f:
    f.seek(10)           # 从开头移动10字节
    f.seek(-5, 1)        # 从当前位置后退5字节
    f.seek(0, 2)         # 移动到文件末尾
```

### 4. 其他实用方法

#### `flush()`
**作用**：
- 立即将缓冲区数据写入磁盘

**返回值**：
- `None`

**示例**：
```python
with open('log.txt', 'a') as f:
    f.write('重要日志')
    f.flush()  # 确保立即写入，防止程序崩溃丢失
```

#### `close()`
**作用**：
- 关闭文件，释放系统资源

**注意**：使用 `with` 语句时**不需要**手动调用

#### `truncate(size=None)`
**参数**：
- `size`：可选，截断后的文件大小

**返回值**：
- `None`

**示例**：
```python
with open('file.txt', 'r+') as f:
    f.truncate(100)  # 截断到100字节
    f.truncate()     # 截断到当前位置
```

## 方法组合示例

### 1. 读取大文件（内存友好）
```python
with open('large.txt', 'r') as f:
    while True:
        chunk = f.read(4096)  # 每次读取4KB
        if not chunk:
            break
        process(chunk)
```

### 2. 逐行处理
```python
with open('data.txt', 'r') as f:
    for line_num, line in enumerate(f, 1):
        print(f"第{line_num}行: {line.strip()}")
```

### 3. 二进制文件操作
```python
# 复制文件
with open('source.jpg', 'rb') as src, open('copy.jpg', 'wb') as dst:
    while True:
        data = src.read(8192)  # 8KB块
        if not data:
            break
        dst.write(data)
```

### 4. 随机访问
```python
with open('database.bin', 'rb+') as f:
    # 读取第100条记录（每条100字节）
    f.seek(100 * 100)
    record = f.read(100)
    
    # 修改并写回
    f.seek(100 * 100)
    f.write(modified_record)
```

## 参数默认值总结

| 方法 | 参数 | 默认值 | 说明 |
|------|------|--------|------|
| `read()` | `size` | `-1` | 读取全部内容 |
| `readline()` | `size` | `-1` | 读取整行 |
| `readlines()` | `hint` | `-1` | 读取所有行 |
| `seek()` | `whence` | `0` | 从文件开头 |
| `truncate()` | `size` | `None` | 截断到当前位置 |

## 返回值类型总结

| 方法 | 返回类型 | 说明 |
|------|----------|------|
| `read()` | `str`/`bytes` | 读取的内容 |
| `readline()` | `str`/`bytes` | 单行内容 |
| `readlines()` | `list` | 行列表 |
| `write()` | `int` | 写入的字符数/字节数 |
| `writelines()` | `None` | 无返回值 |
| `tell()` | `int` | 当前位置 |
| `seek()` | `int` | 新位置 |
| `flush()` | `None` | 无返回值 |
| `close()` | `None` | 无返回值 |

## 常见错误与解决

### 1. 编码问题
```python
# ❌ 错误：二进制模式指定编码
with open('image.jpg', 'rb', encoding='utf-8')  # TypeError

# ✅ 正确
with open('image.jpg', 'rb')
```

### 2. 文件位置混乱
```python
with open('file.txt', 'r+') as f:
    content = f.read()      # 读取全部内容，指针在末尾
    f.write('追加')         # 在末尾写入
    f.seek(0)               # 回到开头
    new_content = f.read()  # 重新读取
```

### 3. 换行符处理
```python
# 读取时保留换行符
with open('file.txt', 'r') as f:
    lines = f.readlines()  # 每行包含\n

# 写入时需要手动添加
lines_to_write = ['line1\n', 'line2\n', 'line3\n']
with open('file.txt', 'w') as f:
    f.writelines(lines_to_write)
```

## 最佳实践

1. **总是使用 `with` 语句** - 自动处理文件关闭
2. **明确指定编码** - 除非是二进制文件
3. **大文件使用迭代或分块读取** - 避免内存溢出
4. **注意文件指针位置** - 特别是读写混合模式
5. **及时 `flush()`** - 重要数据立即写入磁盘