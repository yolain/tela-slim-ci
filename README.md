# tela-slim-ci · Unofficial build

[上游 sfumato-ai/tela](https://github.com/sfumato-ai/tela) 的非官方 Windows x64 构建。与 Sfumato AI / ScrapeGraphAI 无隶属关系，未经其背书。使用未经修改的 main 源码，保留全部内置模型系列，按 GPU 架构和 CUDA 拆包，省去 cudart、cuBLASLt 和可选 W4A4 插件。模型权重须按各自许可另行获取。

Tela 采用 [BSL 1.1](LICENSE)，授权方为 ScrapeGraphAI Inc. (d/b/a Sfumato AI)，Change License 为 Apache-2.0，Change Date 见对应版本 LICENSE。

## 下载与手动更新

从 [Releases](https://github.com/yolain/tela-slim-ci/releases/latest) 下载对应显卡和 CUDA 的 tar.xz 包，或使用 [Actions](https://github.com/yolain/tela-slim-ci/actions/workflows/build.yml) 的 Run workflow 手动触发。每次由 GitHub Windows 2022 runner 从上游检出同一完整 SHA。仓库只维护构建和更新脚本。

1. 在 Windows 运行 `nvidia-smi --query-gpu=compute_cap --format=csv,noheader`，8.6、8.9、12.0 分别对应 sm86、sm89、sm120。
2. 查看 `nvidia-smi` 的 CUDA Version。13.0 及以上优先 cu134，12.8 到 12.x 选 cu128。若只有 12 系运行库且驱动支持 13，也可先选 cu128。
3. 用 `Get-FileHash .\下载的文件.tar.xz` 与同一 Release 的 manifest.json 核对 SHA256。关闭 tela，备份安装目录。解压至含 bin 的根目录，保留 bin 内对应版本的运行库。也可在空目录运行 `tar.exe -xf 路径\文件.tar.xz`。
4. 运行 `.\bin\tela.exe doctor --json`。检查 build.cuda_toolkit、gpu.ok 和 gpu.kernel_image_ok。未安装模型、ffmpeg 或 ffprobe 也会导致总健康检查失败。云端不验证推理。

| 包 | 需自行保留或从相同版本官方包 bin 复制 | Toolkit 下的路径 |
|---|---|---|
| cu128 | cublasLt64_12.dll、cudart64_12.dll | v12.8\bin |
| cu134 | cublasLt64_13.dll、cudart64_13.dll | v13.4\bin\x64 |

Toolkit 默认根目录为 `C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA`。不要跨大版本改名混用。旧版 W4A4 插件不随本包更新。

## 可选更新器

下载 [update-tela.ps1](https://github.com/yolain/tela-slim-ci/raw/refs/heads/main/update-tela.ps1)，放在安装根目录后用 PowerShell 运行。默认使用首张卡，自动选择包、校验 SHA256，已有 CUDA DLL 会保留，缺少时从本机 Toolkit 补齐。覆盖的文件备份到 backup-时间戳。doctor 失败自动回滚，尚未准备好模型时建议手动解压测试。

```powershell
.\update-tela.ps1
.\update-tela.ps1 -InstallDir 'D:\tela' -Sm 89 -Cuda cu128 -Force
```

## 构建与发布

每小时第 17 分钟（UTC）检查一次。按最近发布包的 manifest.json 中完整 SHA 检查上游 main 的新增提交。

1. 优先寻找上游 vX.Y.Z 标签或明确的 chore(release) 版本递增提交，核对 native/include/tela/version.h。若本仓库已有该版本的公开 Release 则跳过。多个缺失版本按提交顺序每次构建一个，无需等 24 小时。上游尚未打标签时也接受通过核对的版本提交。所有包仍为非官方构建。
2. 没有待发布版本时，距离上次发布满 24 小时且 main 已更新才打普通包。手动 force 可强制生成快照。
3. 正式版 Release 名称和标签为 `vX.Y.Z`，普通版名称和标签为 UTC 日期 `YYYY-MM-DD`。同日强制重建时仅标签追加时间以保留旧包。文件用检查时的 UTC 日期和时间，例如 `tela-slim-20270101-181700-cu134-sm89.tar.xz`，版本包为 `tela-slim-v0.6.4-20270101-181700-cu134-sm89.tar.xz`。旧包仍可用，原有更新器用户请先重新下载脚本。

六个 tar.xz 包在 Windows 解压比对通过后才发布，另附 manifest.json 和独立的 FFmpeg 源码包（运行无需下载）。上游 LICENSE 变化会阻止发布，需先核对并同步根目录原文。

核对 [7d8d37c](https://github.com/sfumato-ai/tela/tree/7d8d37c) 时，CMake 安装规则要求编译 tela_w4a4，打包时移除该插件。保留 FFmpeg 5.1 的 avformat、avcodec、avutil 动态库及许可。FFmpeg 源码单独附在 Release，补丁和构建脚本见包中 NOTICE.txt。模型注册表还包含 SeedVR2 和 RelayVSR，未修改 CMake 或注册表。


## 首次实测

[7d8d37c 发布页](https://github.com/yolain/tela-slim-ci/releases/tag/build-7d8d37c) · [构建](https://github.com/yolain/tela-slim-ci/actions/runs/52936907088) · [整包压缩及逐文件验证](https://github.com/yolain/tela-slim-ci/actions/runs/52941689282) · [重复触发跳过](https://github.com/yolain/tela-slim-ci/actions/runs/52941696677)

| CUDA | SM | 7z (MB) | ZIP (MB) | Windows 任务耗时 |
|---|---:|---:|---:|---:|
| cu128 | 86 | [52.5](https://github.com/yolain/tela-slim-ci/releases/download/build-7d8d37c/tela-slim-7d8d37c-cu128-sm86.7z) | [157.4](https://github.com/yolain/tela-slim-ci/releases/download/build-7d8d37c/tela-slim-7d8d37c-cu128-sm86.zip) | 25 分 24 秒 |
| cu128 | 89 | [51.8](https://github.com/yolain/tela-slim-ci/releases/download/build-7d8d37c/tela-slim-7d8d37c-cu128-sm89.tar.xz) | [154.4](https://github.com/yolain/tela-slim-ci/releases/download/build-7d8d37c/tela-slim-7d8d37c-cu128-sm89.zip) | 27 分 21 秒 |
| cu128 | 120 | [51.4](https://github.com/yolain/tela-slim-ci/releases/download/build-7d8d37c/tela-slim-7d8d37c-cu128-sm120.7z) | [154.9](https://github.com/yolain/tela-slim-ci/releases/download/build-7d8d37c/tela-slim-7d8d37c-cu128-sm120.zip) | 29 分 28 秒 |
| cu134 | 86 | [55.3](https://github.com/yolain/tela-slim-ci/releases/download/build-7d8d37c/tela-slim-7d8d37c-cu134-sm86.7z) | [119.3](https://github.com/yolain/tela-slim-ci/releases/download/build-7d8d37c/tela-slim-7d8d37c-cu134-sm86.zip) | 26 分 26 秒 |
| cu134 | 89 | [54.0](https://github.com/yolain/tela-slim-ci/releases/download/build-7d8d37c/tela-slim-7d8d37c-cu134-sm89.tar.xz) | [117.5](https://github.com/yolain/tela-slim-ci/releases/download/build-7d8d37c/tela-slim-7d8d37c-cu134-sm89.zip) | 22 分 35 秒 |
| cu134 | 120 | [54.1](https://github.com/yolain/tela-slim-ci/releases/download/build-7d8d37c/tela-slim-7d8d37c-cu134-sm120.7z) | [118.5](https://github.com/yolain/tela-slim-ci/releases/download/build-7d8d37c/tela-slim-7d8d37c-cu134-sm120.zip) | 21 分 32 秒 |

六个 Windows 任务并行，合计 152.8 runner 分钟，按任务起止时间计算，不含发布重试和 7z 处理。首次发布遇到 HTTP 403，预建草稿后由 Actions 完成上传和公开发布。后续版本改用默认分支创建发布标签，说明中另列构建脚本提交。

上游 [v0.6.3](https://github.com/sfumato-ai/tela/releases/tag/v0.6.3)（2fad9cd）的 Windows 多架构 ZIP 分别为 cu128 612.1 MB、cu134 486.2 MB。与本次 main 提交不同，仅作下载量参考。1 MB = 1,000,000 字节。

## 编译缓存与用量

Windows 任务在检出上游前启动 sccache，按 CUDA 和 SM 分目录缓存 C、C++、CUDA 编译结果。FFmpeg 继续使用 GitHub Actions Cache。凭据只在启动缓存服务和独立统计步骤中从 Actions Secrets 注入。仅使用专用私有桶，授权限制在该桶的对象读写。只对可信任的上游提交使用带凭据的 runner。

在 Actions → Slim → Run workflow 选择 `warm_only` 可预热缓存、编译并验证六个包。此模式跳过上传和 Release，不更新 24 小时计时。每次构建的 Summary 展示各变体命中统计、对象数、缓存总量及桶的即时占用。统计任务会在部分变体失败时照常执行，失败构建的数字可能不完整。

缓存前缀 `tela-slim/` 下的对象设置为创建 30 天后过期。访问不会续期。桶达到 8 GB 时发出 Actions 警告，不自动停止写入。10 GB 是参考值，实际免费用量按账户共享的月度用量计算。
