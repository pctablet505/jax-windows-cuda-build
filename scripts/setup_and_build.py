#!/usr/bin/env python3
"""
One-shot setup and build script for JAX with CUDA on Windows.

Prerequisites:
- Python 3.13+ installed
- LLVM/Clang installed (e.g., C:\Program Files\LLVM)
- Bazelisk available
- Git Bash or MSYS2
- CUDA-capable NVIDIA GPU + drivers (for runtime, not build)

Usage:
    python scripts/setup_and_build.py --jax-src C:\path\to\jax-src

This script will:
1. Download Windows CUDA 13.2.1 redistributions
2. Create local Bazel repos for CUDA components
3. Patch rules_ml_toolchain for Windows + CUDA 13 support
4. Generate .jax_configure.bazelrc with correct escaping
5. Build //jaxlib/tools:jaxlib_wheel
"""

import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys
import urllib.request
import zipfile

# CUDA 13.2.1 Windows redistribution URLs
# These are the .zip archives from NVIDIA's CUDA redistribution
CUDA_COMPONENTS = {
    "cuda_cccl": "https://developer.download.nvidia.com/compute/cuda/redist/cuda_cccl/windows-x86_64/cuda_cccl-windows-x86_64-13.2.1-archive.zip",
    "cuda_crt": "https://developer.download.nvidia.com/compute/cuda/redist/cuda_crt/windows-x86_64/cuda_crt-windows-x86_64-13.2.1-archive.zip",
    "cuda_cublas": "https://developer.download.nvidia.com/compute/cuda/redist/cuda_cublas/windows-x86_64/cuda_cublas-windows-x86_64-13.2.1-archive.zip",
    "cuda_cudart": "https://developer.download.nvidia.com/compute/cuda/redist/cuda_cudart/windows-x86_64/cuda_cudart-windows-x86_64-13.2.1-archive.zip",
    "cuda_cudnn": "https://developer.download.nvidia.com/compute/cuda/redist/cuda_cudnn/windows-x86_64/cuda_cudnn-windows-x86_64-9.12.0-archive.zip",
    "cuda_cufft": "https://developer.download.nvidia.com/compute/cuda/redist/cuda_cufft/windows-x86_64/cuda_cufft-windows-x86_64-13.2.1-archive.zip",
    "cuda_cupti": "https://developer.download.nvidia.com/compute/cuda/redist/cuda_cupti/windows-x86_64/cuda_cupti-windows-x86_64-13.2.1-archive.zip",
    "cuda_curand": "https://developer.download.nvidia.com/compute/cuda/redist/cuda_curand/windows-x86_64/cuda_curand-windows-x86_64-13.2.1-archive.zip",
    "cuda_cusolver": "https://developer.download.nvidia.com/compute/cuda/redist/cuda_cusolver/windows-x86_64/cuda_cusolver-windows-x86_64-13.2.1-archive.zip",
    "cuda_cusparse": "https://developer.download.nvidia.com/compute/cuda/redist/cuda_cusparse/windows-x86_64/cuda_cusparse-windows-x86_64-13.2.1-archive.zip",
    "cuda_nvcc": "https://developer.download.nvidia.com/compute/cuda/redist/cuda_nvcc/windows-x86_64/cuda_nvcc-windows-x86_64-13.2.1-archive.zip",
    "cuda_nvdisasm": "https://developer.download.nvidia.com/compute/cuda/redist/cuda_nvdisasm/windows-x86_64/cuda_nvdisasm-windows-x86_64-13.2.1-archive.zip",
    "cuda_nvjitlink": "https://developer.download.nvidia.com/compute/cuda/redist/cuda_nvjitlink/windows-x86_64/cuda_nvjitlink-windows-x86_64-13.2.1-archive.zip",
    "cuda_nvml": "https://developer.download.nvidia.com/compute/cuda/redist/cuda_nvml/windows-x86_64/cuda_nvml-windows-x86_64-13.2.1-archive.zip",
    "cuda_nvprune": "https://developer.download.nvidia.com/compute/cuda/redist/cuda_nvprune/windows-x86_64/cuda_nvprune-windows-x86_64-13.2.1-archive.zip",
    "cuda_nvrtc": "https://developer.download.nvidia.com/compute/cuda/redist/cuda_nvrtc/windows-x86_64/cuda_nvrtc-windows-x86_64-13.2.1-archive.zip",
    "cuda_nvtx": "https://developer.download.nvidia.com/compute/cuda/redist/cuda_nvtx/windows-x86_64/cuda_nvtx-windows-x86_64-13.2.1-archive.zip",
    "cuda_profiler": "https://developer.download.nvidia.com/compute/cuda/redist/cuda_profiler/windows-x86_64/cuda_profiler-windows-x86_64-13.2.1-archive.zip",
}

# Components that don't have Windows redists (use empty stubs)
DUMMY_COMPONENTS = [
    "cuda_driver", "cuda_nccl", "cuda_nvptxcompiler", "cuda_nvvm", "cuda_umd_redist_json"
]

# Components with .lib files in lib/x64/
LIB_COMPONENTS = {
    "cuda_cublas": ["cublas", "cublasLt"],
    "cuda_cudart": ["cudart"],
    "cuda_cudnn": ["cudnn"],
    "cuda_cufft": ["cufft"],
    "cuda_curand": ["curand"],
    "cuda_cusolver": ["cusolver"],
    "cuda_cusparse": ["cusparse"],
    "cuda_nvrtc": ["nvrtc"],
}

# Components with .lib files in lib/ (not lib/x64/)
LIB_SPECIAL = {
    "cuda_cupti": ["cupti"],
}


def download_file(url, dest):
    print(f"Downloading {url} ...")
    urllib.request.urlretrieve(url, dest)
    print(f"  -> {dest}")


def extract_zip(zip_path, extract_to):
    with zipfile.ZipFile(zip_path, 'r') as z:
        z.extractall(extract_to)


def find_extracted_dir(parent):
    """Find the single extracted directory inside parent."""
    dirs = [d for d in os.listdir(parent) if os.path.isdir(os.path.join(parent, d))]
    if len(dirs) == 1:
        return os.path.join(parent, dirs[0])
    return parent


def create_build_file(component_name, extracted_dir):
    """Generate a BUILD file for a CUDA component repo."""
    lines = ['licenses(["restricted"])  # NVIDIA proprietary license\n']

    # Add cc_import for libraries
    if component_name in LIB_COMPONENTS:
        for lib in LIB_COMPONENTS[component_name]:
            lines.append(f'cc_import(\n    name = "{lib}_lib",\n    interface_library = "lib/x64/{lib}.lib",\n)\n')
        deps = ", ".join([f'":{lib}_lib"' for lib in LIB_COMPONENTS[component_name]])
        lines.append(f'cc_library(\n    name = "{component_name.replace("cuda_", "")}",\n    visibility = ["//visibility:public"],\n    deps = [{deps}],\n)\n')
    elif component_name in LIB_SPECIAL:
        for lib in LIB_SPECIAL[component_name]:
            lines.append(f'cc_import(\n    name = "{lib}_lib",\n    interface_library = "lib/{lib}.lib",\n)\n')
        deps = ", ".join([f'":{lib}_lib"' for lib in LIB_SPECIAL[component_name]])
        lines.append(f'cc_library(\n    name = "{component_name.replace("cuda_", "")}",\n    visibility = ["//visibility:public"],\n    deps = [{deps}],\n)\n')

    # Add filegroups for binary-only components
    if component_name == "cuda_nvcc":
        for tool in ["nvcc", "bin2c", "fatbinary"]:
            lines.append(f'filegroup(\n    name = "{tool}",\n    srcs = ["bin/{tool}.exe"],\n    visibility = ["//visibility:public"],\n)\n')
    elif component_name == "cuda_nvdisasm":
        lines.append('filegroup(\n    name = "bin/nvdisasm",\n    srcs = ["bin/nvdisasm.exe"],\n    visibility = ["//visibility:public"],\n)\n')
    elif component_name == "cuda_nvprune":
        lines.append('filegroup(\n    name = "nvprune",\n    srcs = ["bin/nvprune.exe"],\n    visibility = ["//visibility:public"],\n)\n')

    # Add header_list and headers (all repos need these)
    lines.append('filegroup(\n    name = "header_list",\n    srcs = glob(["include/**/*.h", "include/*.h"], allow_empty = True),\n    visibility = ["@local_config_cuda//cuda:__pkg__"],\n)\n')
    lines.append('cc_library(\n    name = "headers",\n    hdrs = [":header_list"],\n    includes = ["include"],\n    include_prefix = "third_party/gpus/cuda/include",\n    strip_include_prefix = "include",\n    visibility = ["@local_config_cuda//cuda:__pkg__"],\n)\n')

    return "\n".join(lines)


def create_dummy_build(component_name):
    lines = ['licenses(["restricted"])  # NVIDIA proprietary license\n']
    lines.append('cc_library(\n    name = "lib",\n    visibility = ["//visibility:public"],\n)\n')
    lines.append('filegroup(\n    name = "header_list",\n    srcs = [],\n    visibility = ["@local_config_cuda//cuda:__pkg__"],\n)\n')
    lines.append('cc_library(\n    name = "headers",\n    hdrs = [],\n    includes = ["include"],\n    include_prefix = "third_party/gpus/cuda/include",\n    strip_include_prefix = "include",\n    visibility = ["@local_config_cuda//cuda:__pkg__"],\n)\n')
    return "\n".join(lines)


def setup_cuda_repos(base_dir):
    """Download and set up local CUDA Bazel repos."""
    repos_dir = os.path.join(base_dir, "cuda-windows-repos")
    os.makedirs(repos_dir, exist_ok=True)

    for component, url in CUDA_COMPONENTS.items():
        repo_dir = os.path.join(repos_dir, component)
        if os.path.exists(os.path.join(repo_dir, "BUILD")):
            print(f"Skipping {component} (already exists)")
            continue

        zip_name = os.path.basename(url)
        zip_path = os.path.join(repos_dir, zip_name)

        if not os.path.exists(zip_path):
            download_file(url, zip_path)

        extract_dir = os.path.join(repos_dir, f"{component}_extracted")
        os.makedirs(extract_dir, exist_ok=True)
        extract_zip(zip_path, extract_dir)

        src_dir = find_extracted_dir(extract_dir)
        os.makedirs(repo_dir, exist_ok=True)

        # Move contents to repo_dir
        for item in os.listdir(src_dir):
            shutil.move(os.path.join(src_dir, item), os.path.join(repo_dir, item))

        shutil.rmtree(extract_dir)

        # Write BUILD, WORKSPACE, version.bzl
        with open(os.path.join(repo_dir, "BUILD"), "w") as f:
            f.write(create_build_file(component, repo_dir))
        with open(os.path.join(repo_dir, "WORKSPACE"), "w") as f:
            f.write("")
        with open(os.path.join(repo_dir, "version.bzl"), "w") as f:
            version = "13.2.1"
            if component == "cuda_cudnn":
                version = "9.12.0"
            f.write(f'VERSION = "{version}"\n')

        print(f"Set up {component}")

    # Create dummy repos for components without Windows redists
    for component in DUMMY_COMPONENTS:
        repo_dir = os.path.join(repos_dir, component)
        if os.path.exists(os.path.join(repo_dir, "BUILD")):
            continue
        os.makedirs(repo_dir, exist_ok=True)
        with open(os.path.join(repo_dir, "BUILD"), "w") as f:
            f.write(create_dummy_build(component))
        with open(os.path.join(repo_dir, "WORKSPACE"), "w") as f:
            f.write("")
        with open(os.path.join(repo_dir, "version.bzl"), "w") as f:
            f.write('VERSION = "0"\n')
        print(f"Set up dummy {component}")

    return repos_dir


def generate_overrides(repos_dir):
    """Generate --override_repository flags."""
    lines = []
    for name in sorted(os.listdir(repos_dir)):
        repo_path = os.path.join(repos_dir, name)
        if os.path.isdir(repo_path):
            # Use forward slashes for Bazel
            fwd = repo_path.replace("\\", "/")
            lines.append(f"--override_repository={name}={fwd}")
    return "\n".join(lines)


def patch_rules_ml_toolchain(jax_src, patches_dir):
    """Apply patches to rules_ml_toolchain from the downloaded external repo."""
    # Find the rules_ml_toolchain external repo
    bazel_cache = os.path.expanduser("~/_bazel_" + os.getlogin())
    # Try to find the actual cache dir
    candidates = [d for d in os.listdir(os.path.expanduser("~")) if d.startswith("_bazel_")]
    if not candidates:
        raise RuntimeError("Cannot find Bazel cache directory")
    bazel_base = os.path.join(os.path.expanduser("~"), candidates[0])
    # Find the most recent external/rules_ml_toolchain
    toolchain_dirs = []
    for root, dirs, files in os.walk(bazel_base):
        if root.endswith("external/rules_ml_toolchain"):
            toolchain_dirs.append(root)
    if not toolchain_dirs:
        raise RuntimeError("Cannot find rules_ml_toolchain in Bazel cache. Run 'bazel build' first to populate it.")
    toolchain_dir = toolchain_dirs[0]

    patch_dir = os.path.join(jax_src, "rules_ml_toolchain_patched")
    if os.path.exists(patch_dir):
        shutil.rmtree(patch_dir)
    shutil.copytree(toolchain_dir, patch_dir)

    # Apply our patches
    shutil.copy(os.path.join(patches_dir, "cuda_configure.bzl"),
                os.path.join(patch_dir, "gpu", "cuda", "cuda_configure.bzl"))
    shutil.copy(os.path.join(patches_dir, "cuda_redist_versions.bzl"),
                os.path.join(patch_dir, "gpu", "cuda", "cuda_redist_versions.bzl"))
    shutil.copy(os.path.join(patches_dir, "BUILD.tpl"),
                os.path.join(patch_dir, "gpu", "cuda", "BUILD.tpl"))

    print(f"Patched rules_ml_toolchain -> {patch_dir}")
    return patch_dir


def generate_bazelrc(jax_src, clang_path):
    """Generate .jax_configure.bazelrc with correct Windows path escaping."""
    # Use forward slashes to avoid backslash escaping issues entirely
    clang_fwd = clang_path.replace("\\", "/")
    cxx_fwd = clang_fwd.replace("clang.exe", "clang++.exe")

    content = f"""build --repo_env=HERMETIC_PYTHON_VERSION=3.13
build --verbose_failures=true
build --config=clang_local
build --action_env=CLANG_COMPILER_PATH="{clang_fwd}"
build --repo_env=CC="{clang_fwd}"
build --repo_env=CXX="{cxx_fwd}"
build --repo_env=BAZEL_COMPILER="{clang_fwd}"
build --config=clang
build --config=mkl_open_source_only
build --config=avx_windows
build --enable_runfiles=no
build --compiler=clang-cl
build --copt=-D__PRFCHWINTRIN_H
"""
    rc_path = os.path.join(jax_src, ".jax_configure.bazelrc")
    with open(rc_path, "w") as f:
        f.write(content)
    print(f"Generated {rc_path}")


def build_jaxlib(jax_src, patch_dir, overrides_path, bazelisk):
    """Run the Bazel build."""
    overrides = ""
    if os.path.exists(overrides_path):
        with open(overrides_path) as f:
            overrides = " ".join(line.strip() for line in f if line.strip())

    cmd = [
        bazelisk, "build",
        "//jaxlib/tools:jaxlib_wheel",
        "--config=cuda13",
        "--config=nonccl",
        "--config=cuda_libraries_from_stubs",
        "--repo_env=HERMETIC_CUDA_VERSION=13.2.1",
        "--repo_env=HERMETIC_CUDNN_VERSION=9.12.0",
        "--repo_env=TF_NEED_CUDA=1",
        f"--override_repository=rules_ml_toolchain={patch_dir}",
    ] + overrides.split() + [
        "--enable_runfiles=no",
    ]

    print("Running build command:")
    print(" ".join(cmd))
    print()
    subprocess.run(cmd, cwd=jax_src, check=True)


def main():
    parser = argparse.ArgumentParser(description="Build JAX with CUDA on Windows")
    parser.add_argument("--jax-src", required=True, help="Path to JAX source directory")
    parser.add_argument("--clang", default=r"C:\Program Files\LLVM\bin\clang.exe", help="Path to clang.exe")
    parser.add_argument("--bazelisk", default="bazelisk", help="Path to bazelisk executable")
    parser.add_argument("--skip-download", action="store_true", help="Skip downloading CUDA redists (reuse existing)")
    parser.add_argument("--build-only", action="store_true", help="Skip setup, just build")
    args = parser.parse_args()

    jax_src = os.path.abspath(args.jax_src)
    base_dir = os.path.dirname(os.path.abspath(__file__))
    patches_dir = os.path.join(base_dir, "..", "patches")

    if not args.build_only:
        print("=== Step 1: Setting up CUDA repos ===")
        repos_dir = setup_cuda_repos(base_dir)

        print("\n=== Step 2: Generating override flags ===")
        overrides = generate_overrides(repos_dir)
        overrides_path = os.path.join(base_dir, "cuda-overrides.txt")
        with open(overrides_path, "w") as f:
            f.write(overrides)
        print(f"Wrote {overrides_path}")

        print("\n=== Step 3: Patching rules_ml_toolchain ===")
        patch_dir = patch_rules_ml_toolchain(jax_src, patches_dir)

        print("\n=== Step 4: Generating .jax_configure.bazelrc ===")
        generate_bazelrc(jax_src, args.clang)
    else:
        overrides_path = os.path.join(base_dir, "cuda-overrides.txt")
        patch_dir = os.path.join(jax_src, "rules_ml_toolchain_patched")

    print("\n=== Step 5: Building jaxlib wheel ===")
    build_jaxlib(jax_src, patch_dir, overrides_path, args.bazelisk)

    wheel_dir = os.path.join(jax_src, "bazel-bin", "jaxlib", "tools", "dist")
    print(f"\n=== Build complete! ===")
    print(f"Wheel location: {wheel_dir}")
    for f in os.listdir(wheel_dir):
        if f.endswith(".whl"):
            print(f"  {f}")


if __name__ == "__main__":
    main()
