# SB3 项目批量下载脚本使用文档

## 1. 脚本说明

本工具用于批量获取 Scratch 项目信息，并下载对应的 `.sb3` 项目文件。脚本支持项目筛选、并发下载、断点续传、元数据保存、索引生成和下载摘要统计。

项目列表来源支持三种模式：

- `explore`：Scratch Explore 项目列表，支持 `trending`、`popular`、`recent` 等筛选模式。
- `featured`：Scratch 首页 Featured 推荐项目，稳定性较好，适合替代网络不稳定时的 Explore 接口。
- `users`：指定 Scratch 用户的公开项目，稳定性最高，适合按作者批量下载。

当前脚本文件位于 `tuils` 目录下，主要入口文件为：

```bash
main.py
```

## 2. 文件结构

```text
tuils/
├── main.py                 # 主程序入口
├── config.py               # 配置管理
├── api_client.py           # Scratch API 客户端
├── downloader.py           # .sb3 文件下载器
├── metadata_manager.py     # 元数据管理器
├── utils.py                # 工具函数
├── requirements.txt        # 依赖列表
└── sb3项目批量下载脚本使用文档.md
```

## 3. 安装依赖

在 `tuils` 目录下执行：

```bash
pip install -r requirements.txt
```

依赖包括：

- `requests`
- `tqdm`
- `python-dateutil`

## 4. 查看帮助

在项目根目录执行：

```bash
python tuils/main.py -h
```

或进入 `tuils` 目录后执行：

```bash
python main.py -h
```

## 5. 基本用法

下载 10 个趋势项目：

```bash
python tuils/main.py -n 10 -m trending
```

下载 50 个热门项目：

```bash
python tuils/main.py -n 50 -m popular
```

指定输出目录：

```bash
python tuils/main.py -n 20 -o ./my_scratch_projects
```

使用 8 个并发任务下载：

```bash
python tuils/main.py -n 30 -j 8
```

启用详细日志：

```bash
python tuils/main.py -n 5 -v
```

## 6. 项目来源

通过 `--source` 指定项目列表来源：

```bash
python tuils/main.py -n 10 --source explore
python tuils/main.py -n 10 --source featured
python tuils/main.py -n 10 --source users --users griffpatch
```

### 6.1 Explore 来源

`explore` 是默认来源，会调用 Scratch Explore 项目接口：

```text
https://api.scratch.mit.edu/explore/projects
```

示例：

```bash
python tuils/main.py -n 20 --source explore -m trending
```

### 6.2 Featured 来源

`featured` 会调用 Scratch 首页推荐接口：

```text
https://api.scratch.mit.edu/proxy/featured
```

下载 5 个首页推荐项目：

```bash
python tuils/main.py -n 5 --source featured
```

只下载指定 Featured 分类中的项目：

```bash
python tuils/main.py -n 10 --source featured --categories community_featured_projects community_most_loved_projects
```

支持的 Featured 项目分类：

- `community_featured_projects`：精选项目
- `community_most_remixed_projects`：最多改编项目
- `community_most_loved_projects`：最多喜爱项目
- `community_newest_projects`：最新项目
- `scratch_design_studio`：Scratch Design Studio 项目

说明：`community_featured_studios` 是工作室分类，不是项目列表，脚本会跳过该分类。

### 6.3 Users 来源

`users` 会调用指定用户的公开项目接口：

```text
https://api.scratch.mit.edu/users/{username}/projects
```

下载 `griffpatch` 的 5 个公开项目：

```bash
python tuils/main.py -n 5 --source users --users griffpatch
```

从多个用户中合并获取项目：

```bash
python tuils/main.py -n 20 --source users --users griffpatch ScratchCat Will_Wam
```

使用 `users` 来源时必须提供 `--users`，否则配置校验会失败。

## 7. 项目筛选

按最小浏览量筛选：

```bash
python tuils/main.py -n 50 --min-views 1000
```

按最小点赞数筛选：

```bash
python tuils/main.py -n 50 --min-loves 20
```

按最小改编数筛选：

```bash
python tuils/main.py -n 50 --min-remixes 5
```

组合筛选条件：

```bash
python tuils/main.py -n 50 -m trending --min-views 1000 --min-loves 10 --min-remixes 2
```

## 8. 筛选模式

`-m` 或 `--mode` 用于 `explore` 来源，支持以下模式：

- `all`：所有项目
- `trending`：趋势项目
- `popular`：热门项目
- `recent`：最新项目

示例：

```bash
python tuils/main.py -n 20 -m recent
```

## 9. 网络超时和重试

脚本支持配置 API 请求的连接超时、读取超时和重试次数。网络不稳定时可以适当调大读取超时和重试次数：

```bash
python tuils/main.py -n 10 --source featured --timeout 90 --connect-timeout 15 --retries 6
```

参数说明：

- `--connect-timeout`：建立连接的超时时间，默认 `10` 秒。
- `--timeout`：读取响应的超时时间，默认 `60` 秒。
- `--retries`：API 请求最大重试次数，默认 `5` 次。

## 10. 断点续传

如果下载过程中断，可以使用 `--resume` 跳过已经保存元数据的项目：

```bash
python tuils/main.py --resume
```

也可以和其他参数组合：

```bash
python tuils/main.py -n 100 -m trending -o ./scratch_projects --resume
```

## 11. 使用配置文件

可以创建一个 JSON 配置文件，例如 `config.json`：

```json
{
  "output_dir": "./scratch_projects",
  "max_projects": 100,
  "concurrent_downloads": 5,
  "source": "featured",
  "featured_categories": [
    "community_featured_projects",
    "community_most_loved_projects"
  ],
  "target_users": [],
  "max_per_category": 40,
  "filter_mode": "trending",
  "connect_timeout": 10,
  "request_timeout": 60,
  "max_retries": 5,
  "backoff_factor": 2.0,
  "min_views": 1000,
  "min_loves": 10,
  "min_remixes": 0,
  "log_level": "INFO"
}
```

使用配置文件运行：

```bash
python tuils/main.py -c config.json
```

命令行参数会覆盖配置文件中的对应值。

如果使用 `users` 来源，配置示例：

```json
{
  "output_dir": "./user_projects",
  "max_projects": 20,
  "source": "users",
  "target_users": ["griffpatch", "ScratchCat"]
}
```

## 12. 命令行参数

| 参数 | 说明 | 默认值 |
| --- | --- | --- |
| `-c, --config` | 配置文件路径 | 无 |
| `-n, --number` | 下载项目数量 | `100` |
| `-m, --mode` | Explore 来源的筛选模式：`all`、`trending`、`popular`、`recent` | `trending` |
| `--source` | 项目来源：`explore`、`featured`、`users` | `explore` |
| `--users` | 用户名列表，仅 `--source users` 时使用 | `[]` |
| `--categories` | Featured 分类列表，仅 `--source featured` 时使用 | 全部项目分类 |
| `-o, --output` | 输出目录 | `./scratch_projects` |
| `--min-views` | 最小浏览量 | `0` |
| `--min-loves` | 最小点赞数 | `0` |
| `--min-remixes` | 最小改编数 | `0` |
| `-j, --jobs` | 并发下载数 | `5` |
| `--timeout` | API 读取超时时间，单位秒 | `60` |
| `--connect-timeout` | API 连接超时时间，单位秒 | `10` |
| `--retries` | API 请求最大重试次数 | `5` |
| `--resume` | 启用断点续传 | 关闭 |
| `--log-level` | 日志级别 | `INFO` |
| `-v, --verbose` | 启用 DEBUG 详细日志 | 关闭 |

## 13. 输出目录结构

默认输出目录为 `scratch_projects`：

```text
scratch_projects/
├── projects/              # 下载的 .sb3 项目文件
├── metadata/              # 每个项目的 JSON 元数据
│   ├── 12345678.json
│   ├── index.json
│   └── ...
├── logs/                  # 日志文件
│   └── download.log
├── config.json            # 本次运行使用的配置
└── summary.json           # 下载摘要
```

## 14. 生成文件说明

- `projects/*.sb3`：下载到本地的 Scratch 项目文件。
- `metadata/{project_id}.json`：单个项目的完整元数据和下载信息。
- `metadata/index.json`：本批次下载项目的索引汇总。
- `summary.json`：下载统计摘要。
- `config.json`：本次执行保存下来的配置。
- `logs/download.log`：运行日志。

## 15. 常见示例

下载 5 个趋势项目：

```bash
python tuils/main.py -n 5 --source explore -m trending
```

下载 20 个浏览量超过 1000 的项目：

```bash
python tuils/main.py -n 20 --min-views 1000
```

下载 30 个热门项目到指定目录：

```bash
python tuils/main.py -n 30 -m popular -o ./popular_projects
```

下载 5 个 Scratch 首页推荐项目：

```bash
python tuils/main.py -n 5 --source featured -o ./featured_projects
```

下载 Featured 中“精选项目”和“最多喜爱项目”两个分类：

```bash
python tuils/main.py -n 10 --source featured --categories community_featured_projects community_most_loved_projects
```

下载 `griffpatch` 的 5 个公开项目：

```bash
python tuils/main.py -n 5 --source users --users griffpatch -o ./griffpatch_projects
```

下载多个用户的项目：

```bash
python tuils/main.py -n 20 --source users --users griffpatch ScratchCat Will_Wam -o ./user_projects
```

中断后继续下载：

```bash
python tuils/main.py -o ./popular_projects --resume
```

显示详细日志：

```bash
python tuils/main.py -n 5 -v
```

## 16. 注意事项

1. 项目下载源是 Scratch 官方接口和资源服务：项目列表来自 `api.scratch.mit.edu`，项目内容来自 `projects.scratch.mit.edu`，素材来自 `assets.scratch.mit.edu`。
2. `explore` 来源偶尔可能受本地网络影响出现连接重置，可优先改用 `--source featured` 或 `--source users`。
3. Scratch API 可能存在访问频率限制，不建议把并发数设置得过高。
4. 如果网络不稳定，脚本会根据配置进行重试，也可以通过 `--timeout`、`--connect-timeout`、`--retries` 调整策略。
5. 下载失败的项目 ID 会在结束摘要中显示。
6. 已存在且文件大小大于 0 的 `.sb3` 文件会被跳过。
7. 使用 `--resume` 时，脚本会根据 `metadata` 目录中的项目元数据判断哪些项目已经下载。
