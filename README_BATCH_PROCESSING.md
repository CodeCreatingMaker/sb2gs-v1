# sb2gs 批量处理指南

本指南说明如何使用sb2gs项目批量处理Scratch项目文件（.sb3），将其转换为GobosScript项目，进而转换为用于大模型微调的JSONL格式。

## 功能概述

### 三阶段转换流程

```
多个.sb3文件 → GobosScript项目 → JSONL微调数据
```

1. **sb3 → GobosScript**：使用`sb2gs`命令将Scratch项目反编译为GobosScript代码
2. **GobosScript → JSONL**：提取代码并转换为JSONL格式，便于大模型微调

## 安装

### 前置要求

- Python 3.13+
- 项目依赖已安装（参考README.md）
- Windows环境（脚本使用PowerShell）

### 依赖安装

```powershell
pip install -r requirements.txt
```

## 使用方法

### 方法1：PowerShell脚本（推荐）

#### 批量处理（完整流程）

处理一个文件夹中的所有.sb3文件，生成GobosScript项目和JSONL数据：

```powershell
# 基础用法（在同目录生成输出）
.\run.ps1 batch -inputDir "C:\path\to\sb3_files"

# 指定输出目录
.\run.ps1 batch -inputDir "C:\my_projects" `
    -outputDir "C:\output\goboscript" `
    -jsonlDir "C:\output\training_data"

# 验证并覆盖
.\run.ps1 batch -inputDir "C:\my_projects" -overwrite -verify

# 仅转换为GobosScript（跳过JSONL）
.\run.ps1 batch -inputDir "C:\my_projects" -skipJsonl

# 仅转换已有的GobosScript项目为JSONL
.\run.ps1 batch -inputDir "C:\my_projects" -skipGs

# 详细日志
.\run.ps1 batch -inputDir "C:\my_projects" -verbose
```

#### 转换单个文件

```powershell
# 转换单个.sb3文件
.\run.ps1 convert-single -inputDir "C:\path\to\project.sb3"

# 指定输出目录
.\run.ps1 convert-single -inputDir "C:\path\to\project.sb3" -outputDir "C:\output"

# 验证输出
.\run.ps1 convert-single -inputDir "C:\path\to\project.sb3" -verify
```

#### GobosScript转JSONL

```powershell
# 转换GobosScript项目为JSONL
.\run.ps1 gs-to-jsonl -inputDir "C:\path\to\project.gs"

# 指定输出文件
.\run.ps1 gs-to-jsonl -inputDir "C:\path\to\project.gs" -outputDir "C:\output\project.jsonl"
```

#### 帮助

```powershell
.\run.ps1 help
.\run.ps1 -?
```

### 方法2：Python脚本（高级用法）

#### 批量处理

```powershell
# 完整转换
python batch_process.py "C:\my_projects"

# 自定义输出目录
python batch_process.py "C:\my_projects" `
    -o "C:\output\goboscript" `
    -j "C:\output\jsonl"

# 所有选项
python batch_process.py "C:\my_projects" `
    -o "C:\output\gs" `
    -j "C:\output\jsonl" `
    --overwrite `
    --verify `
    -v
```

#### 手动转换JSONL

```powershell
# 将现有GobosScript项目转换为JSONL
python gsToJsonl.py "C:\path\to\project.gs" -o "C:\output\project.jsonl"
```

## 输出文件结构

### GobosScript项目结构

```
project_name.gs/
├── goboscript.toml      # 项目配置
├── stage.gs             # 舞台代码
├── sprite_name.gs       # 精灵代码（可能多个）
└── assets/              # 资源目录（造型、声音等）
    ├── image1.png
    ├── sound1.wav
    └── ...
```

### JSONL文件格式

每行代表一个JSON对象，用于大模型微调：

```json
{"project_name": "MyProject", "file_type": "stage.gs", "code": "costumes \"assets/...\" as \"...\";...", "config": "bitmap_resolution = 2;..."}
{"project_name": "MyProject", "file_type": "Sprite1.gs", "code": "script {\n  on start {\n    ...\n  }\n}", "config": "bitmap_resolution = 2;..."}
```

**字段说明**：
- `project_name`：GobosScript项目名称
- `file_type`：文件类型（stage.gs、sprite名称.gs等）
- `code`：源代码内容
- `config`：goboscript.toml配置内容

## 工作流示例

### 场景：批量处理Scratch课程项目并生成微调数据

```powershell
# 1. 准备源文件
# 将所有.sb3文件放在 C:\scratch_projects

# 2. 执行批量转换
.\run.ps1 batch -inputDir "C:\scratch_projects" `
    -outputDir "C:\converted\goboscript" `
    -jsonlDir "C:\converted\training_data" `
    -overwrite `
    -verify

# 3. 查看结果
Get-ChildItem "C:\converted\training_data" -Filter "*.jsonl"

# 4. 使用JSONL训练模型
# 使用生成的.jsonl文件进行大模型微调
```

## 常见问题

### Q: 转换失败，如何调试？

```powershell
# 启用详细日志
.\run.ps1 batch -inputDir "C:\my_projects" -verbose
```

### Q: 要保持原目录结构怎么办？

```powershell
# 在同一目录中生成输出
.\run.ps1 batch -inputDir "C:\my_projects"
```

### Q: 能否批量重新处理已转换的项目？

```powershell
# 使用 -overwrite 覆盖现有输出
.\run.ps1 batch -inputDir "C:\my_projects" -overwrite
```

### Q: 如何只生成GobosScript项目不生成JSONL？

```powershell
# 跳过JSONL转换
.\run.ps1 batch -inputDir "C:\my_projects" -skipJsonl
```

### Q: 如何只转换现有GobosScript项目为JSONL？

```powershell
# 跳过GobosScript转换，仅转换JSONL
.\run.ps1 batch -inputDir "C:\converted\goboscript\" -skipGs
```

## 输出日志

批处理过程中会显示以下信息：

```
============================================================
Processing [1/10]: project1.sb3
============================================================
[INFO] Converting project1.sb3 to GobosScript...
[INFO] Successfully converted project1.sb3 to project1
[INFO] Converting project1 to JSONL format...
[INFO] Wrote 3 entries to project1.jsonl
```

最终会显示摘要：

```
============================================================
BATCH PROCESSING SUMMARY
============================================================
Successful: 10
  ✓ project1.sb3
  ✓ project2.sb3
  ...

All files processed successfully!
```

## 脚本选项详解

### batch_process.py 选项

| 选项 | 说明 | 示例 |
|------|------|------|
| `-o, --output` | GobosScript输出目录 | `batch_process.py input -o output` |
| `-j, --jsonl-output` | JSONL输出目录 | `batch_process.py input -j jsonl_out` |
| `--overwrite` | 覆盖现有文件 | `batch_process.py input --overwrite` |
| `--verify` | 验证GobosScript输出 | `batch_process.py input --verify` |
| `--skip-gs` | 跳过GobosScript转换 | `batch_process.py input --skip-gs` |
| `--skip-jsonl` | 跳过JSONL转换 | `batch_process.py input --skip-jsonl` |
| `-v, --verbose` | 详细日志 | `batch_process.py input -v` |

### gsToJsonl.py 选项

| 选项 | 说明 |
|------|------|
| `project_dir` | GobosScript项目目录（必需） |
| `-o, --output` | 输出JSONL文件路径 |

## 性能提示

- 对于大量项目，使用`--skip-jsonl`可加快处理，因为GobosScript转换通常较慢
- 首次转换时建议使用`--verify`确保输出正确，后续可省略以提速
- JSONL转换较快，如需快速生成微调数据，使用`--skip-gs`单独处理已转换的项目

## 故障排除

### 问题：转换后的GobosScript无法编译

```powershell
# 使用 --verify 选项检查输出
.\run.ps1 batch -inputDir "C:\my_projects" --verify
```

### 问题：内存不足

对于非常大的.sb3文件（>100MB），可能需要：
- 增加Python堆大小
- 逐个处理而非批量处理

```powershell
# 单个处理大文件
.\run.ps1 convert-single -inputDir "C:\large_project.sb3"
```

### 问题：文件权限错误

确保输出目录有写入权限：

```powershell
# 在管理员PowerShell中运行
.\run.ps1 batch -inputDir "C:\my_projects" -outputDir "C:\program files\output"
```

## 技术细节

### 转换过程

1. **sb3提取**：从.sb3 ZIP文件中提取project.json和资源
2. **精灵反编译**：将精灵对象转换为GobosScript代码
3. **代码生成**：生成.gs文件和配置文件
4. **JSONL打包**：提取产生的代码并以JSONL格式序列化以供训练

### 支持的Scratch功能

- 事件（Event）
- 控制流（Control）
- 逻辑（Logic）
- 列表和变量
- 广播（Broadcasting）
- 造型（Costumes）
- 声音（Sounds）

### 已知限制

- `set_layer_order`语句不被支持（see README.md修改说明）
- 某些高级Scratch扩展可能不完全支持
- 性能取决于Scratch项目复杂度

## 参考资源

- [GobosScript项目](https://github.com/aspizu/goboscript)
- [sb2gs GitHub](https://github.com/aspizu/sb2gs)
- [Scratch文档](https://scratch.mit.edu/developers)
