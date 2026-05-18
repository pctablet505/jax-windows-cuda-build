licenses(["restricted"])  # NVIDIA proprietary license

cc_import(
    name = "cudnn_lib",
    interface_library = "lib/x64/cudnn.lib",
)

cc_library(
    name = "cudnn",
    visibility = ["//visibility:public"],
    deps = [":cudnn_lib"],
)


cc_library(
    name = "headers",
    hdrs = glob(["include/**/*.h", "include/*.h"]),
    includes = ["include"],
    visibility = ["//visibility:public"],
)
filegroup(
    name = "header_list",
    srcs = glob(["include/**/*.h", "include/*.h"], allow_empty = True),
    visibility = ["@local_config_cuda//cuda:__pkg__"],
)
