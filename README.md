[简体中文](README.md) | [English](README.en.md)

# tela-slim-ci · Unofficial build

[上游 sfumato-ai/tela](https://github.com/sfumato-ai/tela) 的非官方 Windows x64 构建。与 Sfumato AI / ScrapeGraphAI 无隶属关系，未经其背书。使用未经修改的 main 源码，保留全部内置模型系列，按 GPU 架构和 CUDA 拆包，省去 cudart、cuBLASLt 和可选 W4A4 插件。模型权重须按各自许可另行获取。

Tela 采用 [BSL 1.1](LICENSE)，授权方为 ScrapeGraphAI Inc. (d/b/a Sfumato AI)，Change License 为 Apache-2.0，Change Date 见对应版本 LICENSE。

## 下载与手动更新

从 [Releases](https://github.com/yolain/tela-slim-ci/releases/latest) 下载对应显卡和 CUDA 的 tar.xz 包，或使用 [Actions](https://github.com/yolain/tela-slim-ci/actions/workflows/build.yml) 的 Run workflow 手动触发。每次由 GitHub Windows 2022 runner 从上游检出同一完整 SHA。仓库只维护构建和更新脚本。

1. 在 Windows 运行 `nvidia-smi --query-gpu=compute_cap --format=csv,noheader`，8.6、8.9、12.0 分别对应 sm86、sm89、sm120。
2. 查看 `nvidia-smi` 的 CUDA Version。13.0 及以上优先 cu134，12.8 到 12.x 选 cu128。若只有 12 系运行库且驱动支持 13，也可先选 cu128。
3. 用 `Get-FileHash .\下载的文件.tar.xz` 与同一 Release 的 manifest.json 核对 SHA256。关闭 tela，备份安装目录。解压至含 bin 的根目录，保留 bin 内对应版本的运行库。可使用 7-Zip 解压两层，或在空目录用 Python 3.12+ 运行 `python -m tarfile -e 路径\文件.tar.xz . --filter data`。
4. 运行 `.\bin\tela.exe doctor --json`。检查 build.cuda_toolkit、gpu.ok 和 gpu.kernel_image_ok。未安装模型、ffmpeg 或 ffprobe 也会导致总健康检查失败。云端不验证推理。

| 包 | 需自行保留或从相同版本官方包 bin 复制 | Toolkit 下的路径 |
|---|---|---|
| cu128 | cublasLt64_12.dll、cudart64_12.dll | v12.8\bin |
| cu134 | cublasLt64_13.dll、cudart64_13.dll | v13.4\bin\x64 |

Toolkit 默认根目录为 `C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA`。不要跨大版本改名混用。旧版 W4A4 插件不随本包更新。

## 可选更新器

下载 [update-tela.ps1](https://github.com/yolain/tela-slim-ci/raw/refs/heads/main/update-tela.ps1)，放在安装根目录后用 PowerShell 运行。脚本依赖系统 tar.exe，若解压长时间无响应，请停止脚本并按上方手动步骤操作。默认使用首张卡，自动选择包、校验 SHA256，已有 CUDA DLL 会保留，缺少时从本机 Toolkit 补齐。覆盖的文件备份到 backup-时间戳。doctor 失败自动回滚，尚未准备好模型时建议手动解压测试。

```powershell
.\update-tela.ps1
.\update-tela.ps1 -InstallDir 'D:\tela' -Sm 89 -Cuda cu128 -Force
```

## 静态版本列表

[releases.json（jsDelivr CDN）](https://cdn.jsdelivr.net/gh/yolain/tela-slim-ci@catalog/releases.json) · [GitHub Raw 备用地址](https://raw.githubusercontent.com/yolain/tela-slim-ci/catalog/releases.json)

列表按发布时间降序排列，顶层为 JSON 数组。每项保留 GitHub Releases 的 `tag_name`、`name`、`published_at`、`html_url`、`draft`、`prerelease` 和 `assets`。仅收录公开正式版与日期快照的安装包，过滤草稿、预发布和辅助附件。每个包提供 `name`、`size`（字节）、`digest`（sha256 前缀）和 `browser_download_url`。

版本列表中每个版本还提供两个字符串字段，未填写时为空字符串。

- `changelog` 用于直接展示更新内容，保留换行，去掉 Markdown 链接、构建信息和许可提示。客户端按纯文本渲染即可。
- `body` 保留 GitHub Release 完整 Markdown 原文，供详情页使用。

发布成功后自动重建 `catalog` 分支上的列表，并请求刷新 CDN。需要补发列表时可单独运行 [Release catalog](https://github.com/yolain/tela-slim-ci/actions/workflows/catalog.yml)，无需重新编译。客户端建议请求重新校验缓存，CDN 节点可能短暂返回旧版本。PowerShell 更新器按 CDN、Raw、GitHub API 顺序查询，仍从原仓库获取 manifest.json 和安装包。

## 构建与发布

每小时第 7、27、47 分钟（UTC）检查一次。按最近发布包的 manifest.json 中完整 SHA 检查上游 main 的新增提交。

1. 优先寻找上游 vX.Y.Z 标签或明确的 chore(release) 版本递增提交，核对 native/include/tela/version.h。若本仓库已有该版本的公开 Release 则跳过。多个缺失版本按提交顺序每次构建一个，无需等 24 小时。上游尚未打标签时也接受通过核对的版本提交。所有包仍为非官方构建。
2. 没有待发布版本时，距离上次发布满 24 小时且 main 已更新才打普通包。手动 force 可强制生成快照。
3. 正式版 Release 名称和标签为 `vX.Y.Z`，普通版名称和标签为 UTC 日期 `YYYY-MM-DD`。同日强制重建时仅标签追加时间以保留旧包。文件用检查时的 UTC 日期和时间，例如 `tela-slim-20270101-181700-cu134-sm89.tar.xz`，版本包为 `tela-slim-v0.6.4-20270101-181700-cu134-sm89.tar.xz`。旧包仍可用，原有更新器用户请先重新下载脚本。

六个 tar.xz 包在 Windows 解压比对通过后才发布，另附 manifest.json 和独立的 FFmpeg 源码包（运行无需下载）。上游 LICENSE 变化会阻止发布，需先核对并同步根目录原文。

上游安装规则要求先编译 `tela_w4a4`，打包时移除该插件。包内保留 FFmpeg 5.1 的 avformat、avcodec、avutil 动态库及许可。补丁和构建脚本见包中 NOTICE.txt。

## tar.xz 构建实测

[2026-12-31 发布页](https://github.com/yolain/tela-slim-ci/releases/tag/2026-12-31) · [上游提交 `3618d07`](https://github.com/sfumato-ai/tela/commit/3618d07ac3a6274a9857606114ab699fc5c6ed03) · [Actions 运行记录](https://github.com/yolain/tela-slim-ci/actions/runs/52963835428)

点击包大小可下载该次构建。后续版本见[最新发布](https://github.com/yolain/tela-slim-ci/releases/latest)。

| CUDA | GPU 架构 | tar.xz（MB） | 编译耗时 | Windows 任务总耗时 | 缓存命中率 |
|---|---|---:|---:|---:|---:|
| cu128 | sm86 | [53.6](https://github.com/yolain/tela-slim-ci/releases/download/2026-12-31/tela-slim-20261231-122241-cu128-sm86.tar.xz) | 2 分 41 秒 | 6 分 38 秒 | 100.00% |
| cu128 | sm89 | [52.8](https://github.com/yolain/tela-slim-ci/releases/download/2026-12-31/tela-slim-20261231-122241-cu128-sm89.tar.xz) | 2 分 12 秒 | 5 分 47 秒 | 100.00% |
| cu128 | sm120 | [52.4](https://github.com/yolain/tela-slim-ci/releases/download/2026-12-31/tela-slim-20261231-122241-cu128-sm120.tar.xz) | 2 分 55 秒 | 6 分 16 秒 | 100.00% |
| cu134 | sm86 | [56.3](https://github.com/yolain/tela-slim-ci/releases/download/2026-12-31/tela-slim-20261231-122241-cu134-sm86.tar.xz) | 3 分 20 秒 | 5 分 45 秒 | 100.00% |
| cu134 | sm89 | [55.0](https://github.com/yolain/tela-slim-ci/releases/download/2026-12-31/tela-slim-20261231-122241-cu134-sm89.tar.xz) | 3 分 12 秒 | 5 分 29 秒 | 100.00% |
| cu134 | sm120 | [55.1](https://github.com/yolain/tela-slim-ci/releases/download/2026-12-31/tela-slim-20261231-122241-cu134-sm120.tar.xz) | 3 分 42 秒 | 6 分 00 秒 | 100.00% |

六个 Windows 任务并行执行，累计 35.9 runner 分钟。编译耗时取自 Build 步骤，包含 CMake 配置、编译及安装。任务总耗时还包含环境准备、压缩、解压校验及上传。1 MB = 1,000,000 字节。

本次复用了上次提交的编译缓存。构建结束时，R2 缓存共 3366 个对象，占用 2.1907 GB。源码改动范围、工具链版本和缓存过期都会影响后续耗时。

## 编译缓存与用量

Windows 任务在检出上游前启动 sccache，按 CUDA 和 SM 分目录缓存 C、C++、CUDA 编译结果。FFmpeg 继续使用 GitHub Actions Cache。凭据只在启动缓存服务和独立统计步骤中从 Actions Secrets 注入。仅使用专用私有桶，授权限制在该桶的对象读写。只对可信任的上游提交使用带凭据的 runner。

在 Actions → Slim → Run workflow 选择 `warm_only` 可预热缓存、编译并验证六个包。此模式跳过上传和 Release，不更新 24 小时计时。每次构建的 Summary 展示各变体命中统计、对象数、缓存总量及桶的即时占用。统计任务会在部分变体失败时照常执行，失败构建的数字可能不完整。

缓存前缀 `tela-slim/` 下的对象设置为创建 30 天后过期。访问不会续期。桶达到 8 GB 时发出 Actions 警告，不自动停止写入。10 GB 是参考值，实际免费用量按账户共享的月度用量计算。
