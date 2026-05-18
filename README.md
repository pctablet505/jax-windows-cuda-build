# JAX Windows CUDA Build

Pre-built wheels and build tooling for JAX with CUDA support on Windows.

> **Status**: Successfully built `jaxlib` with CUDA 13.2.1 + cuDNN 9.12.0 on Windows x86_64 using Clang/LLVM.

---

## Quick Start (Pre-built Wheel)

If you just want to install the pre-built wheel:

```powershell
pip install jaxlib-0.10.1.dev0+selfbuilt-cp313-cp313-win_amd64.whl
pip install jax  # or install matching jax version from PyPI
```

> **Note**: This wheel requires an NVIDIA GPU with CUDA drivers installed at runtime. The CPU backend works without a GPU.

---

## Prerequisites for Building

| Tool | Version | Notes |
|------|---------|-------|
| Windows | 10/11 x86_64 | |
| Python | 3.13+ | Must match the wheel tag (cp313) |
| LLVM/Clang | 19.x | Install from [llvm.org](https://releases.llvm.org/) |
| Bazelisk | latest | `choco install bazelisk` or download from GitHub |
| Git Bash / MSYS2 | latest | For bash commands and path handling |
| Visual Studio Build Tools | 2022 | For MSVC headers/linker |
| NVIDIA GPU + Drivers | | Required only at runtime for GPU |

### Install Locations

Default paths assumed by the build scripts:
- Clang: `C:\Program Files\LLVM\bin\clang.exe`
- Bazelisk: available in `PATH`

---

## One-Shot Build

```bash
cd jax-windows-cuda-build
python scripts/setup_and_build.py --jax-src C:\path\to\jax-src
```

This single command will:
1. Download all Windows CUDA 13.2.1 redistributions (~2-3 GB)
2. Create local Bazel repos for each CUDA component
3. Patch `rules_ml_toolchain` for Windows + CUDA 13 support
4. Generate `.jax_configure.bazelrc` with correct path escaping
5. Run `bazel build //jaxlib/tools:jaxlib_wheel`

The built wheel will be at:
```
jax-src/bazel-bin/jaxlib/tools/dist/jaxlib-*.whl
```

### Build Options

```bash
# Use custom clang path
python scripts/setup_and_build.py --jax-src C:\jax-src --clang "C:\Custom\LLVM\bin\clang.exe"

# Skip downloads (reuse existing CUDA repos)
python scripts/setup_and_build.py --jax-src C:\jax-src --skip-download

# Build only (skip setup if already done)
python scripts/setup_and_build.py --jax-src C:\jax-src --build-only
```

---

## Manual Build (Step-by-Step)

If you prefer to understand each step, or the automated script fails:

### Step 1: Clone JAX and XLA

```bash
git clone https://github.com/jax-ml/jax.git jax-src
cd jax-src
git submodule update --init --recursive
```

### Step 2: Download CUDA Windows Redistributions

Download the `.zip` archives from NVIDIA for CUDA 13.2.1:

```
cuda_cccl, cuda_crt, cuda_cublas, cuda_cudart, cuda_cudnn (9.12.0),
cuda_cufft, cuda_cupti, cuda_curand, cuda_cusolver, cuda_cusparse,
cuda_nvcc, cuda_nvdisasm, cuda_nvjitlink, cuda_nvml, cuda_nvprune,
cuda_nvrtc, cuda_nvtx, cuda_profiler
```

Extract each to its own folder under `cuda-windows-repos/<component>/`.

### Step 3: Create BUILD Files

Each repo needs `BUILD`, `WORKSPACE`, and `version.bzl`. See `cuda_repo_templates/` for examples.

Key requirements:
- `header_list` filegroup with `glob(["include/**/*.h"])`
- `headers` cc_library with `include_prefix = "third_party/gpus/cuda/include"` and `strip_include_prefix = "include"`
- `cc_import` for `.lib` files (Windows uses `.lib` interface libraries, not `.so`)

### Step 4: Patch rules_ml_toolchain

The hermetic CUDA rules don't support Windows or CUDA 13.2 out of the box. Apply these patches:

| File | Patch | Why |
|------|-------|-----|
| `gpu/cuda/cuda_configure.bzl` | `_find_cc()` bypass `which()` for absolute paths | `where.exe` on Windows fails on paths with spaces |
| `gpu/cuda/cuda_redist_versions.bzl` | Add `"13.2": "9.2"` to `PTX_VERSION_DICT` | CUDA 13.2 PTX version unknown |
| `gpu/cuda/BUILD.tpl` | `int(_cudart_version.split(".")[0])` instead of `int(_cudart_version)` | Version is `"13.2.1"`, not `"13"` |

Copy the patched files from `patches/` in this repo.

### Step 5: Generate `.jax_configure.bazelrc`

**Critical**: Use forward slashes or double-backslashes. Single backslashes inside quotes are parsed as escape sequences by Bazel.

```bazel
build --repo_env=HERMETIC_PYTHON_VERSION=3.13
build --config=clang_local
build --action_env=CLANG_COMPILER_PATH="C:/Program Files/LLVM/bin/clang.exe"
build --repo_env=CC="C:/Program Files/LLVM/bin/clang.exe"
build --repo_env=CXX="C:/Program Files/LLVM/bin/clang++.exe"
build --repo_env=BAZEL_COMPILER="C:/Program Files/LLVM/bin/clang.exe"
build --config=clang
build --config=mkl_open_source_only
build --config=avx_windows
build --enable_runfiles=no
build --compiler=clang-cl
build --copt=-D__PRFCHWINTRIN_H
```

### Step 6: Build

```bash
bazel build //jaxlib/tools:jaxlib_wheel \
  --config=cuda13 \
  --config=nonccl \
  --config=cuda_libraries_from_stubs \
  --repo_env=HERMETIC_CUDA_VERSION=13.2.1 \
  --repo_env=HERMETIC_CUDNN_VERSION=9.12.0 \
  --repo_env=TF_NEED_CUDA=1 \
  --override_repository=rules_ml_toolchain=C:/path/to/patched/rules_ml_toolchain \
  $(cat cuda-overrides.txt | tr '\n' ' ') \
  --enable_runfiles=no
```

---

## Known Issues & Workarounds

### 1. `where.exe` fails on paths with spaces

**Symptom**: `Cannot find C:ackslash Program backslash Files backslash ...`

**Fix**: Patched `_find_cc()` in `cuda_configure.bzl` to check if the path is absolute and exists before calling `which()`.

### 2. `int("13.2.1")` crashes in BUILD.tpl

**Symptom**: `Error in int: invalid base-10 literal: "13.2.1"`

**Fix**: Changed `int(_cudart_version)` to `int(_cudart_version.split(".")[0])` in `BUILD.tpl`.

### 3. Missing `header_list` / `headers` targets

**Symptom**: `no such target '@@cuda_curand//:header_list'`

**Fix**: All local CUDA repos must export both `header_list` (filegroup) and `headers` (cc_library with proper `include_prefix`).

### 4. Path escaping in `.bazelrc`

**Symptom**: `C:Program FilesLLVMbinclang.exe` (backslashes consumed as escapes)

**Fix**: Use forward slashes (`C:/Program Files/LLVM/bin/clang.exe`) or double backslashes in `.bazelrc` files.

### 5. `cuda_profiler_api` downloads Linux tarball

**Symptom**: Bazel tries to download `cuda_profiler_api` Linux `.tar.xz` even with overrides.

**Fix**: Add a dummy `cuda_profiler_api` local repo with empty `header_list`, or patch `rules_ml_toolchain` to skip the download. The automated script includes this.

---

## Release Notes

### v0.10.1.dev0+cuda13.2.1 (2025-05-18)

- **JAX version**: 0.10.1.dev0+54e9c6543
- **CUDA version**: 13.2.1
- **cuDNN version**: 9.12.0
- **Python**: 3.13
- **Compiler**: Clang/LLVM 19.1.7 (clang-cl)
- **Platform**: Windows x86_64

**Wheel**: `jaxlib-0.10.1.dev0+selfbuilt-cp313-cp313-win_amd64.whl` (66 MB)

**Build flags used**:
```
--config=cuda13 --config=nonccl --config=cuda_libraries_from_stubs
--compiler=clang-cl --copt=-D__PRFCHWINTRIN_H
```

---

## File Layout

```
jax-windows-cuda-build/
├── README.md                          # This file
├── scripts/
│   └── setup_and_build.py             # One-shot build script
├── patches/
│   ├── cuda_configure.bzl             # Patched compiler detection
│   ├── cuda_redist_versions.bzl       # CUDA 13.2.1 + PTX versions
│   └── BUILD.tpl                      # Fixed version parsing
├── cuda_repo_templates/               # BUILD templates for each CUDA component
│   ├── cuda_cudart/BUILD
│   ├── cuda_cublas/BUILD
│   └── ...
└── wheels/
    └── jaxlib-0.10.1.dev0+selfbuilt-cp313-cp313-win_amd64.whl
```

---

## License

The patches and build scripts are provided as-is for the JAX community.
CUDA components are subject to NVIDIA's license terms.
