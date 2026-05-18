licenses(["restricted"])  # NVIDIA proprietary license


cc_import(
    name = "cusolver_lib",
    interface_library = "lib/x64/cusolver.lib",
)


cc_library(
    name = "cusolver",
    visibility = ["//visibility:public"],
    deps = [":cusolver_lib"],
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
