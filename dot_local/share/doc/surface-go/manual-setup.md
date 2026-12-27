# Surface Go 1 手動セットアップ手順

EndeavourOS / Arch + Plasma ベースの Surface Go 1 に、Sway 環境・IR 顔認証 (Howdy)・
Surface 固有のハードウェア設定を構築するための手順書。

chezmoi で自動化できる範囲と、**手動でしか行えない範囲**を分けて記載する。
自動化対象は `~/.local/share/chezmoi/run_once_after_surface-go-system-setup.sh.tmpl`
（テンプレート）と `dot_config/pkg-lists/pkglist-surface-go.txt`。

---

## 1. 前提準備 (Prerequisites)

### 1.1 OS / カスタムカーネル

- EndeavourOS / Arch Linux + Plasma (KDE) がインストール済みであること
- `[linux-surface]` カスタムリポジトリを `/etc/pacman.conf` に追加し、キーを信頼しておく:

```bash
# 公式手順に従い /etc/pacman.conf に追記
sudo vim /etc/pacman.conf
# [linux-surface]
# Server = https://pkg.surfacelinux.com/arch/

sudo pacman-key --init
sudo pacman-key --populate
sudo pacman-key --recv-keys 87DEFA4AB94A99A4C8C3112556C464BAAC421453
sudo pacman-key --lsign-key 87DEFA4AB94A99A4C8C3112556C464BAAC421453
sudo pacman -Sy
```

- カスタムカーネルとヘッダを導入する（pkglist にも含まれる）:

```bash
sudo pacman -S linux-surface linux-surface-headers
```

- AUR ヘルパ `yay` を事前に入れておく（pkglist にも含まれる）。

### 1.2 chezmoi / マシンデータ

`~/.config/chezmoi/chezmoi.toml` に以下を設定する（テンプレートのマシン判定に使用）:

```toml
[data]
    machine = "surface-go"
```

```bash
chezmoi init <repo>
chezmoi apply
```

`machine = "surface-go"` のときだけ `run_once_after_surface-go-system-setup.sh.tmpl` が
有効になり、`pkg_lists: [core, surface-go]` が選択される。

### 1.3 パッケージインストール

```bash
~/.config/pkg-lists/install-pkgs.sh --install core surface-go
# 対話メニューから選ぶ場合は引数なしで起動し、新規の `surface-go` リストを選択
```

- `surface-go` リストには Sway スタック、センサ / v4l2loopback / Surface カーネル、
  KDE/Plasma 連携、AUR (`lisgd`, `wvkbd`, `netbird-bin`) が含まれる。
- **`howdy` と `python-dlib` は pkglist に含まれない**。Surface Go 1 の CPU は AVX 非対応で、
  通常の AUR `python-dlib` は SIGILL で落ちるため、**AVX 無効の特別ビルド**を別途入れる必要がある
  （§3.2 参照）。

---

## 2. chezmoi `run_once` による自動設定

`run_once_after_surface-go-system-setup.sh.tmpl` は `chezmoi apply` 時に **1 回だけ**実行される。
- `machine = "surface-go"` 以外では `exit 0` のみのスクリプトにレンダリングされる
- 一般ユーザとして起動し、内部で `sudo -v` によりターミナルから認証を求める
- 冪等（既に設定済みなら `already configured; no changes needed`）
- 変更する既存ファイルは **`<path>.bak-surface-go-<YYYYmmdd-HHMMSS>`** にバックアップ

### 設定内容

| 対象 | 内容 |
|------|------|
| `/etc/environment` | fcitx5 4 行追記 (`GTK_IM_MODULE=fcitx`, `QT_IM_MODULE=fcitx`, `XMODIFIERS=@im=fcitx`, `SDL_IM_MODULE=fcitx`) |
| `/etc/systemd/logind.conf.d/50-sway-power-key.conf` | `[Login] HandlePowerKey=ignore` |
| `/etc/udev/rules.d/65-sway-touch-gestures.rules` | ELAN9038:00 04F3:261A タッチスクリーンに `TAG+="uaccess"`（旧 `99-sway-touch-gestures.rules` が残っていれば削除） |
| `/etc/plasmalogin.conf.d/virtualkbd.conf` | `[OnScreenKeyboard] Enable=true` |
| `/etc/bluetooth/main.conf` | `[Policy]` に `AutoEnable=true` |
| `/etc/ssh/sshd_config.d/10-key-only.conf` | `PasswordAuthentication no` / `KbdInteractiveAuthentication no`（`sshd -t` で検証、失敗時は復元） |
| `/etc/modprobe.d/v4l2loopback.conf` | `options v4l2loopback devices=1 video_nr=20 card_label=Surface_IR exclusive_caps=1` |
| `video` グループ | 実行ユーザを `video` に追加（反映に再ログイン / Sway 再起動が必要） |
| `/etc/howdy/config.ini` | Howdy 導入済みの場合のみ設定値をパッチ（`detection_notice=true`, `timeout_notice=true`, `no_confirmation=false`, `abort_if_ssh=true`, `abort_if_lid_closed=true`, `use_cnn=false`, `disabled=false`, `certainty=4.0`, `timeout=8`, `device_path=/dev/video20`, `max_height=240`, `dark_threshold=95`） |

Howdy を後からインストールした場合は、設定値パッチだけ再適用できる:

```bash
chezmoi execute-template < ~/.local/share/chezmoi/run_once_after_surface-go-system-setup.sh.tmpl | bash
```

---

## 3. 自動化しない手動手順

以下は **chezmoi で自動化していない**。マシン固有・認証・秘密情報・未 Git 管理のビルド成果物を含むため、手作業で実施する。

### 3.1 PAM 設定 (Howdy ログイン)

対象: `/etc/pam.d/sudo`, `/etc/pam.d/kde`, `/etc/pam.d/swaylock`

共通の挿入行:

```
auth sufficient pam_howdy.so
```

- 既存の `auth include` 行の **前** に挿入する（Howdy 成功で認証完了、失敗時は既存のパスワード認証へフォールバック）。
- 変更前に必ずバックアップを作成する:

```bash
TS=$(date +%Y%m%d-%H%M%S)
sudo cp -a /etc/pam.d/sudo     "/etc/pam.d/sudo.bak-howdy-${TS}"
[ -f /etc/pam.d/kde ] && sudo cp -a /etc/pam.d/kde "/etc/pam.d/kde.bak-howdy-${TS}" || true
sudo cp -a /etc/pam.d/swaylock "/etc/pam.d/swaylock.bak-howdy-${TS}"
```

- `/etc/pam.d/kde` は `/usr/lib/pam.d/kde` をベースに先頭へ 1 行追加して作成する（既存ファイルがある場合は上書きしない）。
- `/etc/pam.d/swaylock` は **`auth include login` を残したまま**、その直前に `auth sufficient pam_howdy.so` を入れる。
  `auth include login` を消すとパスワードフォールバックが失われるため絶対に残すこと。
- 参照スクリプト（内容確認用）: `~/Projects/surface-ir-helper/test-scripts/gate6-sudo-enable.sh`,
  `gate6-kde-enable.sh`, `swaylock-howdy-pam.sh`
- 適用後、**必ず別ターミナルを開いて** `sudo -v` / ロック画面で動作確認し、失敗時はパスワード認証で入れることを確認する。
- ロールバック:

```bash
sudo cp -a "/etc/pam.d/sudo.bak-howdy-<ts>"     /etc/pam.d/sudo
sudo cp -a "/etc/pam.d/kde.bak-howdy-<ts>"     /etc/pam.d/kde
sudo cp -a "/etc/pam.d/swaylock.bak-howdy-<ts>" /etc/pam.d/swaylock
# /etc/pam.d/kde を追加作成した場合のみ: sudo rm -f /etc/pam.d/kde
```

### 3.2 Howdy 導入・顔登録

1. AVX 無効の `python-dlib` と `howdy` をビルド / インストールする。
   手順は `~/Projects/surface-ir-helper/test-scripts/gate5-build-install.sh` を参照
   （helper のソースを Git 管理下に置くまではこのパスを参照する）:
   - AUR `python-dlib` の PKGBUILD で `_build_cuda=0` かつ `setup.py` に `'USE_AVX_INSTRUCTIONS': 'OFF'` を追加
   - ビルド後の `_dlib_pybind11*.so` に AVX 命令 (`ymm`/`zmm`) が含まれないことを検査
   - `howdy` をインストールし `/usr/lib/security/pam_howdy.so` の存在を確認
2. §2 の run_once スクリプトを実行して `/etc/howdy/config.ini` の値をパッチする。
3. 顔モデルを登録する:

```bash
sudo howdy -U r1ppl3 add "label"
```

4. 登録モデル `/etc/howdy/models/r1ppl3.dat` をバックアップしておく:

```bash
TS=$(date +%Y%m%d-%H%M%S)
sudo cp -a /etc/howdy/models/r1ppl3.dat "/etc/howdy/models/r1ppl3.dat.bak-howdy-${TS}"
```

5. 認識テスト: `sudo howdy test`, `sudo howdy -U r1ppl3 list`, ロック画面 / `sudo` での顔認証と
   パスワードフォールバックの両方を確認する。
6. IR LED は **固定 32.5 mA** で動作させる（自動調光しない）。
   `~/Projects/surface-ir-helper/test-scripts/gate5-apply-exposure-setup.sh` /
   `surface_ir_led.py` を参照。

### 3.3 SSH 鍵 / authorized_keys

- 秘密鍵・`~/.ssh/authorized_keys` は **手動でコピー**する。
- `~/.ssh/conf.d/surface-go.conf` は chezmoi 管理外（作成・コピーも手動）。
- **秘密鍵を dotfiles リポジトリへ絶対に入れないこと**。

### 3.4 シークレット

```bash
cp ~/.config/secrets/api-keys.env.sample ~/.config/secrets/api-keys.env
chmod 600 ~/.config/secrets/api-keys.env
```

実際の値を手動で記入する。実値はリポジトリに置かず、`.chezmoiignore` で
`.config/secrets/api-keys.env` を除外している。

### 3.5 Netbird

- パッケージ `netbird-bin` は `surface-go` pkglist から AUR (`yay`) で入る。
- 登録・常駐化は手動（環境に合わせて選択）:

```bash
sudo netbird service install    # またはパッケージ同梱の netbird@.service テンプレートを使用
sudo netbird service start
sudo netbird up                 # SSO、または既存セットアップキー: netbird up --setup-key <KEY>
netbird status
```

- `/etc/ssh/ssh_config.d/99-netbird.conf` と `/etc/resolv.conf` は **Netbird が生成する実行時ファイル**。
  他マシンへコピーしないこと。
- サービステンプレート: `netbird@.service`（必要に応じて手動で有効化）。

### 3.6 surface-ir-feeder (現時点で未自動化)

`~/Projects/surface-ir-helper` は **まだ Git 管理下にない**ため、chezmoi からの自動導入は行わない。
先にソースをコミット / バージョン管理してから、以下の手順で導入する:

1. `~/Projects/surface-ir-helper` を Git リポジトリ化し、変更をコミットする。
2. `~/Projects/surface-ir-helper/test-scripts/gate4-install.sh` を参照し、
   `/usr/local/libexec/surface-ir-feeder` と
   `/etc/systemd/system/surface-ir-feeder.service` を導入する。
3. `gate4-media-install.sh` を参照し、
   `/usr/local/libexec/surface-ir-media-setup` を導入する。
4. `v4l2loopback` のモジュールオプションは §2 の run_once スクリプト
   (`/etc/modprobe.d/v4l2loopback.conf`, `/dev/video20`) が前提。
5. サービスを有効化・起動する:

```bash
sudo systemctl enable --now surface-ir-feeder.service
sudo systemctl status surface-ir-feeder.service
```

### 3.7 `~/.config/environment.d/sway.conf` の扱い

- `.chezmoiignore` に `.config/environment.d/sway.conf` を明示的に追加しており、
  **chezmoi apply では配置されない**。
- 理由: Sway 用の `XDG_CURRENT_DESKTOP=sway` 等が Plasma / systemd-user 環境へ漏れ、
  KDE セッションや PowerDevil の挙動を壊すため。Sway セッション内でのみ読み込むこと。
- fcitx の環境変数は `~/.config/environment.d/91-fcitx.conf` と `/etc/environment`
  （run_once が追記）から供給する。

### 3.8 検証チェックリスト

Sway ログイン後、以下を確認する:

```bash
# 必須プロセス
pgrep -a 'sway|waybar|swayidle|swayosd|kanshi|wlsunset|iio-sensor-proxy|surface-ir-feeder'

# タッチ入力 ACL (ELAN9038 / event4 相当)
getfacl /dev/input/event4

# 出力・解像度
swaymsg -t get_outputs

# タッチ / ジェスチャ (lisgd) / 仮想キーボード (wvkbd)
# 画面タップ・スワイプで動作すること、必要時に virtual keyboard が呼び出せること

# 電源ボタン
# AC 接続時 / バッテリー駆動時の両方で HandlePowerKey=ignore が効き、
# 誤って即時シャットダウンしないこと
# ※ Sway 側では PowerDevil の handle-power-key インヒビタと併用して制御する
#   HandlePowerKey=ignore により systemd-logind は電源キーを無視し、
#   Plasma へ戻った際は PowerDevil の設定が効く

# サスペンド / レジューム後の復帰
# カメラ (/dev/video20)、IR LED、Howdy 認識が復帰後も動作すること

# ロック画面
# swaylock で顔認証 (pam_howdy.so) とパスワードフォールバックの両方が通ること

# Plasma へ戻った際の確認
# XDG_CURRENT_DESKTOP が sway に汚染されていないこと
# fcitx5 の入力が効くこと、PowerDevil / 電源キー設定が Plasma 側のままであること
```

Howdy / PAM に問題が出た場合は §3.1 のロールバック手順で戻し、
ターミナルからパスワード認証でログインできることを確認する。
