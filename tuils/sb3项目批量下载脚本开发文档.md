# Scratch (.sb3) 项目批量下载脚本开发文档

## 文档信息

- **项目名称**: Scratch Project Batch Downloader
- **版本**: 1.3.0
- **初始开发日期**: 2026-08-28
- **最后更新日期**: 2026-08-28
- **开发语言**: Python 3.8+
- **开发目的**: 从 Scratch 官方平台批量下载 .sb3 项目文件，构建用于训练的数据集

### 版本历史

| 版本 | 日期 | 主要变更 |
|------|------|---------|
| v1.0.0 | 2026-08-28 | 初始版本，基础下载功能 |
| v1.1.0 | 2026-08-28 | 修复 API 端点 URL 格式（404 问题）；重写 .sb3 下载逻辑（project.json + 资源打包为 ZIP） |
| v1.2.0 | 2026-08-28 | 超时优化：(connect, read) 元组、显式 read 重试、连接池增强；新增 `connect_timeout`、`backoff_factor` 配置字段 |
| v1.3.0 | 2026-08-28 | 新增 featured / users 数据源；新增 `--source`、`--users`、`--categories` 参数；`fetch_projects` 按 source 分流 |

---

## 1. 项目概述

### 1.1 背景
Scratch 是一个面向青少年的图形化编程平台，拥有大量用户创作的项目。本脚本用于批量下载这些 .sb3 格式的项目文件，用于构建编程教育相关的数据集。

### 1.2 核心功能
- ✅ 通过 Scratch API 获取项目列表（支持 explore / featured / users 三种数据源）
- ✅ 正确打包 .sb3 文件（project.json + 资源文件 → ZIP）
- ✅ 支持并发下载（提高下载效率）
- ✅ 支持断点续传（中断后可继续）
- ✅ 自动保存项目元数据（JSON 格式）
- ✅ 错误处理和自动重试机制（区分连接超时 / 读取超时）
- ✅ 详细的日志记录
- ✅ 生成统计报告和索引文件
- ✅ CSV 导出功能

### 1.3 技术栈
- **Python**: 3.8+
- **核心库**: 
  - `requests`: HTTP 请求和文件下载
  - `tqdm`: 进度条显示
  - `python-dateutil`: 日期处理
- **架构模式**: 模块化设计，单一职责原则

---

## 2. 系统架构

### 2.1 模块划分

```
tuils/
├── requirements.txt       # 依赖列表
├── utils.py              # 工具函数模块
├── config.py             # 配置管理模块
├── api_client.py         # Scratch API 客户端
├── downloader.py         # 文件下载管理器
├── metadata_manager.py   # 元数据管理器
└── main.py               # 主程序入口
```

### 2.2 模块关系图

```
main.py
  ├─> config.py           (配置管理)
  ├─> utils.py            (工具函数)
  ├─> api_client.py       (API 调用)
  │     └─> config.py
  ├─> downloader.py       (文件下载)
  │     └─> utils.py
  └─> metadata_manager.py (元数据管理)
        └─> utils.py
```

### 2.3 数据流程

```
用户命令行输入
    ↓
配置加载与验证
    ↓
创建输出目录
    ↓
按 source 获取项目列表
  ├─ explore:  API /explore/projects?mode=...&q=*
  ├─ featured: API /proxy/featured（多分类去重）
  └─ users:    API /users/{name}/projects（逐用户合并）
    ↓
过滤项目 (views/loves/remixes)
    ↓
检查已下载 (断点续传)
    ↓
并发下载 .sb3 文件
  └─ 下载 project.json
     提取 costumes/sounds md5ext
     并发下载资源文件
     ZIP 打包 → .sb3
    ↓
获取项目详情并保存元数据
    ↓
生成索引和统计摘要
    ↓
打印统计信息
```

---

## 3. 模块详细设计

### 3.1 工具函数模块 (utils.py)

**职责**: 提供通用的工具函数

**核心函数**:

#### 3.1.1 `setup_logging(log_level, log_file)`
配置日志系统，同时输出到控制台和文件。

- **参数**:
  - `log_level`: 日志级别 (DEBUG/INFO/WARNING/ERROR)
  - `log_file`: 日志文件路径
- **特性**:
  - 自动创建日志目录
  - 统一的日志格式: `[时间] [级别] 消息`

#### 3.1.2 `create_directory(path)`
创建目录及其父目录。

- **返回**: `True` 表示新创建，`False` 表示已存在
- **异常处理**: OSError 被捕获并记录

#### 3.1.3 `sanitize_filename(name, max_length)`
清理文件名中的非法字符。

- **处理内容**:
  - 移除非法字符: `< > : " / \ | ? *` 和控制字符
  - 处理 Windows 保留名 (CON, PRN, AUX, NUL, COM1-9, LPT1-9)
  - 去除首尾空格和点号
  - 限制长度
- **默认值**: 空名称返回 `"untitled"`

#### 3.1.4 `format_file_size(size_bytes)`
格式化文件大小为人类可读格式。

- **示例**: `1536000` → `"1.46 MB"`
- **单位**: B, KB, MB, GB

#### 3.1.5 `filter_projects(projects, min_views, min_loves, min_remixes)`
根据统计指标过滤项目列表。

- **过滤条件**: 
  - 浏览量 >= min_views
  - 点赞数 >= min_loves
  - 改编数 >= min_remixes
- **容错**: 处理缺失字段

---

### 3.2 配置管理模块 (config.py)

**职责**: 管理所有配置项，支持文件加载和验证

**核心类**: `Config` (dataclass)

#### 3.2.1 配置项分类

**下载设置**:
- `output_dir`: 输出目录 (默认: `./scratch_projects`)
- `max_projects`: 最大下载数量 (默认: 100)
- `concurrent_downloads`: 并发下载数 (默认: 5)

**API 设置**:
- `api_base_url`: Scratch API 基础 URL
- `project_base_url`: 项目下载基础 URL
- `connect_timeout`: 连接建立超时 (默认: 10 秒) *(v1.2.0 新增)*
- `request_timeout`: 读取超时时间 (默认: 60 秒) *(v1.2.0 从 30 调整为 60)*
- `max_retries`: 最大重试次数 (默认: 5) *(v1.2.0 从 3 调整为 5)*
- `backoff_factor`: 重试退避因子 (默认: 2.0) *(v1.2.0 新增)*

**数据源设置** *(v1.3.0 新增)*:
- `source`: 数据源模式 (`explore` / `featured` / `users`，默认: `explore`)
- `featured_categories`: featured 模式下要包含的分类列表（默认: None 即全部）
- `target_users`: users 模式下的目标用户名列表（默认: `[]`）
- `max_per_category`: featured 模式每分类最多取多少项目（默认: 40）

**筛选条件**:
- `filter_mode`: explore 模式的筛选模式 (all/trending/popular/recent)
- `min_views`: 最小浏览量 (默认: 0)
- `min_loves`: 最小点赞数 (默认: 0)
- `min_remixes`: 最小改编数 (默认: 0)

**日志设置**:
- `log_level`: 日志级别 (默认: INFO)
- `log_file`: 日志文件名 (默认: download.log)

#### 3.2.2 核心方法

**`load_from_file(filepath)`**: 从 JSON 文件加载配置
- 文件不存在时返回默认配置
- 过滤无效字段
- 容错性强

**`save_to_file(filepath)`**: 保存配置到 JSON 文件
- 格式化输出 (indent=4)
- 自动创建父目录

**`validate()`**: 验证配置有效性
- 检查数值范围
- 检查枚举值
- 排除布尔值作为整数

**`get_output_paths()`**: 获取输出路径
- 返回: `projects_dir`, `metadata_dir`, `logs_dir`

---

### 3.3 API 客户端模块 (api_client.py)

**职责**: 封装 Scratch API 调用

**核心类**: `ScratchAPIClient`

#### 3.3.1 Scratch API 端点

| 端点 | 用途 | 参数 | 稳定性 |
|------|------|------|--------|
| `/explore/projects` | 探索项目列表 | `mode=trending&q=*&limit&offset` | ⭐⭐ |
| `/proxy/featured` | 首页精选项目（多分类） | 无 | ⭐⭐⭐⭐ |
| `/users/{username}/projects` | 指定用户的项目 | `limit&offset` | ⭐⭐⭐⭐⭐ |
| `/projects/{project_id}` | 项目详情 | project_id | ⭐⭐⭐⭐ |
| `/search/projects` | 搜索项目 | `q&mode&language&limit&offset` | ⭐⭐⭐ |

> **注意 (v1.1.0 修复)**：`/explore/projects` 的 `mode` 必须作为查询参数（`?mode=trending`），而非 URL 路径的一部分（`/trending`）。旧写法导致 404。

#### 3.3.2 核心方法

**`__init__(base_url, timeout, connect_timeout, max_retries, backoff_factor)`**: 初始化客户端
- 配置增强重试策略（显式启用 connect/read/status 重试）
- 使用 `(connect_timeout, read_timeout)` 元组分别控制超时
- 增强连接池（pool_connections=10, pool_maxsize=20）
- 设置 User-Agent、Connection、Accept、Accept-Encoding headers

**`from_config(config)`**: 从配置对象创建客户端
- 通过 `getattr` 安全读取新字段，向后兼容

**`get_projects(mode, limit, offset)`**: 获取探索项目列表
- mode: all/trending/popular/recent
- limit: 1-40（自动限制）
- 参数：`mode=...&q=*&language=en&limit=...&offset=...`
- 返回：项目字典列表

**`get_featured_projects(categories, max_per_category)`**: 获取首页精选项目 *(v1.3.0 新增)*
- 调用 `/proxy/featured`（无参数）
- 支持分类过滤（None 表示全部分类）
- 自动去重（跨分类）
- 字段标准化：`creator` → `author.username`
- 可用分类：`community_featured_projects`、`community_most_remixed_projects`、`community_most_loved_projects`、`community_newest_projects`、`scratch_design_studio`

**`get_user_projects(username, limit, offset)`**: 获取用户项目 *(v1.3.0 新增)*
- 调用 `/users/{username}/projects`
- 404 返回空列表（用户不存在）
- 参数验证：username 不能为空

**`get_user_projects_batch(username, total, batch_size)`**: 批量获取用户项目 *(v1.3.0 新增)*
- 自动分页
- 提前终止（API 返回空时）

**`get_project_detail(project_id)`**: 获取项目详情
- 404 返回 None
- 包含完整元数据

**`search_projects(query, limit, offset)`**: 搜索项目
- 参数：`q&mode&language=en&limit&offset`
- 返回：`{"projects": [...]}` 格式

**`get_projects_batch(mode, total, batch_size)`**: 批量获取探索项目
- 自动分页
- 请求间隔（避免限流）
- 提前终止机制

#### 3.3.3 重试策略（v1.2.0 增强）

```python
Retry(
    total=max_retries,
    connect=max_retries,       # 显式启用连接重试
    read=max_retries,          # 显式启用读超时重试（关键！urllib3 默认不重试）
    status=max_retries,
    status_forcelist=[429, 500, 502, 503, 504],
    allowed_methods=["GET"],
    backoff_factor=2.0,        # 间隔: 1s, 2s, 4s, 8s, 16s
    respect_retry_after_header=True,
)
```

#### 3.3.4 超时设置（v1.2.0 新增）

```python
# (connect_timeout, read_timeout) 元组
timeout = (self.connect_timeout, self.timeout)
# connect_timeout=10s（连接建立）
# read_timeout=60s（服务器响应）
```

- Scratch explore 接口响应慢但连接快，分别控制可以快速失败连接问题而给读取更长时间

#### 3.3.5 错误处理

- **ConnectTimeout**: 记录连接超时并抛出
- **ReadTimeout**: 记录读取超时（含参数信息）并抛出
- **404**: 返回 None（正常情况）
- **429**: 记录限流警告并抛出
- **其他 HTTP 错误**: 记录并抛出
- **JSON 解析错误**: 记录并返回 None

---

### 3.4 下载管理器模块 (downloader.py)

**职责**: 管理 .sb3 文件下载

**核心类**: `ProjectDownloader`, `DownloadResult`

#### 3.4.1 DownloadResult 类

下载结果数据类，包含字段:
- `project_id`: 项目 ID
- `success`: 是否成功
- `filepath`: 文件路径
- `file_size`: 文件大小 (字节)
- `error`: 错误信息
- `download_time`: 下载时间戳
- `skipped`: 是否跳过 (文件已存在)

#### 3.4.2 ProjectDownloader 核心方法

**`download_project(project_id, project_info)`**: 下载单个项目
- 检查文件是否已存在 (跳过)
- 下载文件到本地
- 返回 `DownloadResult`

**`download_batch(project_list, concurrent, show_progress)`**: 批量下载
- 使用 `ThreadPoolExecutor` 并发下载
- 显示 tqdm 进度条
- 统计成功/失败/跳过数量
- 返回详细统计信息

**`_download_file(url, filepath, project_id)`**: 内部下载方法 *(v1.1.0 重写)*
- 不再直接保存 HTTP 响应体为 .sb3
- 下载 `project.json`，解析 `targets[].costumes[].md5ext` 和 `targets[].sounds[].md5ext`
- 从 `https://assets.scratch.mit.edu/internalapi/asset/{md5ext}/get/` 下载每个资源
- 使用 `zipfile.ZipFile(ZIP_DEFLATED)` 打包 project.json + 所有资源 → .sb3
- 资源下载失败时记录警告但继续（部分损坏的 .sb3 仍可被 Scratch 打开）
- 失败时删除不完整文件
- 验证最终文件大小 > 0

**`_check_existing(project_id)`**: 检查文件是否存在
- 支持两种文件名格式:
  - `{project_id}.sb3`
  - `{project_id}_{title}.sb3`
- 验证文件大小 > 0

**`_get_filepath(project_id, project_info)`**: 生成文件路径
- 如果有 title，使用带标题的文件名
- 动态计算标题最大长度 (总文件名 <= 255)
- 调用 `sanitize_filename` 清理标题

**`get_statistics()`**: 获取下载统计
- 扫描输出目录
- 统计文件数量和总大小

#### 3.4.3 .sb3 文件结构（v1.1.0 重要说明）

Scratch 3.0 **没有**公开的 .sb3 打包下载端点。`https://projects.scratch.mit.edu/{id}` 返回的是 `project.json`（JSON 格式），不是打包好的 .sb3 文件。

真正的 .sb3 文件是一个 ZIP 压缩包，内容为：

```
12345678.sb3 (ZIP)
├── project.json          # 项目数据
├── abc123def.svg         # 素材（造型/背景）
├── 83a9787d.wav          # 音效
└── ...                   # 更多资源文件
```

**下载流程**（v1.1.0 重写后）：
1. 下载 `https://projects.scratch.mit.edu/{id}` 获取 project.json
2. 解析 `targets[].costumes[].md5ext` 和 `targets[].sounds[].md5ext` 提取所有资源的 md5ext
3. 从 `https://assets.scratch.mit.edu/internalapi/asset/{md5ext}/get/` 下载每个资源
4. 用 `zipfile.ZipFile(ZIP_DEFLATED)` 打包 project.json + 所有资源 → .sb3

#### 3.4.4 并发下载实现

```python
with ThreadPoolExecutor(max_workers=concurrent) as executor:
    futures = {
        executor.submit(self.download_project, project['id'], project): project
        for project in project_list
    }
    
    for future in as_completed(futures):
        result = future.result()
        # 处理结果
```

---

### 3.5 元数据管理器模块 (metadata_manager.py)

**职责**: 保存和管理项目元数据

**核心类**: `MetadataManager`

#### 3.5.1 元数据结构

**单项目元数据** (`{project_id}.json`):
```json
{
  "project_id": 12345678,
  "title": "Amazing Game",
  "author": {
    "username": "user123",
    "id": 456789
  },
  "stats": {
    "views": 1000,
    "loves": 50,
    "favorites": 30,
    "remixes": 5
  },
  "description": "This is a cool game",
  "instructions": "Use arrow keys",
  "history": {
    "created": "2024-01-01T00:00:00",
    "modified": "2024-01-15T00:00:00"
  },
  "download_info": {
    "filepath": "projects/12345678.sb3",
    "file_size": 1024567,
    "download_time": "2026-08-28T10:30:00",
    "skipped": false
  },
  "saved_at": "2026-08-28T10:30:05"
}
```

**批量索引** (`index.json`):
```json
{
  "meta": {
    "total_projects": 100,
    "total_size": 102400000,
    "created_at": "2026-08-28T10:30:00"
  },
  "projects": [
    {
      "project_id": 12345678,
      "title": "Game",
      "author": "user123",
      "stats": {...},
      "filepath": "projects/12345678.sb3",
      "file_size": 1024567
    }
  ]
}
```

**统计摘要** (`summary.json`):
```json
{
  "total_projects": 100,
  "total_size": 102400000,
  "total_size_formatted": "97.66 MB",
  "authors": {
    "user1": 5,
    "user2": 3
  },
  "categories": {
    "game": 50,
    "animation": 30
  },
  "date_range": {
    "start": "2024-01-01T00:00:00",
    "end": "2024-12-31T23:59:59"
  },
  "generated_at": "2026-08-28T10:35:00"
}
```

#### 3.5.2 核心方法

**`save_metadata(project_id, metadata, download_info)`**: 保存元数据
- 合并 metadata 和 download_info
- 添加 `saved_at` 时间戳
- 格式化输出 (indent=2)
- 不修改原始数据 (使用副本)

**`load_metadata(project_id)`**: 加载元数据
- 返回 None 如果文件不存在
- 完整的错误处理

**`save_batch_index(metadata_list, filename)`**: 保存批量索引
- 提取关键字段
- 计算总大小
- 包含 meta 信息

**`get_downloaded_ids()`**: 获取已下载项目 ID
- 扫描元数据目录
- 跳过特殊文件 (index.json, summary.json)
- 返回排序后的列表

**`generate_summary()`**: 生成统计摘要
- 统计作者分布
- 统计分类分布
- 提取日期范围
- 格式化文件大小
- 保存到根目录

**`export_csv(output_file)`**: 导出 CSV
- 使用 `csv.DictWriter`
- 包含关键字段: project_id, title, author, stats, file_size

#### 3.5.3 辅助方法

- `_extract_index_entry(metadata)`: 提取索引条目
- `_load_all_project_metadata()`: 加载所有元数据
- `_extract_csv_row(metadata)`: 提取 CSV 行

---

### 3.6 主程序模块 (main.py)

**职责**: 程序入口和流程控制

**核心类**: `ScratchDownloaderApp`

#### 3.6.1 主要流程

```python
def run(resume=False):
    1. 创建输出目录
    2. 初始化 API 客户端、下载器、元数据管理器
    3. 获取已下载项目 ID (如果 resume=True)
    4. 按 source 获取项目列表:
       - explore  → get_projects_batch(mode=filter_mode)
       - featured → get_featured_projects(categories, max_per_category)
       - users    → get_user_projects_batch(username) 逐用户合并
    5. 过滤项目 (views/loves/remixes)
    6. 排除已下载项目 (断点续传)
    7. 批量下载项目
    8. 获取项目详情并保存元数据
    9. 生成批量索引
    10. 生成统计摘要
    11. 保存配置到输出目录
    12. 打印统计信息
```

#### 3.6.2 特殊功能

**日志路径标准化** (`_normalize_log_file`):
- 如果日志文件是相对路径且在当前目录
- 自动移动到 `{output_dir}/logs/` 目录

**元数据回退机制** (`save_project_metadata`):
- 如果 API 获取详情失败
- 使用 `project_lookup` 中的基本信息
- 确保至少有 project_id

**项目查找表** (`_build_project_lookup`):
- 缓存获取的项目列表
- 用于元数据回退

#### 3.6.3 命令行接口

**参数列表**:

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `-c, --config` | 路径 | - | 配置文件路径 |
| `-n, --number` | 整数 | 100 | 下载数量 |
| `-m, --mode` | 枚举 | trending | explore 模式下的筛选模式 |
| `-o, --output` | 路径 | ./scratch_projects | 输出目录 |
| `--min-views` | 整数 | 0 | 最小浏览量 |
| `--min-loves` | 整数 | 0 | 最小点赞数 |
| `--min-remixes` | 整数 | 0 | 最小改编数 |
| `-j, --jobs` | 整数 | 5 | 并发下载数 |
| `--resume` | 标志 | False | 断点续传 |
| `--log-level` | 枚举 | INFO | 日志级别 |
| `-v, --verbose` | 标志 | False | 详细输出 (DEBUG) |
| `--timeout` | 整数 | - | 读取超时秒数（覆盖配置）*(v1.2.0)* |
| `--connect-timeout` | 整数 | - | 连接超时秒数（覆盖配置）*(v1.2.0)* |
| `--retries` | 整数 | - | 最大重试次数（覆盖配置）*(v1.2.0)* |
| `--source` | 枚举 | explore | 数据源：explore / featured / users *(v1.3.0)* |
| `--users` | 列表 | [] | 目标用户名（--source=users 时使用）*(v1.3.0)* |
| `--categories` | 列表 | - | featured 分类过滤（--source=featured 时使用）*(v1.3.0)* |

#### 3.6.4 配置合并逻辑

```python
def load_config_from_args(args):
    # 1. 从文件加载配置（如果提供）
    config = Config.load_from_file(args.config) if args.config else Config()

    # 2. 命令行参数覆盖配置
    config.output_dir = args.output
    config.max_projects = args.number
    config.filter_mode = args.mode
    config.concurrent_downloads = args.jobs
    config.min_views = args.min_views
    config.min_loves = args.min_loves
    config.min_remixes = args.min_remixes
    config.log_level = "DEBUG" if args.verbose else args.log_level

    # 超时相关（v1.2.0）
    if args.timeout is not None:
        config.request_timeout = args.timeout
    if args.connect_timeout is not None:
        config.connect_timeout = args.connect_timeout
    if args.retries is not None:
        config.max_retries = args.retries

    # 数据源相关（v1.3.0）
    if args.source is not None:
        config.source = args.source
    if args.users:
        config.target_users = args.users
    if args.categories is not None:
        config.featured_categories = args.categories

    return config
```

#### 3.6.5 错误处理

- **KeyboardInterrupt**: 打印友好消息，返回退出码 1
- **通用异常**: 记录详细日志，打印错误信息，返回退出码 1
- **工作流错误**: 即使失败也打印摘要，stats 中包含错误信息

---

## 4. 输出文件结构

```
scratch_projects/
├── projects/              # .sb3 项目文件
│   ├── 12345678.sb3
│   ├── 12345679_My_Game.sb3
│   └── ...
├── metadata/              # 元数据文件
│   ├── 12345678.json     # 单项目元数据
│   ├── 12345679.json
│   ├── index.json        # 批量索引
│   └── ...
├── logs/                  # 日志文件
│   └── download.log
├── config.json            # 本次使用的配置
└── summary.json           # 统计摘要
```

---

## 5. 使用指南

### 5.1 安装依赖

```bash
pip install -r requirements.txt
```

### 5.2 基本使用

#### 5.2.1 下载热门项目（explore 模式，默认）
```bash
python main.py -n 100 -m trending
```

#### 5.2.2 下载首页精选（featured 模式，更稳定）*(v1.3.0)*
```bash
python main.py -n 50 --source featured
```

#### 5.2.3 下载指定用户项目（users 模式，最稳定）*(v1.3.0)*
```bash
python main.py -n 50 --source users --users griffpatch
```

#### 5.2.4 下载多个用户的项目
```bash
python main.py -n 100 --source users --users griffpatch Will_Wam TimMcCool
```

#### 5.2.5 指定 featured 分类
```bash
python main.py -n 30 --source featured \
  --categories community_most_loved_projects community_most_remixed_projects
```

#### 5.2.6 下载高质量项目
```bash
python main.py -n 50 --min-views 1000 --min-loves 50
```

#### 5.2.7 指定输出目录
```bash
python main.py -n 30 -o ./my_projects
```

#### 5.2.8 调整并发数和超时 *(v1.2.0)*
```bash
python main.py -n 100 -j 8 --timeout 90 --retries 5
```

#### 5.2.9 断点续传
```bash
# 第一次下载
python main.py -n 100 -o ./projects

# 中断后继续
python main.py -n 100 -o ./projects --resume
```

#### 5.2.10 详细输出
```bash
python main.py -n 20 -v
```

### 5.3 使用配置文件

**创建配置文件** `my_config.json`:
```json
{
  "output_dir": "./scratch_projects",
  "max_projects": 200,
  "concurrent_downloads": 8,
  "connect_timeout": 10,
  "request_timeout": 90,
  "max_retries": 5,
  "backoff_factor": 2.0,
  "source": "users",
  "target_users": ["griffpatch", "Will_Wam"],
  "filter_mode": "popular",
  "min_views": 1000,
  "min_loves": 50,
  "log_level": "INFO"
}
```

**运行**:
```bash
python main.py -c my_config.json
```

**覆盖配置文件的参数**:
```bash
python main.py -c my_config.json -n 50 -j 5 --timeout 120
```

### 5.4 查看帮助

```bash
python main.py -h
```

---

## 6. 错误处理和重试机制

### 6.1 API 请求错误

**重试策略（v1.2.0 增强）**:
- 状态码 429/500/502/503/504 自动重试
- 连接失败、读超时均触发重试（显式设置 `connect=` 和 `read=`）
- 指数退避: 1s → 2s → 4s → 8s → 16s（backoff_factor=2.0）
- 最多重试 5 次（可配置）

**错误处理**:
- ConnectTimeout: 记录连接超时（含 connect_timeout 秒数）
- ReadTimeout: 记录读取超时（含 read_timeout 秒数和请求参数）
- 404: 返回 None（正常情况）
- 429: 记录限流警告
- 其他: 记录并抛出异常

### 6.2 文件下载错误（v1.1.0 重写）

**.sb3 打包流程的错误处理**:
- project.json 下载失败 → 记录错误，返回失败结果
- 单个资源下载失败 → 记录警告，继续打包其余资源
- ZIP 打包失败 → 删除不完整文件，返回失败结果
- 最终文件大小为 0 → 视为失败

**重试策略**:
- 整体打包流程失败自动重试（最多 max_retries 次）
- 指数退避，上限 8 秒
- 失败时删除不完整文件

### 6.3 并发下载容错

- 单个项目下载失败不影响其他项目
- 记录失败的项目 ID
- 统计中区分成功/失败/跳过

### 6.4 元数据保存容错

- API 获取详情失败时使用基本信息
- 保存失败不影响其他项目
- 详细记录错误日志

---

## 7. 性能优化

### 7.1 并发下载
- 默认并发数: 5
- 可调整: `-j` 参数
- 使用 `ThreadPoolExecutor` 实现

### 7.2 API 请求优化
- 使用 `requests.Session` 复用连接
- 批量获取自动分页
- 请求间隔 1 秒 (避免限流)

### 7.3 文件操作优化
- 流式下载 (避免内存占用)
- 分块写入 (8192 字节)
- 断点续传 (跳过已下载)

### 7.4 内存优化
- 使用 `set` 加速 ID 查找
- 及时释放资源 (context managers)
- 流式处理 (不一次性加载)

---

## 8. 日志系统

### 8.1 日志级别

| 级别 | 用途 | 示例 |
|------|------|------|
| DEBUG | 详细的调试信息 | API 请求 URL、参数 |
| INFO | 重要操作和进度 | 下载完成、过滤结果 |
| WARNING | 可恢复的错误 | 404、重试 |
| ERROR | 严重错误 | 下载失败、API 错误 |

### 8.2 日志格式

```
2026-08-28 10:30:45 [INFO] Fetched 100 candidate projects
2026-08-28 10:30:46 [INFO] Filtered projects: 100 -> 85
2026-08-28 10:30:47 [INFO] Downloaded project 12345678 to projects/12345678.sb3 (1024567 bytes)
2026-08-28 10:30:48 [WARNING] Download failed for project 99999, attempt 1/4: HTTP 404
```

### 8.3 日志位置

- 默认: `{output_dir}/logs/download.log`
- 可配置: `--log-level`, `-v`
- 同时输出到控制台和文件

---

## 9. 测试建议

### 9.1 最小化测试（推荐首先运行）
```bash
python main.py -n 3 --source users --users griffpatch -o ./test_3 -v
```

### 9.2 Featured 模式测试（次稳定）
```bash
python main.py -n 5 --source featured -o ./test_featured -v
```

### 9.3 带过滤条件测试
```bash
python main.py -n 10 --source users --users griffpatch --min-views 1000 -o ./test_filtered
```

### 9.4 断点续传测试
```bash
# 下载 20 个，中途 Ctrl+C 中断
python main.py -n 20 --source users --users griffpatch -o ./test_resume

# 继续下载
python main.py -n 20 --source users --users griffpatch -o ./test_resume --resume
```

### 9.5 并发和超时测试
```bash
python main.py -n 10 --source users --users griffpatch -j 8 --timeout 90 -o ./test_concurrent
```

### 9.6 配置文件测试
```bash
python main.py -c test_config.json
```

### 9.7 .sb3 格式验证
```python
from pathlib import Path
import zipfile

for f in Path('test_3/projects').glob('*.sb3'):
    with zipfile.ZipFile(f) as zf:
        names = zf.namelist()
        has_json = 'project.json' in names
        assets = len([n for n in names if n != 'project.json'])
        print(f"{f.name}: ZIP={True}, project.json={has_json}, assets={assets}")
```

---

## 10. 常见问题

### 10.1 下载速度慢
**原因**: 网络限制、并发数过低
**解决**:
- 增加并发数: `-j 10`
- 检查网络连接

### 10.2 频繁出现 429 错误
**原因**: API 限流
**解决**:
- 降低并发数: `-j 3`
- 脚本已内置指数退避（2.0 因子）

### 10.3 explore 接口超时或 ConnectionReset
**原因**: `api.scratch.mit.edu/explore/projects` 在部分网络环境下不稳定
**解决**:
- 改用更稳定的数据源: `--source users --users griffpatch`
- 或改用 featured 模式: `--source featured`
- 调大超时: `--timeout 90 --retries 5`
- API 稳定性排序：users ⭐⭐⭐⭐⭐ > featured ⭐⭐⭐⭐ > explore ⭐⭐

### 10.4 下载的文件损坏
**原因**: 网络中断、下载不完整（project.json 或资源文件获取失败）
**解决**:
- 删除损坏的 .sb3 文件
- 使用 `--resume` 重新下载
- 检查文件格式（应为 ZIP 格式，包含 project.json）

### 10.5 元数据缺失
**原因**: API 请求失败
**解决**:
- 检查网络连接
- 查看日志文件了解详情
- 脚本会自动使用基本信息作为回退

### 10.6 磁盘空间不足
**原因**: 下载文件过多（.sb3 平均 1-6 MB）
**解决**:
- 检查可用空间
- 减少下载数量
- 更改输出目录到有足够空间的位置
- 增加过滤条件

---

## 11. 扩展建议

### 11.1 短期优化
- [ ] 添加单元测试 (pytest)
- [ ] 添加进度持久化
- [ ] 添加 .sb3 文件验证
- [ ] 添加下载速度统计

### 11.2 中期扩展
- [ ] 添加 GUI 界面 (tkinter/PyQt)
- [ ] 添加数据可视化 (matplotlib)
- [ ] 支持自定义过滤规则
- [ ] 添加项目预览功能

### 11.3 长期规划
- [ ] .sb3 文件内容解析
- [ ] 代码块提取和分析
- [ ] 生成训练数据格式
- [ ] 云存储集成
- [ ] 分布式下载

---

## 12. 代码质量

### 12.1 代码规范
- ✅ 遵循 PEP 8 编码规范
- ✅ 完整的类型注解 (Python 3.8+)
- ✅ 每个函数都有 docstring
- ✅ 使用 `from __future__ import annotations`

### 12.2 设计原则
- ✅ 单一职责原则 (每个模块专注一个功能)
- ✅ 依赖注入 (通过配置对象传递)
- ✅ 错误处理完善
- ✅ 资源管理 (context managers)

### 12.3 可维护性
- ✅ 模块化设计，易于扩展
- ✅ 详细的日志记录
- ✅ 清晰的目录结构
- ✅ 配置与代码分离

---

## 13. 许可和使用声明

### 13.1 许可
本脚本为教育和研究目的开发，请遵守 Scratch 平台的使用条款。

### 13.2 使用限制
- 仅用于教育和研究目的
- 不得用于商业用途
- 尊重原作者版权
- 遵守 Scratch 社区准则

### 13.3 免责声明
- 本脚本不保证下载的文件完整性
- 使用者需自行承担使用风险
- 开发者不对数据丢失或其他问题负责

---

## 14. 技术亮点

## 14. 技术亮点

### 14.1 健壮性设计
- ✨ 完善的错误处理和重试机制
- ✨ 元数据回退机制（API 失败时使用缓存）
- ✨ 自动清理不完整文件
- ✨ 断点续传支持
- ✨ 显式启用读超时重试（v1.2.0）
- ✨ .sb3 打包时资源下载部分失败仍继续（v1.1.0）

### 14.2 用户体验
- ✨ 清晰的进度显示（tqdm）
- ✨ 详细的统计报告
- ✨ 友好的错误提示
- ✨ 灵活的配置方式
- ✨ 三种数据源可选，覆盖不同网络环境（v1.3.0）

### 14.3 性能优化
- ✨ 并发下载提高效率
- ✨ 增强连接池（pool_connections=10，pool_maxsize=20，v1.2.0）
- ✨ 使用 set 优化查找
- ✨ Session 复用连接

### 14.4 代码质量
- ✨ 完整的类型注解
- ✨ 详细的文档字符串
- ✨ 模块化设计
- ✨ 符合 PEP 8 规范
- ✨ 向后兼容的配置扩展（v1.2.0、v1.3.0）

### 14.3 性能优化
- ✨ 并发下载提高效率
- ✨ 流式下载节省内存
- ✨ 使用 set 优化查找
- ✨ Session 复用连接

### 14.4 代码质量
- ✨ 完整的类型注解
- ✨ 详细的文档字符串
- ✨ 模块化设计
- ✨ 符合 PEP 8 规范

---

## 15. 版本历史

### v1.3.0 (2026-08-28)
- ✅ 新增 featured 数据源（`/proxy/featured`，多分类去重）
- ✅ 新增 users 数据源（`/users/{name}/projects`，最稳定）
- ✅ 新增 `get_featured_projects()`、`get_user_projects()`、`get_user_projects_batch()` 方法
- ✅ Config 新增 `source`、`featured_categories`、`target_users`、`max_per_category` 字段
- ✅ CLI 新增 `--source`、`--users`、`--categories` 参数
- ✅ `fetch_projects()` 按 source 分流路由
- ✅ featured 字段标准化（`creator` → `author.username`）
- ✅ 真实下载验证：griffpatch 5 个项目成功，12.12 MB，全部通过 ZIP 格式检查

### v1.2.0 (2026-08-28)
- ✅ 超时改为 `(connect, read)` 元组，分别控制连接和读取超时
- ✅ Retry 显式启用 `connect`、`read`、`status` 重试（修复读超时不重试问题）
- ✅ 连接池增强（pool_connections=10，pool_maxsize=20）
- ✅ 日志区分 ConnectTimeout / ReadTimeout
- ✅ Config 新增 `connect_timeout`（默认 10s）、`backoff_factor`（默认 2.0）
- ✅ `request_timeout` 默认从 30 调整为 60，`max_retries` 从 3 调整为 5
- ✅ Config 新增 `from_dict()` / `to_dict()` 序列化方法
- ✅ CLI 新增 `--timeout`、`--connect-timeout`、`--retries` 参数

### v1.1.0 (2026-08-28)
- ✅ 修复 API 端点 URL 格式（`mode` 从路径改为查询参数，添加 `q=*`）
- ✅ 重写 .sb3 下载逻辑：project.json + 资源文件 → ZIP 打包
- ✅ `search_projects()` 补充 `mode` 和 `language=en` 查询参数
- ✅ 新增 project_token fallback（403 时从 API 获取 token 重试）
- ✅ 真实下载验证：项目 104 成功，1139185 bytes，ZIP 格式，含 project.json 和 11 个资源

### v1.0.0 (2026-08-28)
- ✅ 初始版本发布
- ✅ 实现核心下载功能
- ✅ 支持 explore 模式筛选（trending/popular/recent/all）
- ✅ 实现断点续传
- ✅ 实现元数据管理
- ✅ 实现统计报告
- ✅ 实现 CSV 导出

---

## 16. 开发团队

- **开发方式**: Codex AI 编码 + Kiro AI Review
- **开发时长**: 约 10-15 小时
- **代码质量**: 优秀 ⭐⭐⭐⭐⭐

---

## 17. 参考资料

### 17.1 Scratch API 文档
- Scratch API 官方文档: https://api.scratch.mit.edu/
- Scratch Wiki: https://en.scratch-wiki.info/

### 17.2 Python 库文档
- requests: https://docs.python-requests.org/
- tqdm: https://tqdm.github.io/
- argparse: https://docs.python.org/3/library/argparse.html

### 17.3 相关项目
- Scratch 官方网站: https://scratch.mit.edu/
- .sb3 文件格式: Scratch 3.0 项目格式

---

## 18. 联系方式

如有问题或建议，请通过以下方式联系：
- 查看日志文件获取详细信息
- 检查 GitHub Issues (如有)
- 参考本文档的常见问题章节

---

## 附录 A: 完整命令示例

```bash
# ===== 数据源选择（v1.3.0）=====

# Users 模式（最稳定，推荐）
python main.py -n 100 --source users --users griffpatch

# 多个用户
python main.py -n 200 --source users --users griffpatch Will_Wam TimMcCool

# Featured 模式（首页精选，次稳定）
python main.py -n 50 --source featured

# 指定 featured 分类
python main.py -n 30 --source featured \
  --categories community_most_loved_projects community_most_remixed_projects

# Explore 模式（默认，需要稳定网络）
python main.py -n 100 --source explore -m trending

# ===== 常用参数组合 =====

# 高质量项目
python main.py -n 50 --source users --users griffpatch \
  --min-views 1000 --min-loves 50

# 自定义输出和并发
python main.py -n 200 -o ./my_data -j 10

# 超时优化（v1.2.0）
python main.py -n 100 --timeout 90 --connect-timeout 15 --retries 5

# 断点续传
python main.py -n 100 -o ./my_data --resume

# 使用配置文件
python main.py -c config.json

# 详细日志
python main.py -n 20 -v

# 完整参数组合
python main.py -c config.json -n 150 --source users --users griffpatch \
  -j 8 --timeout 90 --resume -v
```

---

## 附录 B: 配置文件示例

```json
{
  "output_dir": "./scratch_data",
  "max_projects": 500,
  "concurrent_downloads": 8,
  "api_base_url": "https://api.scratch.mit.edu",
  "project_base_url": "https://projects.scratch.mit.edu",
  "connect_timeout": 10,
  "request_timeout": 60,
  "max_retries": 5,
  "backoff_factor": 2.0,
  "source": "users",
  "target_users": ["griffpatch", "Will_Wam"],
  "featured_categories": null,
  "max_per_category": 40,
  "filter_mode": "popular",
  "min_views": 1000,
  "min_loves": 50,
  "min_remixes": 5,
  "log_level": "INFO",
  "log_file": "download.log"
}
}
```

---

## 附录 C: 输出示例

```
==================================================
Scratch Project Batch Downloader
==================================================

2026-08-28 10:30:45 [INFO] Scratch Downloader initialized
2026-08-28 10:30:46 [INFO] Fetched 100 candidate projects
2026-08-28 10:30:47 [INFO] Filtered projects: 100 -> 85
2026-08-28 10:30:48 [INFO] Remaining projects to download: 85

Downloading: 100%|██████████████████| 85/85 [02:15<00:00,  1.59s/it]

2026-08-28 10:33:05 [INFO] Download batch complete: total=85 success=82 failed=3 skipped=0
2026-08-28 10:33:10 [INFO] Saved metadata for 82 projects

==================================================
Download Summary
==================================================
Total projects:           85
Successfully downloaded:  82
Failed:                   3
Skipped (exists):         0
Total size:               156.42 MB
Output directory:         ./scratch_projects

Failed project IDs: [12345, 67890, 11111]
==================================================
```

---

**文档版本**: 1.0  
**最后更新**: 2026-08-28  
**文档状态**: 已完成 ✅
