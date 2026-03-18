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

## 说明

- sb2gs **不会输出** `set_layer_order` 语句（精灵图层顺序），因为 **goboscript 不支持这个语句**。这确保了生成的 `.gs` 文件可以被编译。
- **修改原因**：Scratch 的底层 JSON 包含图层顺序属性，但 goboscript 编译器的全局作用域中只允许定义资源（造型、声音）和变量声明，不允许执行指令性语句。为了避免 "unrecognized token" 的语法错误，我们在反编译时移除了 `set_layer_order` 语句。
- 如果你的项目需要保留 Scratch 中的图层顺序，可以在导入 Goboscript 后手动调整。
```
