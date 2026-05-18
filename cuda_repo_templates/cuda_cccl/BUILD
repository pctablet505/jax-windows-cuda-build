licenses(["restricted"])  # NVIDIA proprietary license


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
