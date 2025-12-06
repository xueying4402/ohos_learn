# FFI Demo：用 C + GN + Ninja + Python 打通调用链

## 1. 项目概览

本仓库是一个**极简但端到端完整**的示例，用来演示：

- 在 **C 语言**中实现核心业务逻辑（`impl.c`）。
- 用一个稳定的 **FFI（Foreign Function Interface）封装层** 暴露 C 接口（`ffi.c`）。
- 使用 **GN + Ninja** 自动化构建生成一个共享库（`.so`）。
- 在 **Python** 中通过 `ctypes` 加载并调用这个共享库。

整体调用链如下：

```text
Python (ctypes)
    ↓
共享库 (ffi_demo.so / libffi_demo.so)
    ↓
FFI 包装层 (ffi.c) – 只使用简单 C ABI 类型
    ↓
核心实现 (impl.c)
```

这个 toy 项目的目标是：

1. 帮你在一个**完全可控、很小的代码仓库**里，摸清 GN + Ninja 的基本用法；
2. 理解 FFI 层如何把“业务逻辑”与“跨语言绑定”解耦；
3. 体验从 C 到 Python 的跨语言调用链，为后续理解 N-API、Cangjie FFI、OpenHarmony 的大型工程打基础。

---

## 2. 目录结构说明

当前目录结构（略化版）：

```text
.
├── .gn                       # 标记 GN 的源码根目录（source root）
├── BUILD.gn                  # 根 BUILD，定义 group("all") 等入口 target
├── build/
│   ├── BUILDCONFIG.gn        # 全局构建配置（默认 toolchain / config）
│   ├── BUILD.gn              # 为 build/ 目录本身定义的 GN 目标（可选）
│   └── toolchain/
│       └── BUILD.gn          # 自定义 GCC toolchain 描述
├── c/
│   ├── BUILD.gn              # 定义 shared_library("ffi_demo")
│   ├── impl.h                # 核心 C 函数声明
│   ├── impl.c                # 业务逻辑实现（纯 C）
│   └── ffi.c                 # FFI 包装层，对外暴露稳定 C ABI
└── python/
    └── invoke_c_ffi_impl.py  # Python 示例，使用 ctypes 调用共享库
```

### 2.1 C 侧文件关系

- **`impl.h`**  
  声明核心业务函数，例如：

  ```c
  double compute_average(const int *values, size_t length);
  void   to_upper_inplace(char *s);
  ```

- **`impl.c`**  
  只关心业务逻辑，不关心 Python 或其他语言。

- **`ffi.c`**  
  暴露一个干净的 C ABI 作为 FFI 接口，例如：

  ```c
  double ffi_compute_average(const int *values, size_t length);
  void   ffi_to_upper_inplace(char *s);
  ```

  内部仅仅转调 `impl.c` 中的实现。  
  这种“**impl 层 + ffi 层**”的分层模式，在 OpenHarmony / N-API / Cangjie FFI 等工程里非常常见。

### 2.2 Python 侧

- **`python/invoke_c_ffi_impl.py`**  
  通过 `ctypes.CDLL` 加载 `.so`，声明 C 函数签名，并提供更 Python 友好的包装：

  ```python
  def py_compute_average(values: list[int]) -> float: ...
  def py_to_upper_inplace(s: str) -> str: ...
  ```

  运行该脚本会：

  - 使用 C 代码计算一个 Python 列表的平均值；
  - 使用 C 代码就地把字符串转成大写。

---

## 3. 什么是 GN？

### 3.1 GN 的定位

GN 的全称就是 **“Generate Ninja”**，是 Google 为 Chromium 项目设计的一个**元构建系统（meta-build system）**：  
它本身不直接编译代码，而是：

- 读取你写的 `BUILD.gn` / `.gni` 文件；
- 生成底层的 **Ninja 构建文件**；
- 再由 Ninja 负责真正的编译和链接。citeturn0search5turn0search25  

GN 的官方描述是：

> GN is a meta-build system that generates [Ninja](https://ninja-build.org) build files so that you can build Chromium with Ninja. citeturn0search25  

GN 主要特点：

- 只生成 Ninja 文件，目标很单一；
- 语法是一门非常小的 DSL，专门用于描述 C/C++/Rust 等语言的 target 和依赖关系；
- 支持多构建目录、多 toolchain、多配置（debug/release 等）并行存在。citeturn0search0turn0search14turn0search24  

官方文档入口：

- GN README（What is GN?）  
  https://gn.googlesource.com/gn/+/main/docs/quick_start.md

### 3.2 在本项目中的角色

在本 FFI demo 里，GN 负责的事情只有两件：

1. 把 `c/impl.c` + `c/ffi.c` 描述成一个 `shared_library("ffi_demo")` 目标；
2. 把这些描述翻译成 Ninja 文件（写在 `out/` 目录中）。

你看到的关键文件：

- 根目录 `.gn`：告诉 GN“这里是工程源根”，并指定 `build/BUILDCONFIG.gn`；
- `build/BUILDCONFIG.gn`：定义默认 toolchain（`//build/toolchain:gcc`）和默认 config；
- `build/toolchain/BUILD.gn`：描述一套极简的 **GCC toolchain**，即 “用什么命令把 `.c` 编成 `.o`，再怎样链接成 `.so`”；
- `c/BUILD.gn`：使用 `shared_library("ffi_demo")` 定义共享库 target。

可以把它理解为：**一个极小号的 Chromium / OpenHarmony GN 工程缩影**。

---

## 4. 什么是 Ninja？

### 4.1 Ninja 的定位

**Ninja** 是一个专注于**高构建速度**的底层构建系统：

- 读取 `.ninja` 文件（通常由 CMake、GN、Meson 等工具生成）；
- 负责在文件依赖图上做增量构建（只编译真正需要重新编译的文件）；
- 被广泛用于构建 Google Chrome、Android、LLVM 等大型项目。

Ninja 官方主页的介绍是：

> Ninja is a small build system with a focus on speed.

更多资料：

- Ninja 官方网站  
  https://ninja-build.org

### 4.2 在本项目中的角色

在本项目中：

1. GN 根据 `BUILD.gn` 生成 `out/` 下的一系列 `.ninja` 文件；

   ```shell
   cd ffi
   gn gen out
   ```

2. 你手动调用：

   ```bash
   ninja -C out ffi_demo
   ```

   Ninja 负责：

   - 调用 `gcc` 把 `impl.c` 和 `ffi.c` 编译成 `.o`；
   - 再把 `.o` 链接成 `ffi_demo.so`（或 `libffi_demo.so`）。

可以理解为：

> **GN 负责“写 makefile”（但写的是 ninja 文件），  
> Ninja 负责“真正执行编译命令”。**

---

## 5. 构建与运行步骤

### 5.1 环境准备

需要安装：

- C 编译器（GCC 或 Clang）；
- [GN](https://gn.googlesource.com/gn/)；
- [Ninja](https://ninja-build.org/)
- Python 3（自带 `ctypes` 模块即可）。

可以用以下命令确认：

```bash
gn --version
ninja --version
python3 --version
```

### 5.2 使用 GN 生成构建目录

在**项目根目录**（有 `.gn` 的那一层）执行：

```bash
cd /home/xvv/ffi   # 或者你的实际路径

# 生成 out 目录中的 Ninja 构建文件
gn gen out
```

这一命令会：

- 把 `/home/xvv/ffi` 视为 GN 的源码根目录；
- 解析根 `BUILD.gn`、`build/BUILDCONFIG.gn`、`build/toolchain/BUILD.gn`、`c/BUILD.gn` 等文件；
- 在 `out/` 目录下生成对应的 `.ninja` 文件。

之后如果只是改代码（不改构建配置），一般不需要每次都手动 `gn gen`，Ninja 会在需要时自动重新生成。

### 5.3 使用 Ninja 编译共享库

仍然在项目根目录：

```bash
# 构建 shared_library("ffi_demo") 这个 target
ninja -C out ffi_demo

# 或者构建 group("all") 中的所有目标
# ninja -C out all
```

完成后，`out/` 目录中会出现构建产物，例如：

- `ffi_demo.so`（或 `libffi_demo.so`）
- `obj/c/impl.o` / `obj/c/ffi.o` 等中间文件

名称取决于 `build/toolchain/BUILD.gn` 的 `solink` 工具中 `outputs` 的写法。

### 5.4 运行 Python 示例

切换到 `python/` 目录：

```bash
cd python
```

有两种常见方式让 Python 找到 `.so`：

1. **直接复制/软链接 `.so` 到当前目录**，然后在脚本里写：

   ```python
   lib = CDLL("./ffi_demo.so")
   # 或 "./libffi_demo.so"
   ```

2. **从 `../out/` 直接加载**，比如在 `invoke_c_ffi_impl.py` 中使用：

   ```python
   import os
   from ctypes import CDLL
   
   BASE_DIR = os.path.dirname(os.path.abspath(__file__))
   LIB_PATH = os.path.join(BASE_DIR, "..", "out", "ffi_demo.so")
   
   lib = CDLL(LIB_PATH)
   ```

然后运行：

```bash
python3 invoke_c_ffi_impl.py
```

如果一切正常，你会看到类似输出：

```text
Average of [1, 2, 3, 4, 5] = 3.0
Before: Hello, Foreign Function!
After : HELLO, FOREIGN FUNCTION!
```

如果报错说找不到 `.so`，通常是：

- 实际生成的文件名不同（`ffi_demo.so` vs `libffi_demo.so`）；
- `CDLL()` 使用的相对路径和当前工作目录不一致；

这时可以用 `ls out` 看一下真实文件名，然后在 Python 里用绝对路径加载。

---

## 6. 如何在这个 Demo 基础上继续扩展？

这里给几个练习方向，和后续你在 OpenHarmony / N-API / Cangjie FFI 里能直接迁移的思路：

1. **扩展 C 侧逻辑**  

   - 在 `impl.c` 中增加更多函数（比如矩阵求和、字符串搜索等）；  
   - 在 `impl.h` 中添加声明；  
   - 在 `ffi.c` 中为它们提供一一对应的 FFI 包装。

2. **体验 `.gni` 模板复用**  

   - 新建一个 `ffi_lib.gni`，把“如何定义一个 FFI 共享库”的模式抽象成模板，例如：

     ```gn
     template("ffi_shared_lib") {
       shared_library(target_name) {
         sources = invoker.sources
         public  = invoker.public
       }
     }
     ```

   - 在 `c/BUILD.gn` 中用 `ffi_shared_lib("ffi_demo")` 来生成共享库。  

   - 这和 OpenHarmony 大量基于 `.gni` 的模板化写法是同一套思想。

3. **多构建目录 / 多配置**  

   - 尝试建立 `out/debug` 与 `out/release`：

     ```bash
     gn gen out/debug   --args='is_debug=true'
     gn gen out/release --args='is_debug=false'
     ```

   - 对比两种配置下，Ninja 实际调用编译器的命令区别（优化等级、调试信息等）。

4. **增加其他语言绑定**  

   - 在保持 FFI C 接口不变的前提下，为同一个 `.so` 增加：
     - Rust FFI 调用；
     - Node.js N-API 调用；
     - 甚至 Cangjie FFI 调用（从 HO S 的角度）。  
   - 你会发现，只要 FFI C 接口够干净，**上层语言绑定就变成“薄薄一层胶水”**。