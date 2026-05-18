licenses(["restricted"])  # NVIDIA proprietary license


cc_import(
    name = "cusparse_lib",
    interface_library = "lib/x64/cusparse.lib",
)


cc_library(
    name = "cusparse",
    visibility = ["//visibility:public"],
    deps = [":cusparse_lib"],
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
