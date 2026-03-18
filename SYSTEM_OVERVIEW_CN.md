# sb2gs 批量处理系统 - 项目文档

## 📦 系统组件

本项目实现了一个完整的 Scratch 项目到大模型微调数据的转换管道。

```
User Input
    ↓
quick_start.ps1 (交互式界面)
    ↓
run.ps1 (命令行接口)
    ├→ batch 命令 → batch_process.py
    ├→ convert-single 命令 → sb2gs (现有)
    ├→ gs-to-jsonl 命令 → gsToJsonl.py
    └→ test 命令 → sb2gs (现有)
    ↓
Output: .gs projects & .jsonl files
    ↓
LLM Fine-tuning
```

## 📚 新增文件说明

### 1. **batch_process.py** - 核心批量处理引擎
   - 功能：协调整个处理流程
   - 行数：~380 行
   - 主要类/函数：
     - `find_sb3_files()`: 递归查找.sb3文件
     - `convert_sb3_to_gs()`: 调用sb2gs转换
     - `convert_gs_to_jsonl()`: 调用gsToJsonl转换
     - `batch_process()`: 协调完整工作流
     - `main()`: CLI入口

### 2. **gsToJsonl.py** - GobosScript 到 JSONL 转换器
   - 功能：提取代码并生成微调数据
   - 行数：~150 行
   - 主要类/函数：
     - `extract_code_from_gs_files()`: 提取.gs文件
     - `extract_config_info()`: 提取配置
     - `gs_project_to_jsonl()`: 核心转换逻辑
     - `main()`: CLI入口
   - 输出格式：JSONL (每行一个JSON对象)

### 3. **run.ps1** - 增强的命令行界面
   - 功能：用户友好的 PowerShell 脚本
   - 命令：
     - `batch`: 批量处理.sb3文件
     - `test`: 运行测试
     - `convert-single`: 转换单个文件
     - `gs-to-jsonl`: 直接进行JSONL转换
     - `help`: 显示帮助
   - 特点：彩色输出、参数验证、友好错误提示

### 4. **quick_start.ps1** - 交互式设置向导
   - 功能：引导新用户配置和运行处理
   - 特点：
     - 交互式问题
     - 参数验证
     - 配置预览
     - 实时进度反馈
   - 目标用户：非技术用户、新手

### 5. **QUICK_START_CN.md** - 中文快速指南
   - 完整的中文使用文档
   - 包含10+实用场景
   - 演示代码示例
   - 常见问题解答

### 6. **QUICK_START.md** - 英文快速指南
   - 英文版本的快速指南
   - 内容与中文版本对应

### 7. **README_BATCH_PROCESSING.md** - 完整技术文档
   - 详细的功能说明
   - 工作流解释
   - API 文档
   - 故障排除指南
   - 性能优化建议

### 8. **EXAMPLES.py** - 使用示例注释
   - 10+个实用示例
   - 展示所有主要功能用法
   - 注释形式（可作参考）

## 🔄 工作流详解

### 阶段 1: Scratch 解析
```
input.sb3 
  ↓ (ZipFile)
Extract project.json, assets/
  ↓
Parse sprites, stage, events
```

### 阶段 2: GobosScript 生成
```
Parsed Scratch Data
  ↓ (sb2gs decompiler)
Generate .gs files
  ├─ stage.gs
  ├─ Sprite1.gs
  ├─ Sprite2.gs
  └─ goboscript.toml
  ↓
GobosScript Project
```

### 阶段 3: JSONL 提取
```
.gs Project Files
  ↓ (Code extraction)
Extract code blocks
  ├─ File name
  ├─ Code content
  └─ Config
  ↓ (JSON serialization)
{project, file_type, code, config}
  ↓ (Write per line)
JSONL Output
```

## 💾 数据格式

### JSONL 数据结构
```json
{
  "project_name": "Skipiste",
  "file_type": "stage.gs",
  "code": "costumes \"assets/...\" as \"backdrop\";\nvar score = 0;\n...",
  "config": "bitmap_resolution = 2\nno_miscellaneous_limits = false\n..."
}
```

**字段说明：**
- `project_name`: 源项目名称（目录名）
- `file_type`: 文件类型标识符（stage.gs或精灵名称）
- `code`: GobosScript 源代码
- `config`: 项目配置（来自goboscript.toml）

### 一个完整项目的 JSONL 示例
```json
{"project_name": "MyProject", "file_type": "stage.gs", "code": "...", "config": "..."}
{"project_name": "MyProject", "file_type": "Sprite1.gs", "code": "...", "config": "..."}
{"project_name": "MyProject", "file_type": "Sprite2.gs", "code": "...", "config": "..."}
```

## 🚀 执行流程

### 用户执行：`.\run.ps1 batch -inputDir "D:\Projects"`

```
1. run.ps1
   - 验证输入参数
   - 解析命令行参数
   - 调用 batch_process.py
   
2. batch_process.py
   - find_sb3_files("D:\Projects")
     → ["project1.sb3", "project2.sb3", ...]
   
   For each .sb3 file:
     a. convert_sb3_to_gs()
        - subprocess: python -m sb2gs
        - 输出：project.gs/
     
     b. convert_gs_to_jsonl()
        - subprocess: python gsToJsonl.py
        - 输出：project.jsonl
   
   - 收集成功/失败结果
   - 显示摘要
```

## 🎯 功能矩阵

| 功能 | gsToJsonl.py | batch_process.py | run.ps1 |
|------|--------------|------------------|---------|
| sb3→GobosScript | ❌ | ✅ | ✅ |
| GobosScript→JSONL | ✅ | ✅ | ✅ |
| 批量处理 | ❌ | ✅ | ✅ |
| 选择性处理 | ❌ | ✅ | ✅ |
| 交互式UI | ❌ | ❌ | ✅ |
| 日志输出 | ✅ | ✅ | ✅ |
| 参数验证 | ✅ | ✅ | ✅ |
| 错误处理 | ✅ | ✅ | ✅ |

## 🔧 配置选项

### 必需参数
- `input_dir`: 包含.sb3文件的目录（或单个.sb3文件）

### 可选参数
- `-o, --output`: GobosScript输出目录
- `-j, --jsonl-output`: JSONL输出目录
- `--overwrite`: 覆盖现有文件
- `--verify`: 验证GobosScript输出
- `--skip-gs`: 跳过GobosScript转换
- `--skip-jsonl`: 跳过JSONL转换
- `-v, --verbose`: 详细日志输出

## 📊 性能特性

### 处理速度
- **.sb3 解析**: ~1-5秒（取决于项目复杂度）
- **GobosScript 生成**: ~1-3秒
- **JSONL 转换**: ~0.1-0.5秒
- **验证（可选）**: ~2-5秒

### 并发能力
- 顺序处理（逐个文件）
- 进度显示（每个文件）
- 错误隔离（一个失败不影响其他）

### 磁盘使用
- GobosScript 项目：通常比.sb3稍大（资源解压）
- JSONL 文件：代码大小 + 元数据

## 🧪 测试信息

### 已验证的功能
- ✅ 批量.sb3文件扫描
- ✅ GobosScript 项目转换
- ✅ JSONL 文件生成
- ✅ JSON 序列化正确性
- ✅ 错误处理和日志

### 测试用例
使用 `Skipiste.gs` 项目验证：
- 多个精灵文件处理
- 配置提取
- 代码提取
- JSONL 格式正确性

## 🔗 依赖关系

### 直接依赖
- `sb2gs` (现有命令)
- Python 3.13+
- 标准库：json, logging, pathlib, subprocess

### 可选依赖
- `goboscript` (用于验证功能)

## 📈 可扩展性

### 支持的扩展
1. **自定义输出格式**: 修改 `gsToJsonl.py` 的 `gs_project_to_jsonl()`
2. **并行处理**: 在 `batch_process.py` 中添加 ProcessPool
3. **云上传**: 在转换后自动上传到云存储
4. **数据库存储**: 存储到数据库而非文件

### 已考虑的扩展点
- 配置文件支持 (config.json)
- 日志级别配置
- 输出格式选项
- 过滤条件支持

## 🛡️ 错误处理

### 处理的错误类型
1. 文件不存在或权限问题
2. 无效的.sb3文件格式
3. 转换过程中的异常
4. 输出写入失败

### 错误恢复策略
- 逐个处理（一个失败继续下一个）
- 详细的错误日志
- 返回成功/失败摘要

## 📚 参考资源

### 相关项目
- [GobosScript](https://github.com/aspizu/goboscript)
- [sb2gs](https://github.com/aspizu/sb2gs)
- [Scratch Project](https://scratch.mit.edu/)

### 外部资源
- [JSONL 格式规范](https://jsonlines.org/)
- [OpenAI Fine-tuning 文档](https://platform.openai.com/docs/guides/fine-tuning)

## 🎓 学习路径

### 初学者
1. 阅读 `QUICK_START_CN.md`
2. 运行 `.\quick_start.ps1`
3. 查看生成的输出文件

### 进阶用户
1. 阅读 `README_BATCH_PROCESSING.md`
2. 使用 `batch_process.py` Python API
3. 自定义处理逻辑

### 开发者
1. 查看源代码结构
2. 参考 `EXAMPLES.py`
3. 根据需求扩展功能

## 💡 使用提示

### 快速批处理
```powershell
.\run.ps1 batch -inputDir "D:\projects" -skipJsonl
# 后续只需：
.\run.ps1 batch -inputDir "D:\projects\gs" -skipGs
```

### 增量更新
```powershell
# 首次处理 Batch1
.\run.ps1 batch -inputDir "D:\Batch1"

# 处理 Batch2 (追加)
.\run.ps1 batch -inputDir "D:\Batch2"

# 所有 JSONL 合并用于微调
```

### 数据验证
```powershell
# 查看生成的 JSONL
Get-Content output.jsonl | ConvertFrom-Json | Select -First 1

# 统计数据量
(Get-ChildItem *.jsonl | Measure-Object -Sum Length).Sum
```

## 🚀 部署建议

### 本地使用
- 直接在工作目录运行脚本
- 通常无需额外配置

### CI/CD 集成
```yaml
# 示例 GitHub Actions
- name: Convert Scratch projects
  run: |
    python batch_process.py "input/" \
      -o "output/gs" \
      -j "output/jsonl"
```

### 批处理服务器
- 使用 Python API 直接集成
- 后台服务监听输入目录
- 自动处理新上传的.sb3文件

## 📊 版本信息

| 组件 | 版本 | 状态 |
|------|------|------|
| sb2gs | 2.0.0 | 稳定 |
| batch_process.py | 1.0.0 | 新增 |
| gsToJsonl.py | 1.0.0 | 新增 |
| run.ps1 | 2.0.0 | 增强 |
| quick_start.ps1 | 1.0.0 | 新增 |

## 🎉 小结

本系统提供了：
- ✅ 完整的 .sb3 → JSONL 转换管道
- ✅ 用户友好的多种接口（CLI、交互式向导）
- ✅ 灵活的处理选项（批量、单个、跳过阶段）
- ✅ 详细的文档和示例
- ✅ 强大的错误处理和日志记录

**立即开始使用：**
```powershell
.\quick_start.ps1
```
