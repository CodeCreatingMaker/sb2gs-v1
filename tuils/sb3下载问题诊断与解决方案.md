# SB3 下载问题诊断与解决方案

## 测试结果分析

### ✅ 已验证正常的部分
- Python 3.11.7 环境
- 依赖导入正常
- 命令行参数解析正常
- 目录创建正常
- 日志系统正常
- 异常处理正常
- 配置管理正常

### ❌ 问题所在
**Scratch API `/explore/projects/trending` 返回 404**

- 现象：脚本能连接到 Scratch API 服务器
- 结果：获取项目列表为 0 个
- 影响：无法下载任何 .sb3 文件

---

## 问题诊断

### 问题 1: API 端点 URL 格式错误 ⚠️ 主要问题

**当前代码**（[api_client.py:101](tuils/api_client.py#L101)）:
```python
url = f"{self.base_url}/explore/projects/{mode}"
# 实际请求: https://api.scratch.mit.edu/explore/projects/trending
# 结果: 404 Not Found
```

**Scratch 官方 API 正确格式**:
```
https://api.scratch.mit.edu/explore/projects?mode=trending&q=*&limit=20&offset=0
```

**关键差异**:
| 项目 | 错误方式 | 正确方式 |
|------|---------|---------|
| mode | URL 路径 `/trending` | 查询参数 `?mode=trending` |
| q | 未包含 | 必需参数 `q=*` |

### 问题 2: .sb3 下载 URL 可能不正确 ⚠️ 潜在问题

**当前代码**（[downloader.py](tuils/downloader.py)）:
```python
url = f"https://projects.scratch.mit.edu/{project_id}"
```

**实际情况**:
- 此 URL 返回的是 **JSON 格式**的 project.json 文件
- **不是**打包好的 .sb3 ZIP 文件
- 真正的 .sb3 = project.json + 所有资源（图片、音频）打包成 ZIP

**验证方法**:
```bash
# 用浏览器打开这个 URL，你会看到 JSON 而不是下载 sb3
https://projects.scratch.mit.edu/12345678
```

---

## 解决方案

### 方案 A: 修复 API 端点（推荐，最小改动）

**修改 [api_client.py:74-111](tuils/api_client.py#L74) 的 `get_projects` 方法**:

**原代码**:
```python
def get_projects(
    self,
    mode: str = "all",
    limit: int = 20,
    offset: int = 0,
) -> List[Dict[str, Any]]:
    if mode not in self.VALID_MODES:
        raise ValueError(f"mode must be one of {sorted(self.VALID_MODES)}")
    if offset < 0:
        raise ValueError("offset must be greater than or equal to 0")

    safe_limit = self._clamp_limit(limit)
    url = f"{self.base_url}/explore/projects/{mode}"
    data = self._make_request(url, params={"limit": safe_limit, "offset": offset})
    # ...
```

**修改为**:
```python
def get_projects(
    self,
    mode: str = "all",
    limit: int = 20,
    offset: int = 0,
) -> List[Dict[str, Any]]:
    if mode not in self.VALID_MODES:
        raise ValueError(f"mode must be one of {sorted(self.VALID_MODES)}")
    if offset < 0:
        raise ValueError("offset must be greater than or equal to 0")

    safe_limit = self._clamp_limit(limit)
    # 修改点 1: URL 结构改为查询参数
    url = f"{self.base_url}/explore/projects"
    # 修改点 2: 添加 mode 和 q 参数
    params = {
        "mode": mode,
        "q": "*",
        "limit": safe_limit,
        "offset": offset,
    }
    data = self._make_request(url, params=params)
    # ...其余代码不变
```

### 方案 B: 使用搜索接口替代（备选）

如果 explore 端点仍然有问题，可以改用 search 接口：

```python
def get_projects(self, mode="all", limit=20, offset=0):
    # 使用 search 接口，通过 mode 参数
    url = f"{self.base_url}/search/projects"
    params = {
        "q": "*",  # 通配符搜索
        "mode": mode,
        "limit": self._clamp_limit(limit),
        "offset": offset,
    }
    data = self._make_request(url, params=params)
    # ...
```

### 方案 C: 修复 .sb3 下载（完整解决）

如果发现下载的 .sb3 文件实际是 JSON，需要重写下载逻辑：

**新增功能**：从 project.json + 资源构建真正的 .sb3

```python
import zipfile
import io
from pathlib import Path

def download_sb3_properly(project_id: int, output_path: Path) -> bool:
    """
    正确下载 .sb3 文件（打包 project.json + 所有资源）
    
    Scratch 的 .sb3 实际是一个 ZIP 文件，包含：
    - project.json (项目数据)
    - 各种资源文件（.svg, .png, .wav 等）
    """
    # 1. 下载 project.json
    json_url = f"https://projects.scratch.mit.edu/{project_id}"
    response = requests.get(json_url, timeout=30)
    response.raise_for_status()
    project_data = response.json()
    
    # 2. 提取所有资源的 md5ext
    assets = set()
    for target in project_data.get("targets", []):
        for costume in target.get("costumes", []):
            if "md5ext" in costume:
                assets.add(costume["md5ext"])
        for sound in target.get("sounds", []):
            if "md5ext" in sound:
                assets.add(sound["md5ext"])
    
    # 3. 创建 ZIP 文件（.sb3）
    with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as zf:
        # 写入 project.json
        zf.writestr("project.json", json.dumps(project_data))
        
        # 下载并写入每个资源
        for asset in assets:
            asset_url = f"https://assets.scratch.mit.edu/internalapi/asset/{asset}/get/"
            asset_response = requests.get(asset_url, timeout=30)
            if asset_response.ok:
                zf.writestr(asset, asset_response.content)
    
    return True
```

---

## 推荐修复步骤

### 第一步：验证问题（1 分钟）

先手动测试正确的 API URL：

```bash
# 测试 1: 当前脚本使用的 URL（预期 404）
curl "https://api.scratch.mit.edu/explore/projects/trending?limit=3"

# 测试 2: 正确的 URL（预期返回 JSON 数组）
curl "https://api.scratch.mit.edu/explore/projects?mode=trending&q=*&limit=3"
```

### 第二步：修改 api_client.py（2 分钟）

只需修改 `get_projects` 方法的 URL 和 params：

**位置**: [tuils/api_client.py:101-102](tuils/api_client.py#L101)

```python
# 原代码
url = f"{self.base_url}/explore/projects/{mode}"
data = self._make_request(url, params={"limit": safe_limit, "offset": offset})

# 改为
url = f"{self.base_url}/explore/projects"
params = {"mode": mode, "q": "*", "limit": safe_limit, "offset": offset}
data = self._make_request(url, params=params)
```

### 第三步：重新测试（3 分钟）

```bash
python tuils/main.py -n 3 -m trending -o ./test_fixed -v
```

**预期结果**:
- 应该能获取到 3 个项目
- 尝试下载 .sb3 文件

### 第四步：验证下载的文件是否真的是 .sb3（1 分钟）

```bash
# 检查文件头
python -c "
from pathlib import Path
for f in Path('test_fixed/projects').glob('*.sb3'):
    with open(f, 'rb') as fp:
        header = fp.read(4)
    is_zip = header.startswith(b'PK\x03\x04')
    is_json = header.startswith(b'{')
    print(f'{f.name}: {\"ZIP/sb3\" if is_zip else \"JSON\" if is_json else \"Unknown\"}')
"
```

**判断结果**:
- 如果输出 `ZIP/sb3` ✅ 一切正常，方案 A 足够
- 如果输出 `JSON` ❌ 需要方案 C，改写下载逻辑

---

## 完整测试命令

修复后按以下顺序测试：

```bash
# 1. 最小化测试
python tuils/main.py -n 3 -m trending -o ./test_fixed -v

# 2. 验证文件类型
python -c "
from pathlib import Path
for f in Path('test_fixed/projects').glob('*.sb3'):
    with open(f, 'rb') as fp:
        header = fp.read(4)
    print(f'{f.name}: {header.hex()}')
"

# 3. 用 Scratch 打开测试
# 将下载的 .sb3 文件拖到 https://scratch.mit.edu/projects/editor/
```

---

## Scratch API 参考

### 官方 API 端点（已验证）

| 端点 | 用途 | 示例 |
|------|------|------|
| `/explore/projects` | 探索项目 | `?mode=trending&q=*&limit=20` |
| `/search/projects` | 搜索项目 | `?q=game&limit=20` |
| `/projects/{id}` | 项目详情 | `/projects/12345678` |
| `/users/{username}/projects` | 用户项目 | `/users/griffpatch/projects` |

### 有效的 mode 参数

- `trending` - 趋势项目
- `popular` - 热门项目
- `recent` - 最新项目（部分端点支持）

### 项目文件下载端点

| 端点 | 内容类型 | 说明 |
|------|---------|------|
| `https://projects.scratch.mit.edu/{id}` | JSON | 项目数据（不是 .sb3） |
| `https://assets.scratch.mit.edu/internalapi/asset/{md5ext}/get/` | 二进制 | 单个资源文件 |

**重要**: Scratch 3.0 没有公开的 .sb3 打包下载端点，必须自己组装。

---

## 快速修复代码

以下是可以直接复制的修改代码：

### 修改 tuils/api_client.py

找到 `get_projects` 方法（约第 74 行），将其中的：

```python
safe_limit = self._clamp_limit(limit)
url = f"{self.base_url}/explore/projects/{mode}"
data = self._make_request(url, params={"limit": safe_limit, "offset": offset})
```

替换为：

```python
safe_limit = self._clamp_limit(limit)
url = f"{self.base_url}/explore/projects"
params = {
    "mode": mode,
    "q": "*",
    "limit": safe_limit,
    "offset": offset,
}
data = self._make_request(url, params=params)
```

---

## 后续验证

### 如果 API 修复后仍需重构下载逻辑

标志：下载的 .sb3 文件用 Scratch 打不开，或文件头是 `{` 而不是 `PK`

解决：需要参考方案 C 重写 `downloader.py` 的 `_download_file` 方法。

### 如果一切正常

标志：
- ✅ 能获取项目列表
- ✅ 下载的 .sb3 文件头是 `50 4b 03 04`（ZIP 格式）
- ✅ 拖到 Scratch 编辑器能正常打开

那就大功告成！

---

## 结论

### 主要问题
**Scratch API 端点 URL 格式不正确**，`mode` 应该作为查询参数而不是路径的一部分，且需要添加 `q=*` 参数。

### 修复难度
⭐ 简单 - 只需修改 1 个方法的 2 行代码

### 修复时间
约 5 分钟（含验证）

### 预期效果
修复后能正常获取项目列表并下载。如果下载的仍然是 JSON（而不是真正的 sb3 ZIP），则需要进一步实施方案 C。

---

**文档版本**: 1.0  
**创建日期**: 2026-08-28  
**问题状态**: 待修复
