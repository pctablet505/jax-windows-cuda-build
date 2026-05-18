licenses(["restricted"])  # NVIDIA proprietary license

filegroup(
    name = "nvcc",
    srcs = ["bin/nvcc.exe"],
    visibility = ["//visibility:public"],
)

filegroup(
    name = "bin2c",
    srcs = ["bin/bin2c.exe"],
    visibility = ["//visibility:public"],
)

filegroup(
    name = "fatbinary",
    srcs = ["bin/fatbinary.exe"],
    visibility = ["//visibility:public"],
)

filegroup(
    name = "link_stub",
    srcs = ["bin/cudafe++.exe"],
    visibility = ["//visibility:public"],
)

filegroup(
    name = "nvlink",
    srcs = ["bin/nvlink.exe"],
    visibility = ["//visibility:public"],
)

filegroup(
    name = "nvprune",
    srcs = ["bin/nvcc.exe"],
    visibility = ["//visibility:public"],
)


cc_library(
    name = "nvptxcompiler",
    visibility = ["//visibility:public"],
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
