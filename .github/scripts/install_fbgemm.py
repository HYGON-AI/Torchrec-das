#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-3-Clause
# SPDX-FileCopyrightText: Copyright (c) 2026 Hygon Information Technology Co., Ltd.
"""从内网 simple 源按 DTK、PyTorch、Python 版本精准匹配并安装最新 fbgemm-gpu wheel。"""

from __future__ import annotations

from html.parser import HTMLParser
import os
import re
import ssl
import subprocess
import sys
import urllib.parse
import urllib.request


class _LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() != "a":
            return
        for k, v in attrs:
            if k.lower() == "href" and v:
                self.links.append(v)


def _version_key(version_str: str):
    try:
        from packaging.version import Version

        return Version(version_str)
    except Exception:
        return tuple(
            (0, int(tok)) if tok.isdigit() else (1, tok)
            for tok in re.split(r"([0-9]+)", version_str)
            if tok
        )


def main() -> None:
    pip_index_url = os.environ.get("PIP_INDEX_URL", "").strip()
    dtk_version = os.environ.get("DTK_VERSION", "").strip()
    torch_version = os.environ.get("TORCH_VERSION", "").strip()
    if not pip_index_url or not dtk_version or not torch_version:
        raise SystemExit(
            "缺少必要环境变量: PIP_INDEX_URL / DTK_VERSION / TORCH_VERSION"
        )

    dtk_tag = "dtk" + dtk_version.replace(".", "")
    torch_tag = "torch" + torch_version.replace(".", "")
    py_tag = f"cp{sys.version_info.major}{sys.version_info.minor}"

    pkg_url = f"{pip_index_url.rstrip('/')}/fbgemm-gpu/"
    print(
        f"[install_fbgemm] 查询 {pkg_url} (匹配 {dtk_tag}, {torch_tag}, {py_tag})",
        flush=True,
    )

    ctx = ssl._create_unverified_context()
    with urllib.request.urlopen(pkg_url, context=ctx, timeout=60) as resp:
        html = resp.read().decode("utf-8", errors="replace")

    parser = _LinkParser()
    parser.feed(html)

    all_wheels: list[str] = []
    candidates: list[tuple[object, str, str]] = []
    for href in parser.links:
        full_url = urllib.parse.urljoin(pkg_url, href)
        path = urllib.parse.unquote(urllib.parse.urlsplit(full_url).path)
        filename = path.rsplit("/", 1)[-1]
        if not (filename.startswith("fbgemm_gpu-") and filename.endswith(".whl")):
            continue
        all_wheels.append(filename)

        # 标准 wheel 命名: {dist}-{version}-{python}-{abi}-{platform}.whl
        parts = filename[:-4].split("-")
        if len(parts) < 5:
            continue
        version_str = parts[1]
        python_tags = parts[2].split(".")
        if py_tag not in python_tags and "py3" not in python_tags:
            continue

        local_parts = version_str.split("+", 1)[1].split(".") if "+" in version_str else []
        if dtk_tag in local_parts and torch_tag in local_parts:
            candidates.append((_version_key(version_str), filename, full_url))

    if not candidates:
        print(
            f"[install_fbgemm] 未找到匹配 {dtk_tag} / {torch_tag} / {py_tag} 的 fbgemm-gpu wheel",
            file=sys.stderr,
        )
        print(f"[install_fbgemm] 源中可用 wheel ({len(all_wheels)}):", file=sys.stderr)
        for name in all_wheels:
            print(f"  - {name}", file=sys.stderr)
        raise SystemExit(1)

    _, best_name, best_url = max(candidates, key=lambda item: item[0])
    print(f"[install_fbgemm] 选中最新 wheel: {best_name}", flush=True)

    subprocess.check_call(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "--no-cache-dir",
            "--force-reinstall",
            "--no-deps",
            best_url,
        ]
    )


if __name__ == "__main__":
    main()
