licenses(["restricted"])  # NVIDIA proprietary license


cc_import(
    name = "cudart_lib",
    interface_library = "lib/x64/cudart.lib",
)


cc_library(
    name = "cudart",
    visibility = ["//visibility:public"],
    deps = [":cudart_lib"],
)


cc_library(
    name = "cuda_driver",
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
