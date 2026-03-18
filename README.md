## Installation

If you installed goboscript using the auto-install script, then sb2gs should be already installed.

Install uv and run.

```shell
uv tool install git+https://github.com/aspizu/sb2gs
```

## Usage

```
usage: sb2gs [-h] [--overwrite] [--verify] input [output]
positional arguments:
  input
  output

options:
  -h, --help   show this help message and exit
  --overwrite
  --verify     Invoke goboscript to verify that the decompiled code is valid. This does not indicate that the decompiled code
               is equivalent to the original.
```

## 修改说明

### set_layer_order 语句移除

**修改内容**：
- 在 `src/sb2gs/decompile_sprite.py` 中，从 `decompile_sprite_properties()` 函数移除了 `set_layer_order` 语句的输出。

**修改原因**：
- Scratch 的底层 JSON 包含精灵图层顺序属性（`layerOrder`），但 goboscript 编译器不支持 `set_layer_order` 语句。
- goboscript 的全局作用域只允许定义资源（造型、声音）、变量和列表声明，不允许执行指令性语句。
- 如果输出 `set_layer_order` 语句，编译器会报错：`unrecognized token`。

**影响**：
- 生成的 `.gs` 文件能够被 goboscript 正常编译。
- 如果需要保留 Scratch 中的图层顺序，可以在导入 Goboscript 后手动调整。
