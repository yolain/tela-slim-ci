[简体中文](README.md) | [English](README.en.md)

# tela-slim-ci · Unofficial build

An unofficial Windows x64 build of [upstream sfumato-ai/tela](https://github.com/sfumato-ai/tela). Not affiliated with or endorsed by Sfumato AI / ScrapeGraphAI. It uses the unmodified main source code, retains all built-in model families, splits packages by GPU architecture and CUDA, and omits cudart, cuBLASLt, and the optional W4A4 plugin. Model weights must be obtained separately under their respective licenses.

Tela is licensed under [BSL 1.1](LICENSE), with ScrapeGraphAI Inc. (d/b/a Sfumato AI) as the licensor, Apache-2.0 as the Change License, and the Change Date listed in the LICENSE of each version.

## Download and manual update

Download the tar.xz package matching your GPU and CUDA from [Releases](https://github.com/yolain/tela-slim-ci/releases/latest), or trigger a manual build with Run workflow under [Actions](https://github.com/yolain/tela-slim-ci/actions/workflows/build.yml). Each build checks out the same full SHA from upstream on a GitHub Windows 2022 runner. This repository only maintains build and update scripts.

1. On Windows, run `nvidia-smi --query-gpu=compute_cap --format=csv,noheader`. 8.6, 8.9, and 12.0 map to sm86, sm89, and sm120 respectively.
2. Check the CUDA Version shown by `nvidia-smi`. Prefer cu134 for 13.0 and above, and choose cu128 for 12.8 through 12.x. If only 12.x runtimes are available and the driver supports 13, you may also try cu128 first.
3. Verify SHA256 with `Get-FileHash .\downloaded-file.tar.xz` against manifest.json of the same Release. Close tela and back up the installation directory. Extract into the root directory containing bin, keeping the runtime libraries for the corresponding version inside bin. You can use 7-Zip to extract both layers, or run `python -m tarfile -e path\file.tar.xz . --filter data` with Python 3.12+ in an empty directory.
4. Run `.\bin\tela.exe doctor --json`. Check build.cuda_toolkit, gpu.ok, and gpu.kernel_image_ok. Missing models, ffmpeg, or ffprobe will also cause the overall health check to fail. The cloud does not verify inference.

| Package | Keep your own copy or copy from the same-version official package bin | Path under Toolkit |
|---|---|---|
| cu128 | cublasLt64_12.dll, cudart64_12.dll | v12.8\bin |
| cu134 | cublasLt64_13.dll, cudart64_13.dll | v13.4\bin\x64 |

The default Toolkit root is `C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA`. Do not rename and mix DLLs across major versions. The old W4A4 plugin is not updated with this package.

## Optional updater

Download [update-tela.ps1](https://github.com/yolain/tela-slim-ci/raw/refs/heads/main/update-tela.ps1), place it in the installation root, and run it with PowerShell. The script depends on the system tar.exe. If extraction shows no response for a long time, stop the script and follow the manual steps above. It uses the first GPU by default, automatically selects the package, verifies SHA256, keeps existing CUDA DLLs, and fills missing ones from the local Toolkit. Overwritten files are backed up to backup-timestamp. If doctor fails, it rolls back automatically; when models are not ready, testing with a manual extraction is recommended.

```powershell
.\update-tela.ps1
.\update-tela.ps1 -InstallDir 'D:\tela' -Sm 89 -Cuda cu128 -Force
```

## Static release list

[releases.json (jsDelivr CDN)](https://cdn.jsdelivr.net/gh/yolain/tela-slim-ci@catalog/releases.json) · [GitHub Raw fallback](https://raw.githubusercontent.com/yolain/tela-slim-ci/catalog/releases.json)

The list is sorted by publish time in descending order, with a top-level JSON array. Each item preserves GitHub Releases fields `tag_name`, `name`, `published_at`, `html_url`, `draft`, `prerelease`, and `assets`. Only installers for public stable releases and dated snapshots are included; drafts, prereleases, and auxiliary attachments are filtered out. Each package provides `name`, `size` (bytes), `digest` (sha256 prefix), and `browser_download_url`.

Each release in the list also provides two string fields, which are empty strings when not filled in.

- `changelog` is used to display update content directly, preserving line breaks and stripping Markdown links, build information, and license notices. Clients can render it as plain text.
- `body` preserves the full original GitHub Release Markdown for the details page.

After a successful publish, the list on the `catalog` branch is rebuilt automatically and a CDN refresh is requested. To backfill the list, run [Release catalog](https://github.com/yolain/tela-slim-ci/actions/workflows/catalog.yml) separately without rebuilding. Clients are advised to revalidate cached copies; CDN nodes may briefly return an old version. The PowerShell updater queries CDN, Raw, then GitHub API in order, and still fetches manifest.json and packages from the original repository.

## Build and release

Checks every 20 minutes at minutes 7, 27, and 47 (UTC). It checks upstream main for new commits against the full SHA in the manifest.json of the most recent release package.

1. Prefer upstream `vX.Y.Z` tags or explicit chore(release) version bump commits, and verify native/include/tela/version.h. If this repository already has a public Release for that version, skip it. Multiple missing versions are built one per run in commit order, without waiting 24 hours. When upstream has not tagged yet, verified version commits are also accepted. All packages remain unofficial builds.
2. When no version is pending, build a regular package only if 24 hours have passed since the last release and main has been updated. A manual force can create a snapshot.
3. Stable Releases are named and tagged `vX.Y.Z`; regular releases use the UTC date `YYYY-MM-DD` for both name and tag. A same-day forced rebuild appends only a time suffix to the tag to preserve the old package. Files use the UTC date and time at check time, for example `tela-slim-20270101-181700-cu134-sm89.tar.xz`, and version packages use `tela-slim-v0.6.4-20270101-181700-cu134-sm89.tar.xz`. Old packages remain usable; existing updater users should re-download the script first.

The six tar.xz packages are published only after Windows extraction comparison passes, along with manifest.json and a separate FFmpeg source package (not required for running). Changes to the upstream LICENSE block publication until reviewed and synced to the root original.

Upstream installation rules require compiling `tela_w4a4` first; packaging removes that plugin. The package retains the FFmpeg 5.1 avformat, avcodec, and avutil dynamic libraries and their licenses. Patches and build scripts are in NOTICE.txt inside the package.

## tar.xz build measurements

[2026-12-31 release page](https://github.com/yolain/tela-slim-ci/releases/tag/2026-12-31) · [Upstream commit `3618d07`](https://github.com/sfumato-ai/tela/commit/3618d07ac3a6274a9857606114ab699fc5c6ed03) · [Actions run](https://github.com/yolain/tela-slim-ci/actions/runs/52963835428)

Click a package size to download that build. For later versions, see [latest release](https://github.com/yolain/tela-slim-ci/releases/latest).

| CUDA | GPU architecture | tar.xz (MB) | Build time | Windows job total time | Cache hit rate |
|---|---|---:|---:|---:|---:|
| cu128 | sm86 | [53.6](https://github.com/yolain/tela-slim-ci/releases/download/2026-12-31/tela-slim-20261231-122241-cu128-sm86.tar.xz) | 2m 41s | 6m 38s | 100.00% |
| cu128 | sm89 | [52.8](https://github.com/yolain/tela-slim-ci/releases/download/2026-12-31/tela-slim-20261231-122241-cu128-sm89.tar.xz) | 2m 12s | 5m 47s | 100.00% |
| cu128 | sm120 | [52.4](https://github.com/yolain/tela-slim-ci/releases/download/2026-12-31/tela-slim-20261231-122241-cu128-sm120.tar.xz) | 2m 55s | 6m 16s | 100.00% |
| cu134 | sm86 | [56.3](https://github.com/yolain/tela-slim-ci/releases/download/2026-12-31/tela-slim-20261231-122241-cu134-sm86.tar.xz) | 3m 20s | 5m 45s | 100.00% |
| cu134 | sm89 | [55.0](https://github.com/yolain/tela-slim-ci/releases/download/2026-12-31/tela-slim-20261231-122241-cu134-sm89.tar.xz) | 3m 12s | 5m 29s | 100.00% |
| cu134 | sm120 | [55.1](https://github.com/yolain/tela-slim-ci/releases/download/2026-12-31/tela-slim-20261231-122241-cu134-sm120.tar.xz) | 3m 42s | 6m 00s | 100.00% |

The six Windows jobs run in parallel, totaling 35.9 runner minutes. Build time is taken from the Build step and includes CMake configuration, compilation, and installation. Total job time also includes environment setup, compression, extraction verification, and upload. 1 MB = 1,000,000 bytes.

This run reused the compilation cache from the previous commit. At the end of the build, the R2 cache held 3366 objects, using 2.1907 GB. The scope of source changes, toolchain versions, and cache expiration all affect subsequent timings.

## Build cache and usage

Windows jobs start sccache before checking out upstream and cache C, C++, and CUDA compilation results in separate directories by CUDA and SM. FFmpeg continues to use GitHub Actions Cache. Credentials are injected from Actions Secrets only when starting the cache service and in the separate statistics step. Only a dedicated private bucket is used, with authorization limited to object read/write in that bucket. Only trusted upstream commits use a runner with credentials.

In Actions → Slim → Run workflow, select `warm_only` to warm the cache, compile, and verify the six packages. This mode skips upload and Release, and does not update the 24-hour timer. Each build's Summary shows cache hit statistics, object counts, total cache size, and current bucket usage for each variant. The statistics job still runs when some variants fail, so numbers may be incomplete for failed builds.

Objects under the cache prefix `tela-slim/` expire 30 days after creation. Access does not renew expiration. An Actions warning is emitted when the bucket reaches 8 GB, but writes are not stopped automatically. 10 GB is a reference value; actual free usage is calculated from the account's shared monthly usage.
