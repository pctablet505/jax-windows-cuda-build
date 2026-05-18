licenses(["restricted"])  # NVIDIA proprietary license


cc_library(
    name = "nvidia_driver",
    visibility = ["//visibility:public"],
)

cc_library(
    name = "nvidia_ptxjitcompiler",
    visibility = ["//visibility:public"],
)

config_setting(
    name = "cuda_umd_libs",
    values = {"define": "cuda_umd_libs=true"},
    visibility = ["//visibility:public"],
)
filegroup(
    name = "header_list",
    srcs = glob(["include/**/*.h", "include/*.h"], allow_empty = True),
    visibility = ["@local_config_cuda//cuda:__pkg__"],
)
cc_library(
    name = "headers",
    hdrs = [":header_list"],
    includes = ["include"],
    include_prefix = "third_party/gpus/cuda/include",
    strip_include_prefix = "include",
    visibility = ["@local_config_cuda//cuda:__pkg__"],
)
