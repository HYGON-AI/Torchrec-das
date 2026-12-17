#!/usr/bin/env bash
# SPDX-License-Identifier: BSD-3-Clause
# SPDX-FileCopyrightText: Copyright (c) 2026 Hygon Information Technology Co., Ltd.

# 对平台 wheel (如 torchrec_dynamic_embedding) 执行 auditwheel repair, 生成 manylinux wheel;
# 纯 Python wheel (如 torchrec *-none-any.whl) 直接透传复制到输出目录。
# 用法: manylinux_repair.sh <输入目录> <输出目录>
# 依赖: 调用方需预先安装 auditwheel、patchelf

# DTK 运行环境 (HIP/ROCm 库路径); env.sh 可能引用未初始化变量,
# 必须在 set -u 之前加载, 否则报 unbound variable
if [ -f /opt/dtk/env.sh ]; then
  # shellcheck disable=SC1091
  source /opt/dtk/env.sh
fi

set -euo pipefail

IN_DIR="${1:?用法: $0 <输入目录> <输出目录>}"
OUT_DIR="${2:?用法: $0 <输入目录> <输出目录>}"
PYTHON_BIN="python3"

# 依赖库搜索路径, 供 auditwheel 解析 wheel 内 .so 的依赖
TORCH_PATH=$("$PYTHON_BIN" -c "import os, torch; print(os.path.dirname(torch.__file__))")
TORCH_LIBS=$("$PYTHON_BIN" -c "import os, torch; print(os.path.join(os.path.dirname(os.path.dirname(torch.__file__)), 'torch.libs'))")
export LD_LIBRARY_PATH="${TORCH_PATH}/lib:${TORCH_LIBS}:/opt/mpi/lib:${LD_LIBRARY_PATH:-}"

# glibc 版本 -> manylinux 平台标签, 如 manylinux_2_28_x86_64
GLIBC_VER=$(ldd --version | awk '{print $NF}' | head -n1 | tr -d '\n' | tr '.' '_')
PLAT="manylinux_${GLIBC_VER}_x86_64"

# HIP/ROCm/torch 运行时库由 HCU 驱动与 torch 环境提供, 不打进 wheel
excludes=(
  libgalaxyhip.so.5
  libamdhip64.so.5
  libamdhip64.so.6
  libMIOpen.so.1
  librccl.so.1
  libhipblas.so.0
  libhipblas.so.2
  libhipblaslt.so.0
  libhipfft.so.0
  libhipfft.so
  libhiprand.so.1
  libhipsolver.so.0
  libhipsparse.so.0
  libhipsparse.so.1
  libhipnn.so
  librocblas.so.0
  librocblas.so.4
  librocsolver.so.0
  librocfft.so.0
  librocrand.so.1
  librocsparse.so.0
  librocsparse.so.1
  librocm_smi64.so.2
  librocfft-device-0.so.0
  librocfft-device-1.so.0
  librocfft-device-2.so.0
  librocfft-device-3.so.0
  libc10.so
  libc10_hip.so
  libtorch_cpu.so
  libtorch_hip.so
  libtorch_python.so
  libtorch.so
  libomp.so
)

exclude_args=()
for lib in "${excludes[@]}"; do
  exclude_args+=(--exclude "${lib}")
done

mkdir -p "${OUT_DIR}"

shopt -s nullglob
wheels=("${IN_DIR}"/*.whl)
shopt -u nullglob
if [ ${#wheels[@]} -eq 0 ]; then
  echo "错误: ${IN_DIR} 中未找到 .whl 文件" >&2
  exit 1
fi

for whl in "${wheels[@]}"; do
  if [[ "$(basename "${whl}")" == *-none-any.whl ]]; then
    echo "跳过纯 Python wheel repair: $(basename "${whl}")"
    cp "${whl}" "${OUT_DIR}/"
  else
    echo "执行 auditwheel repair (${PLAT}): $(basename "${whl}")"
    "$PYTHON_BIN" -m auditwheel repair --plat "${PLAT}" --strip \
      "${exclude_args[@]}" \
      -w "${OUT_DIR}" "${whl}"
  fi
done
