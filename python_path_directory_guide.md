# Python 路径和目录操作完全指南

在Python中处理文件和目录路径是日常编程的必备技能。Python提供了两种主要方式：传统的 `os` 模块和现代的 `pathlib` 模块。

## 📁 快速对比：os vs pathlib

| 特性 | `os` 模块（传统） | `pathlib` 模块（现代） |
|------|-------------------|------------------------|
| 引入版本 | Python 早期 | Python 3.4+ |
| 风格 | 函数式，字符串操作 | 面向对象，链式调用 |
| 跨平台 | 需要手动处理分隔符 | 自动处理平台差异 |
| 推荐度 | 旧代码兼容 | **新项目首选** |

## 🛠️ 基础导入

```python
# 传统方式
import os
import os.path as osp
import shutil

# 现代方式（Python 3.4+）
from pathlib import Path
```

## 📍 路径操作

### 1. 创建路径对象

```python
# pathlib（推荐）
p = Path('/home/user/docs/file.txt')  # Linux/macOS
p = Path('C:/Users/name/docs/file.txt')  # Windows
p = Path('docs/file.txt')  # 相对路径

# os（传统）
path_str = '/home/user/docs/file.txt'
```

### 2. 路径拼接

```python
# pathlib（清晰直观）
base = Path('/home/user')
full = base / 'docs' / 'file.txt'  # 使用 / 运算符
# 结果: /home/user/docs/file.txt

# os（需要函数调用）
import os
full = os.path.join('/home/user', 'docs', 'file.txt')
```

### 3. 路径分解

```python
from pathlib import Path

p = Path('/home/user/docs/report.txt')

# 获取各个部分
p.parent      # Path('/home/user/docs')
p.parents[0]  # 同上
p.parents[1]  # Path('/home/user')
p.name        # 'report.txt'
p.stem        # 'report'（不带扩展名）
p.suffix      # '.txt'
p.suffixes    # ['.txt']（多个扩展名如.tar.gz）
p.anchor      # '/'（根目录部分）

# os 方式
import os
os.path.dirname('/home/user/docs/report.txt')   # '/home/user/docs'
os.path.basename('/home/user/docs/report.txt')  # 'report.txt'
os.path.splitext('report.txt')                  # ('report', '.txt')
```

### 4. 路径转换

```python
from pathlib import Path

p = Path('docs/file.txt')

# 绝对路径 vs 相对路径
p.absolute()           # 绝对路径
p.resolve()            # 解析符号链接的绝对路径
p.relative_to('docs')  # 相对于某个路径

# 规范化路径
Path('docs/../src/./file.txt').resolve()  # 解析为规范路径

# os 方式
import os
os.path.abspath('docs/file.txt')
os.path.realpath('docs/file.txt')  # 解析符号链接
os.path.relpath('/home/user/docs/file.txt', '/home/user')
```

## 📂 目录操作

### 1. 创建目录

```python
from pathlib import Path

# 创建单个目录
Path('new_dir').mkdir()          # 如果存在会报错
Path('new_dir').mkdir(exist_ok=True)  # 存在则不报错

# 创建多级目录
Path('deep/level/dir').mkdir(parents=True, exist_ok=True)

# os 方式
import os
os.mkdir('new_dir')
os.makedirs('deep/level/dir', exist_ok=True)
```

### 2. 删除目录

```python
from pathlib import Path
import shutil

# 删除空目录
Path('empty_dir').rmdir()

# 删除非空目录（危险！）
shutil.rmtree('non_empty_dir')

# os + shutil 方式
import os, shutil
os.rmdir('empty_dir')
shutil.rmtree('non_empty_dir')
```

### 3. 遍历目录

```python
from pathlib import Path

dir_path = Path('.')

# 列出所有条目（不递归）
for item in dir_path.iterdir():
    print(item.name, item.is_file(), item.is_dir())

# 列出所有文件（递归）
for file in dir_path.rglob('*.txt'):    # 递归查找
    print(file)

for file in dir_path.glob('*.txt'):     # 仅当前目录
    print(file)

# os 方式
import os
for item in os.listdir('.'):
    full_path = os.path.join('.', item)
    print(item, os.path.isfile(full_path), os.path.isdir(full_path))
```

### 4. 目录信息

```python
from pathlib import Path

p = Path('.')

# 检查目录状态
p.exists()      # 是否存在
p.is_dir()      # 是否是目录
p.is_file()     # 是否是文件
p.is_symlink()  # 是否是符号链接
p.is_absolute() # 是否是绝对路径

# 获取目录信息
p.stat()        # 返回 os.stat_result 对象
p.stat().st_size      # 大小（目录通常为0）
p.stat().st_mtime     # 修改时间戳

# os 方式
import os
os.path.exists('.')
os.path.isdir('.')
os.path.isfile('.')
os.path.isabs('.')
os.stat('.')
```

## 📄 文件操作（与路径相关）

### 1. 文件检查

```python
from pathlib import Path

p = Path('file.txt')

# 检查文件属性
p.exists()        # 是否存在
p.is_file()       # 是否是普通文件
p.is_symlink()    # 是否是符号链接
p.stat().st_size  # 文件大小（字节）

# os 方式
import os
os.path.exists('file.txt')
os.path.isfile('file.txt')
os.path.getsize('file.txt')
```

### 2. 文件读写与路径

```python
from pathlib import Path

p = Path('data.txt')

# 读取文件内容
content = p.read_text(encoding='utf-8')
binary = p.read_bytes()

# 写入文件内容
p.write_text('Hello, World!', encoding='utf-8')
p.write_bytes(b'Binary data')

# 追加内容（需要手动处理）
with p.open('a', encoding='utf-8') as f:
    f.write('Appended text\n')
```

## 🔄 路径转换和兼容性

### 1. 平台差异处理

```python
from pathlib import Path
import os

# 创建跨平台路径
Path('docs') / 'data' / 'file.txt'  # 自动使用正确分隔符

# 转换为字符串（需要时）
p = Path('docs/file.txt')
str(p)                    # 字符串形式
os.fspath(p)              # 更正式的转换

# 处理Windows特殊路径
if os.name == 'nt':  # Windows
    # 处理驱动器盘符
    Path('C:/Users/name/file.txt')
    
    # UNC路径
    Path('//server/share/folder')
```

### 2. 特殊路径

```python
from pathlib import Path
import os

# 常用特殊路径
Path.home()       # 用户主目录 ~ 或 C:\Users\name
Path.cwd()        # 当前工作目录
Path()            # 当前目录（相对路径起点）

# 环境变量扩展
Path('$HOME/docs').expanduser()  # 展开 ~
os.path.expanduser('~/docs')     # 同上的os方式
os.path.expandvars('$HOME/docs') # 展开环境变量

# os 方式
os.path.expanduser('~/docs')
os.environ['HOME']  # 直接访问环境变量
```

### 3. 路径比较和匹配

```python
from pathlib import Path

p1 = Path('docs/file.txt')
p2 = Path('./docs/file.txt')

# 路径比较
p1 == p2                    # False（字符串不同）
p1.resolve() == p2.resolve()  # True（解析后相同）

# 路径匹配
p1.match('*.txt')           # True
p1.match('docs/*.txt')      # True
p1.match('*/file.*')        # True

# 检查是否在某个目录下
p1.is_relative_to('docs')   # True
```

## 🎯 实际应用场景

### 场景1：批量重命名文件

```python
from pathlib import Path

# 将所有.txt文件重命名为.md
for txt_file in Path('docs').glob('*.txt'):
    md_file = txt_file.with_suffix('.md')
    txt_file.rename(md_file)
    print(f'Renamed: {txt_file.name} -> {md_file.name}')
```

### 场景2：整理下载目录

```python
from pathlib import Path
import shutil

downloads = Path.home() / 'Downloads'

# 按扩展名分类
for file in downloads.iterdir():
    if file.is_file():
        ext = file.suffix.lower()
        if ext:  # 有扩展名
            target_dir = downloads / ext[1:]  # 去掉点号
            target_dir.mkdir(exist_ok=True)
            shutil.move(str(file), str(target_dir / file.name))
```

### 场景3：备份项目文件

```python
from pathlib import Path
import shutil
from datetime import datetime

def backup_project(project_path, backup_root):
    """备份项目到带时间戳的目录"""
    project = Path(project_path)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_dir = Path(backup_root) / f'{project.name}_{timestamp}'
    
    # 复制所有.py文件
    backup_dir.mkdir(parents=True, exist_ok=True)
    for py_file in project.rglob('*.py'):
        relative = py_file.relative_to(project)
        target = backup_dir / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(py_file, target)
    
    return backup_dir

# 使用
backup_dir = backup_project('./my_project', './backups')
```

### 场景4：查找大文件

```python
from pathlib import Path

def find_large_files(directory, min_size_mb=10):
    """查找大于指定大小的文件"""
    large_files = []
    min_size = min_size_mb * 1024 * 1024  # 转换为字节
    
    for file in Path(directory).rglob('*'):
        if file.is_file():
            try:
                size = file.stat().st_size
                if size > min_size:
                    large_files.append((file, size / (1024*1024)))  # MB
            except (OSError, PermissionError):
                continue  # 跳过无权限的文件
    
    # 按大小排序
    large_files.sort(key=lambda x: x[1], reverse=True)
    return large_files

# 使用
for file, size_mb in find_large_files('.', 5):
    print(f'{size_mb:.1f} MB\t{file}')
```

## ⚠️ 常见错误和注意事项

### 1. 路径字符串 vs Path对象

```python
# ❌ 错误：混合使用
Path('dir') + '/file.txt'  # TypeError

# ✅ 正确
Path('dir') / 'file.txt'   # 使用 / 运算符
str(Path('dir')) + '/file.txt'  # 先转换为字符串
```

### 2. 路径存在性检查竞争条件

```python
# ❌ 有竞争条件
if not Path('file.txt').exists():
    # 在这期间，其他进程可能创建了文件
    Path('file.txt').write_text('content')  # 可能覆盖

# ✅ 使用异常处理
try:
    with Path('file.txt').open('x') as f:  # 'x' 模式：独占创建
        f.write('content')
except FileExistsError:
    print('文件已存在')
```

### 3. 跨平台路径分隔符

```python
# ❌ 硬编码分隔符
path = 'docs\\file.txt'  # Windows反斜杠，在Linux上失败

# ✅ 使用pathlib（自动处理）
path = Path('docs') / 'file.txt'  # 在所有平台工作
```

### 4. 符号链接处理

```python
from pathlib import Path

p = Path('link_to_file')

# 检查是否是符号链接
if p.is_symlink():
    target = p.resolve()  # 解析真实路径
    print(f'{p} -> {target}')
```

### 5. 权限问题

```python
from pathlib import Path
import os

p = Path('protected_file.txt')

try:
    content = p.read_text()
except PermissionError as e:
    print(f'权限不足: {e}')
except OSError as e:
    print(f'系统错误: {e}')
```

## 🏆 最佳实践总结

### 1. 优先使用 `pathlib`（Python 3.4+）
- 更直观的面向对象API
- 自动处理平台差异
- 链式调用更清晰

### 2. 使用 `/` 运算符拼接路径
```python
# ✅ 推荐
path = base / 'subdir' / 'file.txt'

# ❌ 避免
path = os.path.join(str(base), 'subdir', 'file.txt')
```

### 3. 及时处理异常
```python
try:
    content = Path('file.txt').read_text()
except FileNotFoundError:
    print('文件不存在')
except PermissionError:
    print('没有读取权限')
```

### 4. 使用 `resolve()` 获取规范路径
```python
# 处理 . 和 .. 以及符号链接
canonical = Path('../docs/./file.txt').resolve()
```

### 5. 遍历大目录时使用生成器
```python
# ✅ 内存友好
for file in Path('.').rglob('*.txt'):
    process(file)

# ❌ 可能内存不足
all_files = list(Path('.').rglob('*.txt'))
```

### 6. 使用 `with` 语句管理资源
```python
# 即使使用pathlib，文件操作也应用with
with Path('data.txt').open('r') as f:
    content = f.read()
```

### 7. 考虑使用 `tempfile` 模块处理临时文件
```python
import tempfile
from pathlib import Path

# 自动清理的临时文件
with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as tmp:
    tmp.write('临时内容')
    temp_path = Path(tmp.name)
    
# 使用后手动清理
temp_path.unlink()
```

## 📚 常用函数速查表

### pathlib 常用方法
| 方法 | 说明 | 示例 |
|------|------|------|
| `Path()` | 创建路径对象 | `p = Path('file.txt')` |
| `/` | 路径拼接 | `base / 'sub' / 'file.txt'` |
| `.exists()` | 检查存在 | `p.exists()` |
| `.is_file()` / `.is_dir()` | 检查类型 | `p.is_file()` |
| `.mkdir()` | 创建目录 | `p.mkdir(parents=True)` |
| `.iterdir()` | 遍历目录 | `for item in p.iterdir():` |
| `.glob()` | 模式匹配 | `p.glob('*.txt')` |
| `.rglob()` | 递归匹配 | `p.rglob('**/*.txt')` |
| `.read_text()` | 读取文本 | `p.read_text()` |
| `.write_text()` | 写入文本 | `p.write_text('data')` |
| `.stat()` | 获取状态 | `p.stat().st_size` |
| `.resolve()` | 解析路径 | `p.resolve()` |
| `.relative_to()` | 相对路径 | `p.relative_to('base')` |
| `.with_suffix()` | 修改扩展名 | `p.with_suffix('.md')` |
| `.with_name()` | 修改文件名 | `p.with_name('new.txt')` |

### os/os.path 常用函数
| 函数 | 说明 | pathlib 对应 |
|------|------|-------------|
| `os.path.join()` | 路径拼接 | `Path() / Path()` |
| `os.path.exists()` | 检查存在 | `Path.exists()` |
| `os.path.isfile()` / `os.path.isdir()` | 检查类型 | `Path.is_file()` / `.is_dir()` |
| `os.makedirs()` | 创建目录 | `Path.mkdir(parents=True)` |
| `os.listdir()` | 列出目录 | `Path.iterdir()` |
| `os.walk()` | 递归遍历 | `Path.rglob()` |
| `os.path.getsize()` | 获取大小 | `Path.stat().st_size` |
| `os.path.abspath()` | 绝对路径 | `Path.absolute()` |
| `os.path.realpath()` | 真实路径 | `Path.resolve()` |
| `os.path.relpath()` | 相对路径 | `Path.relative_to()` |
| `os.path.splitext()` | 分割扩展名 | `Path.stem`, `Path.suffix` |
| `os.path.dirname()` | 目录部分 | `Path.parent` |
| `os.path.basename()` | 文件名部分 | `Path.name` |

## 🚀 进阶技巧

### 1. 自定义Path子类
```python
from pathlib import Path

class ProjectPath(Path):
    """项目专用的路径类"""
    _flavour = Path._flavour  # 必须设置
    
    @property
    def is_source_file(self):
        """检查是否是源代码文件"""
        return self.suffix in {'.py', '.js', '.java', '.cpp'}
    
    def backup(self, backup_dir='backups'):
        """备份文件"""
        backup_path = Path(backup_dir) / self.name
        backup_path.write_bytes(self.read_bytes())
        return backup_path

# 使用
p = ProjectPath('script.py')
print(p.is_source_file)  # True
backup = p.backup()
```

### 2. 路径缓存装饰器
```python
from pathlib import Path
from functools import lru_cache

@lru_cache(maxsize=128)
def get_file_info(path_str):
    """缓存文件信息查询"""
    path = Path(path_str)
    return {
        'exists': path.exists(),
        'size': path.stat().st_size if path.exists() else 0,
        'mtime': path.stat().st_mtime if path.exists() else 0,
    }

# 重复查询会使用缓存
info1 = get_file_info('large_file.dat')  # 实际查询
info2 = get_file_info('large_file.dat')  # 从缓存获取
```

### 3. 监控目录变化
```python
from pathlib import Path
import time

def watch_directory(directory, interval=1):
    """监控目录变化（简单实现）"""
    dir_path = Path(directory)
    known_files = {f: f.stat().st_mtime for f in dir_path.iterdir() if f.is_file()}
    
    while True:
        time.sleep(interval)
        current_files = {f: f.stat().st_mtime for f in dir_path.iterdir() if f.is_file()}
        
        # 检查新文件
        new_files = current_files.keys() - known_files.keys()
        for f in new_files:
            print(f'新增: {f.name}')
        
        # 检查修改的文件
        for f in current_files.keys() & known_files.keys():
            if current_files[f] != known_files[f]:
                print(f'修改: {f.name}')
        
        # 检查删除的文件
        deleted_files = known_files.keys() - current_files.keys()
        for f in deleted_files:
            print(f'删除: {f.name}')
        
        known_files = current_files

# 使用（需要Ctrl+C停止）
# watch_directory('.', interval=2)
```

## 📖 学习资源

1. **官方文档**
   - [pathlib — 面向对象的文件系统路径](https://docs.python.org/zh-cn/3/library/pathlib.html)
   - [os — 多种操作系统接口](https://docs.python.org/zh-cn/3/library/os.html)
   - [os.path — 常见路径操作](https://docs.python.org/zh-cn/3/library/os.path.html)

2. **实践建议**
   - 新项目一律使用 `pathlib`
   - 维护旧项目时，逐步将 `os.path` 替换为 `pathlib`
   - 编写跨平台工具时，特别注意路径分隔符和权限问题

3. **常见陷阱**
   - Windows 路径的驱动器盘符和反斜杠
   - 符号链接和硬链接的区别
   - 网络路径和UNC路径的处理
   - 文件权限和用户上下文

掌握了这些路径和目录操作技巧，你就能高效地处理各种文件系统任务了！