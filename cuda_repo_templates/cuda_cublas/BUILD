licenses(["restricted"])  # NVIDIA proprietary license


cc_import(
    name = "cublas_lib",
    interface_library = "lib/x64/cublas.lib",
)


cc_import(
    name = "cublasLt_lib",
    interface_library = "lib/x64/cublasLt.lib",
)


cc_library(
    name = "cublas",
    visibility = ["//visibility:public"],
    deps = [":cublas_lib"],
)


cc_library(
    name = "cublasLt",
    visibility = ["//visibility:public"],
    deps = [":cublasLt_lib"],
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
