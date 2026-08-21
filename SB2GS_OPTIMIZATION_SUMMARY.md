# SB2GS 转换链路优化总结

## 1. 优化目标

本次优化的目标是提高 Scratch SB3 项目经过以下链路后的可用性与还原度：

```text
原始 SB3 → GS 工程 → Goboscript 编译 → 回编译 SB3
```

重点解决两类问题：

1. 生成的 SB3 必须能被 Scratch 正常加载；
2. 尽可能保留原项目的运行布局、角色造型、变量显示、积木逻辑与编辑器工作区布局。

## 2. 当前转换链路

```text
原始 SB3
  ↓ src/sb2gs（SB3 → GS）
GS 工程（.gs + 元数据 + 原始造型备份）
  ↓ goboscript.exe（项目根目录，907da6f）
临时 SB3
  ↓ src/sb2gs/restore_layout.py
修复版 SB3
  ↓ Scratch Parser 校验
最终 SB3
```

统一的 GS → SB3 导出入口为：

```powershell
py -3.13 .\gs_to_sb3.py <GS工程目录> <输出SB3路径>
```

不要将直接执行 `goboscript.exe build` 的产物作为最终交付文件，因为该编译器会丢失部分 Scratch 专有信息。

## 3. 核心代码调整

### 3.1 `src/sb2gs/decompile.py`

该文件仍负责正常的 SB3 → GS 反编译，同时新增了 SB3 专有元数据保存能力。

每次生成 GS 工程时，会额外创建：

```text
<项目>.gs/
├─ stage.gs
├─ <角色>.gs
├─ goboscript.toml
├─ assets/
├─ sb3_layout_metadata.json
└─ .sb3_original_assets/
```

保存的元数据包括：

- 角色初始属性：`x/y`、大小、方向、可见性、旋转方式、拖动状态、图层、当前造型、音量；
- 原始角色与舞台造型元数据：`assetId`、`md5ext`、`rotationCenterX/Y`、`bitmapResolution`；
- 原始 SVG/PNG 造型文件；
- 变量和列表的原始名称、大小写、内部 ID、初始值；
- 变量监视器（例如 Score、Timer）的显示状态、位置、样式与范围；
- 顶层积木栈在 Scratch 编辑器工作区中的 `x/y` 坐标；
- 未连接的顶层积木栈，例如独立的“播放声音”积木。

### 3.2 `src/sb2gs/restore_layout.py`

新增的回填模块。在 Goboscript 生成临时 SB3 后，它会重写输出 SB3 的 `project.json` 并恢复：

- 角色初始布局与图层；
- 原始造型文件与旋转中心点，避免角色显示偏移；
- 原始变量/列表显示名称与 ID；
- Score、Timer 等变量监视器 UI；
- 顶层脚本的编辑器位置，避免多个绿旗脚本重叠；
- Goboscript 无法表达的未连接顶层积木。

### 3.3 `gs_to_sb3.py`

新增的统一导出脚本，按固定顺序执行：

1. 调用项目根目录 `goboscript.exe` 编译 GS；
2. 调用 `restore_layout.py` 回填 SB3 专有元数据。

### 3.4 `batch_build.py`

批量构建脚本已更新：当 GS 工程内存在 `sb3_layout_metadata.json` 时，批量导出后会自动执行元数据回填。

## 4. 已修复的问题

### 4.1 Goboscript 输出类型与加载兼容

新版 Goboscript 曾生成数值字符串或空值，导致在线 Scratch 页面拒绝加载。当前固定使用项目根目录的：

```text
E:\1\gsToLLMData-main\goboscript.exe
版本：907da6f
```

最终 SB3 会使用本地 Scratch Parser 校验。

### 4.2 角色初始布局与造型偏移

问题表现：角色（例如 Bowl、Cat2）位置偏移、显示在舞台上方或不可见。

原因：Goboscript 重写 SVG 并丢失造型旋转中心点，且不完整保留角色属性。

修复：回填原始造型资源、`rotationCenterX/Y` 与角色初始属性。

### 4.3 变量显示与监视器 UI 丢失

问题表现：左上角 Score/Timer 框消失，或变量名变为 `score`、`timer_`。

修复：恢复原始变量名称、ID 和完整 `monitors` 配置。

### 4.4 多个顶层脚本重叠

问题表现：原版中独立摆放的两个绿旗脚本，在生成版中显示为一个或互相覆盖。

原因：Goboscript 不保留顶层积木的编辑器坐标。

修复：保存每个顶层脚本的 `x/y`，按结构指纹和同类事件顺序回填位置。

### 4.5 未连接的顶层积木丢失

问题表现：例如单独放置的“播放 pop”积木及其声音菜单被反编译过程忽略。

修复：将未连接顶层积木及其子积木保存到元数据，并在回编译后重新插入。

### 4.6 “碰到角色”菜单转换错误

问题表现：原始逻辑中的：

```text
碰到 Screen Bottom？
碰到 Bowl？
```

被错误导出为：

```text
碰到鼠标指针？
```

修复：更新 `src/sb2gs/decompile_expr.py` 中 `sensing_touchingobject` 的菜单输入映射。现在会生成：

```goboscript
touching("Screen Bottom")
touching("Bowl")
```

## 5. 使用方式

### SB3 转 GS

```powershell
$env:PYTHONPATH = (Join-Path (Get-Location) 'src')
py -3.13 -m sb2gs <原始SB3路径> <GS工程输出目录> --overwrite
```

### GS 转最终 SB3

```powershell
py -3.13 .\gs_to_sb3.py <GS工程目录> <输出SB3路径>
```

### 批量构建

```powershell
py -3.13 .\batch_build.py --output-dir <输出目录> <GS工程目录1> <GS工程目录2>
```

## 6. 验证方式

当前导出后至少执行以下结构校验：

```text
Scratch Parser：sb3Errors: []
```

同时建议对重点项目检查：

- 角色数量、名称、初始坐标、造型和图层；
- 变量与监视器是否显示正确；
- 多个绿旗、按键、点击、广播脚本是否均存在；
- 关键的角色选择菜单，例如“碰到某角色”；
- 绿旗启动后的实际交互效果。

## 7. 当前边界

该优化链路显著提高了结构与显示还原度，但“Parser 通过”仅说明 SB3 格式合法，不等同于所有项目的运行行为已经完全等价。

对于复杂项目，仍应使用本地 Scratch VM 或浏览器运行检查关键事件、变量变化、角色交互、广播和自定义积木行为。
