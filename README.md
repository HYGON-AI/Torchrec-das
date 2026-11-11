<div align="center">

# TorchRec for HCU

</div>

## Open Source Attribution

This repository is based on [TorchRec](https://github.com/meta-pytorch/torchrec) and provides a build for HCU.

* Direct upstream: [Meta PyTorch TorchRec](https://github.com/meta-pytorch/torchrec/tree/release/v1.9.0)
* Upstream tag: `v1.9.0-rc1`
* Upstream baseline commit: [`773694a77df5ca23b442189a4e175aed554d88c7`](https://github.com/meta-pytorch/torchrec/commit/773694a77df5ca23b442189a4e175aed554d88c7)
* Upstream README: [README_ORIGIN.MD](README_ORIGIN.MD)
* License: [BSD-3-Clause](LICENSE)

## HYGON Modifications

Modified by Hygon Information Technology Co., Ltd.

TorchRec uses the C++ flags from the installed PyTorch build. TorchRec Dynamic Embedding (TDE) matches that build's C++ ABI, requires C++20, and looks for `nvcc` only when PyTorch is built with CUDA.

## Build and Installation

### Requirements

* FBGEMM Core for HCU, built for the same Python version
* DTK 26.10
* Python 3.10 or 3.12
* PyTorch 2.14.1 for DTK 26.10
* Triton 3.8.0 for DTK 26.10 and PyTorch 2.14.1

### Third-Party Dependencies

Run these commands from the `torchrec/` repository root after installing the HCU FBGEMM Core wheel:

```bash
mkdir -p ../vendor
git clone -b v1.0.0 https://github.com/facebookresearch/optimizers.git ../vendor/optimizers
python3 -m pip install ../vendor/optimizers
python3 -m pip install -r requirements.txt
```

Search for `faiss` on [SourceFind](https://pypi.sourcefind.cn/). Download a Faiss 1.9.0 wheel compatible with DTK 26.10 and your Python version to `../vendor/`, then install it:

```bash
python3 -m pip install ../vendor/faiss-1.9.0*.whl
```

TorchRec Dynamic Embedding (TDE) fetches span, nlohmann/json, hiredis, and lexy from the upstream sources pinned in its [CMake dependency definitions](contrib/dynamic_embedding/src/3rd/CMakeLists.txt). GoogleTest and Google Benchmark are fetched only for native tests. For an offline build, provide local sources at the pinned versions.

### Build from Source

Run this Bash block from the repository root:

```bash
wheels="$PWD/build/rocm/wheels"
mkdir -p "$wheels"

torch_libs=$(python3 -c 'import sysconfig; print(sysconfig.get_path("purelib") + "/torch.libs")')
gflags=("$torch_libs"/libgflags-*.so*)
glog=("$torch_libs"/libglog-*.so*)

cd contrib/dynamic_embedding &&
python3 setup.py bdist_wheel --dist-dir "$wheels" -- \
    "-DGFLAGS_LIBRARY=${gflags[0]}" "-DGLOG_LIBRARY=${glog[0]}" &&
cd ../.. &&
python3 setup.py bdist_wheel --dist-dir "$wheels"
```

### Package and Install

The build writes two wheels to `build/rocm/wheels/`: TorchRec and TorchRec Dynamic Embedding. Install them with:

```bash
python3 -m pip install build/rocm/wheels/torchrec-*.whl build/rocm/wheels/torchrec_dynamic_embedding-*.whl
```

## Testing and Accuracy

With the DTK environment active, run the original two-GPU installation example from outside the source checkout so it imports the installed wheels:

```bash
example=$(mktemp -d)
cp test_installation.py "$example/" &&
cd "$example" &&
python3 -m torch.distributed.run --standalone --nproc-per-node=2 test_installation.py &&
cd - >/dev/null
```

## References

* [TorchRec upstream repository](https://github.com/meta-pytorch/torchrec)
* [Upstream README](README_ORIGIN.MD)

## License

See [LICENSE](LICENSE) for the BSD 3-Clause license terms and copyright notice.
