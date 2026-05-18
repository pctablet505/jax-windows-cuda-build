licenses(["restricted"])  # NVIDIA proprietary license

filegroup(
    name = "bin/nvdisasm",
    srcs = ["bin/nvdisasm.exe"],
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
