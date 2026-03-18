# sb2gs 批量处理快速指南 (中文)

## 📋 项目概述

sb2gs 现已支持**批量处理 Scratch 项目**的完整工作流：

```
多个 .sb3 文件 
    ↓ (sb2gs 转换)
GobosScript 项目 
    ↓ (gsToJsonl 提取)
JSONL 微调数据集
    ↓ (用于训练)
调优后的大语言模型
```

## 🚀 快速开始 (5 分钟)

### 方法 1: 交互式向导 (推荐新手用户)

```powershell
.\quick_start.ps1
```

这将引导您逐步配置：
- 选择输入文件夹（包含 .sb3 文件）
- 设置输出目录
- 配置转换选项
- 自动执行处理流程

### 方法 2: 一行命令 (快速开始)

```powershell
# 最简单的用法 - 在当前目录处理所有 .sb3 文件
.\run.ps1 batch -inputDir "C:\path\to\your\sb3_files"
```

## 📚 通用示例

### 示例 1: 基础批量转换

```powershell
# 处理文件夹中的所有 .sb3 文件
# 输出: GobosScript 项目 + JSONL 数据
.\run.ps1 batch -inputDir "D:\MyProjects\ScratchFiles"
```

**输出结构:**
```
D:\MyProjects\ScratchFiles\
├── project1.sb3
├── project1/                    ← GobosScript 项目
│   ├── goboscript.toml
│   ├── stage.gs
│   ├── Sprite1.gs
│   └── assets/
├── project1.jsonl              ← JSONL 微调数据
├── project2.sb3
├── project2/
├── project2.jsonl
└── ...
```

### 示例 2: 自定义输出目录

区分源文件、转换产物和微调数据：

```powershell
.\run.ps1 batch `
    -inputDir "E:\AI_Project\sb2gs\sb3ToJsonl\repairSubjects" `
    -outputDir "E:\AI_Project\sb2gs\sb3ToJsonl\output\goboscript" `
    -jsonlDir "E:\AI_Project\sb2gs\sb3ToJsonl\output\jsonl" `
    -overwrite
```

### 示例 3: 仅生成 GobosScript (跳过 JSONL)

适合首次转换或需要检查代码质量：

```powershell
.\run.ps1 batch -inputDir "D:\Projects" -skipJsonl
```

### 示例 4: 仅生成 JSONL (跳过 GobosScript)

对已转换的项目快速生成微调数据：

```powershell
.\run.ps1 batch -inputDir "D:\Output\GobosScript" -skipGs
```

### 示例 5: 验证并覆盖

确保转换正确且覆盖旧的输出：

```powershell
.\run.ps1 batch -inputDir "D:\Projects" -verify -overwrite
```

### 示例 6: 转换单个文件

处理单个 .sb3 文件：

```powershell
# 转为 GobosScript
.\run.ps1 convert-single -inputDir "D:\project.sb3"

# 指定输出位置
.\run.ps1 convert-single -inputDir "D:\project.sb3" -outputDir "D:\output"

# 验证输出
.\run.ps1 convert-single -inputDir "D:\project.sb3" -verify
```

### 示例 7: 手动 GobosScript → JSONL 转换

```powershell
.\run.ps1 gs-to-jsonl -inputDir "D:\ProjectName.gs" -outputDir "D:\ProjectName.jsonl"
```

## 🎯 工作场景

### 场景 A: 课程项目批处理

假设您有一整个课程的 Scratch 项目要转换为微调数据：

```powershell
# 1. 准备源目录
# D:\Courses\Python101\
#   ├── Lesson01.sb3
#   ├── Lesson02.sb3
#   ├── ...
#   └── Lesson20.sb3

# 2. 执行批量转换
.\run.ps1 batch `
    -inputDir "D:\Courses\Python101" `
    -outputDir "D:\Converted\Python101\GobosScript" `
    -jsonlDir "D:\Converted\Python101\TrainingData" `
    -overwrite -verbose

# 3. 检查结果
Get-ChildItem "D:\Converted\Python101\TrainingData" -Filter "*.jsonl"

# 输出为 20 个 JSONL 文件，可用于微调
```

### 场景 B: 增量更新

逐步添加更多项目到微调数据集：

```powershell
# 首次转换
.\run.ps1 batch -inputDir "D:\Batch1" -outputDir "D:\Output" -jsonlDir "D:\Data"

# 后续批次 (追加而不覆盖)
.\run.ps1 batch -inputDir "D:\Batch2" -outputDir "D:\Output" -jsonlDir "D:\Data"

# 合并所有 JSONL 文件
cat D:\Data\*.jsonl > D:\Combined\all_training_data.jsonl
```

### 场景 C: 修复和重新处理

之前的转换有问题，需要重新处理：

```powershell
# 使用 -overwrite 和 -verify 重新处理
.\run.ps1 batch -inputDir "D:\Projects" -overwrite -verify -verbose

# 新的 JSONL 文件将覆盖旧的
```

## 🔧 高级用法

### Python 脚本直接调用

如果您有特殊需求，可以使用 Python API：

```bash
# 批量处理
python batch_process.py "D:\projects" \
    -o "D:\output\gs" \
    -j "D:\output\jsonl" \
    --overwrite --verify -v

# 单个项目转 JSONL
python gsToJsonl.py "D:\projects\MyProject.gs" \
    -o "D:\output\MyProject.jsonl"
```

### 获取详细日志

```powershell
# 启用详细模式查看每一步
.\run.ps1 batch -inputDir "D:\Projects" -verbose
```

## 📊 输出文件说明

### GobosScript 项目结构

```
ProjectName.gs/
├── goboscript.toml              # 项目配置
├── stage.gs                     # 舞台代码
├── Sprite1.gs                   # 精灵 1 代码
├── Sprite2.gs                   # 精灵 2 代码
└── assets/                      # 资源文件夹
    ├── image1.png               # 造型图片
    ├── image2.svg
    ├── sound1.wav               # 声音文件
    └── ...
```

### JSONL 文件格式 (用于微调)

```json
{"project_name": "MyProject", "file_type": "stage.gs", "code": "costumes \"assets/...\" as \"...\";\nvar score = 0;", "config": "bitmap_resolution = 2\n..."}
{"project_name": "MyProject", "file_type": "Sprite1.gs", "code": "script {\n  onflag {\n    goto 0, 0;\n  }\n}", "config": "bitmap_resolution = 2\n..."}
{"project_name": "MyProject", "file_type": "Sprite2.gs", "code": "script {\n  forever {\n    move 10 steps;\n  }\n}", "config": "bitmap_resolution = 2\n..."}
```

每行是一个独立的 JSON 对象，包含：
- **project_name**: 项目名称
- **file_type**: 文件类型 (stage.gs 或精灵名称)
- **code**: GobosScript 源代码
- **config**: goboscript.toml 配置

## 💾 用于 LLM 微调

将生成的 JSONL 文件用于微调：

### OpenAI Fine-tuning 示例

```python
from openai import OpenAI

client = OpenAI()

# 上传 JSONL 文件
file = client.files.create(
    file=open("training_data.jsonl", "rb"),
    purpose="fine-tune"
)

# 创建微调任务
response = client.fine_tuning.jobs.create(
    training_file=file.id,
    model="gpt-3.5-turbo"
)
```

### 合并多个 JSONL 文件

```powershell
# 将所有 JSONL 文件合并为一个大文件
Get-Content "D:\Output\*.jsonl" | Out-File "D:\Output\combined_training_data.jsonl"
```

## ⚠️ 常见问题

### Q1: 如何处理大量文件？

```powershell
# A: 批量处理会自动逐个处理，显示进度
# 对于超大项目，可以使用 -verbose 查看实时进度
.\run.ps1 batch -inputDir "D:\LargeDataset" -verbose
```

### Q2: 转换失败怎么办？

```powershell
# A: 启用详细日志找出问题
.\run.ps1 batch -inputDir "D:\Projects" -verbose

# 或查看错误信息
.\run.ps1 batch -inputDir "D:\Projects" 2>&1 | Tee-Object error.log
```

### Q3: 能否保留原始 .sb3 文件？

```powershell
# A: 是的，转换不会删除 .sb3 文件
# 只会在同目录生成 .gs 项目和 .jsonl 文件
```

### Q4: JSONL 文件太大怎么办？

```powershell
# A: 分割成较小的文件用于微调
# 每行一个 JSON 对象，可以轻松切割

# 获取文件大小
(Get-Item "D:\training_data.jsonl").Length

# 如需要，手动分割
```

### Q5: 如何验证转换质量？

```powershell
# A: 使用 -verify 选项让 goboscript 编译器检查
.\run.ps1 batch -inputDir "D:\Projects" -verify
```

## 📞 获取帮助

```powershell
# 查看所有可用命令
.\run.ps1 help

# 查看具体命令帮助
.\run.ps1 batch -h
python gsToJsonl.py -h
python batch_process.py -h
```

## 🎓 工作流总结

```powershell
# 完整工作流（推荐）
1. .\quick_start.ps1                  # 交互式设置
   或
   .\run.ps1 batch -inputDir "..." -outputDir "..." -jsonlDir "..."

2. # 等待处理完成（显示进度）

3. # 检查输出的 JSONL 文件
   Get-ChildItem ".../*.jsonl" -Recurse

4. # 使用 JSONL 文件进行模型微调
   # 上传到 OpenAI、Hugging Face 等平台
```

## 📝 配置文件说明

### 修改 Python 路径 (如需要)

如果系统中有多个 Python 版本：

```powershell
# 显式指定 Python 路径
$env:PYTHON = "C:\Python313\python.exe"
.\run.ps1 batch -inputDir "D:\Projects"
```

## 🚨 注意事项

1. **磁盘空间**: 生成的 GobosScript 项目可能比原始 .sb3 文件更大
2. **网络驱动器**: 建议在本地驱动器运行以提高速度
3. **文件权限**: 确保输出目录有写入权限
4. **备份**: 首次使用建议先备份原始 .sb3 文件

## 📄 更详细的文档

参考 [README_BATCH_PROCESSING.md](README_BATCH_PROCESSING.md) 获取完整文档。

## 🎉 成功标志

当看到以下输出时，表示转换成功：

```
============================================================
BATCH PROCESSING SUMMARY
============================================================
Successful: 20
  ✓ project1.sb3
  ✓ project2.sb3
  ...
  ✓ project20.sb3

All files processed successfully!
```

---

**现在可以开始使用了！**🚀

```powershell
.\quick_start.ps1
```
