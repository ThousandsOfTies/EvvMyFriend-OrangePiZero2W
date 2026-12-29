# EvvMyFriend-OrangePiZero2W のビルドと検証

[EvvKoyori-M5StickS3](../EvvKoyori-M5StickS3/BUILD.md) と同じ構成・ライフサイクルフック（`product.json`・`build.py`・`simulate.py`・`simulation/server.py`）へ統一しました。

## 構成

| 場所 | 用途 |
| --- | --- |
| [product.json](product.json) | `id: myfriend-orangepi-zero2w`、`build_profiles: {target: linux-arm64, simulation: linux-arm64}`、`build_runtime: wslc` |
| [build.py](build.py) | `validate` / `prepare` / `build`（`scripts/product-target-build.sh`）/ `simulation`（`tools/evv-sim.py build`） |
| [simulate.py](simulate.py) | `start` / `run` / `status` / `test` / `stop` / `logs`（既定ポート `8793`） |
| [simulation/server.py](simulation/server.py) | `tools/evv-sim.py run` を呼び出す薄いサーバーラッパー |
| `repos/tools/` | EVV/2 共通ツール（`simulation/`・`renode/`・`wslc/`）をローカル同期 |

## コマンド

```sh
evv product validate
evv product build    # Linux / WSL
evv sim build        # 仮想周辺機器ビルド
evv sim start        # Linux / WSL root（gpio-sim / CUSE）
evv sim status
evv sim test
evv sim logs
evv sim stop
```

Windows ARM64 PowerShell では OpenVMM バックエンドも利用できます（現行の OK 条件は WSL `local` と OpenVMM の両方で合格）。

```powershell
evv sim build --simulator openvmm
evv sim start --simulator openvmm
evv sim status --simulator openvmm
evv sim test --simulator openvmm
evv sim logs --simulator openvmm
evv sim stop --simulator openvmm
```

## 検証範囲（バイナリ透過性）

- ARM64 配布パッケージ内の ELF を SHA-256 照合して仮想 SPI（GC9A01）と仮想 PWM（PCA9685）で起動します。
- 実機照合、物理オーディオ、Gemini Live は別途評価が必要です。
