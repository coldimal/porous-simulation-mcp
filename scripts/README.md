# Service and verification scripts · 启动、验证与发布脚本

[English](#english) · [中文](#中文) · [File guide](#file-guide)

## English

Run commands from the repository root. Start a service with `bash scripts/serve.sh`. Check recorded results with [offline scoring](../benchmark/README.md) without running a simulation.

On Windows, run `.\start.ps1 -Adsorption -Analysis` from PowerShell. Set `POROUS_WORKSPACE` to change the workspace. For a client configuration using WSL directly, replace the working directory below.

```json
{
  "mcpServers": {
    "porous": {
      "command": "wsl.exe",
      "args": ["-d", "Ubuntu", "--cd", "C:\\path\\to\\porous-simulation-mcp", "--", "bash", "scripts/serve.sh"]
    }
  }
}
```

### Rebuild the environment

Tested on Ubuntu WSL using Python 3.12.15 and the [Python dependency snapshot](../requirements.lock). Prepare Git, a C++ toolchain, Zeo++ and an isolated MOFChecker environment first. Installation on a clean machine has not been independently verified.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
bash scripts/build_mofid.sh
bash scripts/verify.sh
```

- Zeo++ discovery uses PATH or installed package metadata, tested with zeopp-lsmo 0.4.7. Set `ZEO_NETWORK` for an alternate binary and `ZEO_VERSION` when conda metadata is missing.
- Set `MOFCHECKER_PYTHON` to the isolated interpreter or use package discovery. MOFChecker 0.9.6 was tested. Keep its pymatgen and ASE dependencies separate. The lock excludes the two micromamba environments.
- `POROUS_DEPS` defaults to `~/.local/share/porous-mcp` for MOFid, Open Babel and build tools. jdk4py provides Java. The build script patches fresh sources only. Downloads and initial tokenizer setup require network access. Local calculations require no remote compute.

Use `python scripts/export_release.py --output dist/release` to build separate project and benchmark archives. See [integration checks](../tests/integrate_test/README.md).

## 中文

在仓库根目录运行。接入客户端时选 `serve.sh`。只想核对模型成绩时，参见 [PorousBench 离线评分](../benchmark/README.md)，无需启动模拟。

Windows 用户可在 PowerShell 中运行 `.\start.ps1 -Adsorption -Analysis`，或使用上方 WSL 配置并替换目录。`POROUS_WORKSPACE` 指定工作区。

### 依赖与重建

已验证环境为 Ubuntu WSL Python 3.12.15，依赖见 [requirements.lock](../requirements.lock)。移机时先准备 Ubuntu、Python 3.12、Git、C++ 编译工具、Zeo++ 和隔离的 MOFChecker 环境，再在新的 WSL 用户环境执行以下命令。全新机器的依赖安装未独立验收。

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
bash scripts/build_mofid.sh
bash scripts/verify.sh
```

- 几何程序通过 PATH 或已安装的包元数据定位，对应 zeopp-lsmo 0.4.7。改用其他位置时设置 `ZEO_NETWORK`。没有 conda 元数据时通过 `ZEO_VERSION` 注明版本。
- `MOFCHECKER_PYTHON` 可指定装有 MOFChecker 的 Python，未设置时按包元数据查找，实测 MOFChecker 0.9.6。与主环境分离，避免混用 pymatgen 和 ASE。两个现成的 micromamba 环境不在 Python 锁文件里。
- `POROUS_DEPS` 默认为 `~/.local/share/porous-mcp`，放置 MOFid、配套 OpenBabel、Python 路径和构建工具。Java 由 jdk4py 提供。脚本只在新源码目录应用兼容性修改，不会覆盖已完成的构建。依赖下载及首次获取分词表需要网络。运行时无需远程计算。

运行 `python scripts/export_release.py --output dist/release` 分别导出项目与评测包。验证步骤见[集成检查](../tests/integrate_test/README.md#中文)。

## File guide

| File or directory | Purpose |
| --- | --- |
| [`serve.sh`](serve.sh) | Select Python and the workspace, forward profile flags and start the stdio server. |
| [`build_mofid.sh`](build_mofid.sh) | Download and build MOFid and its dependencies with a local compiler. |
| [`verify.sh`](verify.sh) | Run the isolated service, reference structures, ADK checks and pytest in a fresh evidence directory. |
| [`export_release.py`](export_release.py) | Export reviewed project and benchmark archives with secret checks and SHA-256 manifests. |
| [`check_docs.py`](check_docs.py) | Check bilingual READMEs, file coverage and links. |
