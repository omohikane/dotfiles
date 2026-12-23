from __future__ import annotations

import asyncio
import logging
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Literal

from fastapi import HTTPException
from litellm.integrations.custom_logger import CustomLogger
from litellm.proxy.proxy_server import DualCache, UserAPIKeyAuth

logger = logging.getLogger("llama_model_switcher")


class LlamaModelSwitcher(CustomLogger):
    """
    LiteLLMで指定されたモデル名に応じてactive.envを切り替え、
    llama-server@active.serviceを再起動する。
    """

    # LiteLLM上のモデル名 -> envファイル名
    # 2026-10-25: RX7900 の現行 alias に更新（旧 rx6800-* は残す）
    MODEL_MAP = {
        # --- 旧名（互換のため残す）---
        "rx6800-mero": "g4-meromero.env",
        "rx6800-qwen38": "qwen38-27b.env",
        # --- 現行 ---
        "rx7900-qwen38": "qwen38-27b.env",
        "rx7900-mero": "g4-meromero.env",
        "rx7900-g4-meromero": "g4-meromero.env",
        "rx7900-glimmer-gsq": "glimmer-15-gsq-rco-iq3_s.env",
        "rx7900-qwen4": "qwen4-35b-a3b.env",
        "rx7900-qwen4-c32k-q8": "qwen4-35b-a3b-c32k.env",
        "rx7900-qwen4-c64k-q8": "qwen4-35b-a3b-c64k.env",
        "rx7900-qwen4-c128k-q8": "qwen4-35b-a3b-c128k.env",
        "rx7900-qwen4-c128k-q4": "qwen4-35b-a3b-c128k-q4.env",
        "rx7900-qwen4-unbound": "qwen4-unbound.env",
        "rx7900-qwen4-cyber-lora": "qwen4-cyber-lora.env",
        "rx7900-qwen4-langfix": "qwen4-langfix.env",
        # local-strata-flash は別サービス（:8080）なので対象外。
        # 切り替えるには llama 停止 + strata-on が必要で、ここでは扱わない。
    }

    def __init__(self) -> None:
        super().__init__()

        self.config_dir = Path.home() / ".config" / "llama-server"
        self.active_env = self.config_dir / "active.env"
        self.service_name = "llama-server@active.service"
        self.health_url = "http://127.0.0.1:11435/health"

        self.switch_timeout = 180.0
        self.health_interval = 1.0

        # 同時に複数の切替処理が走らないようにする
        self._switch_lock = asyncio.Lock()

        # 2026-12-09: sentinel 警告のログ溢れ防止（一度警告した path を記憶）
        self._warned_sentinels: set[str] = set()

        logger.info("LlamaModelSwitcher initialized")

    async def async_pre_call_hook(
        self,
        user_api_key_dict: UserAPIKeyAuth,
        cache: DualCache,
        data: dict,
        call_type: Literal[
            "completion",
            "text_completion",
            "embeddings",
            "image_generation",
            "moderation",
            "audio_transcription",
        ],
    ) -> dict:
        requested_model = data.get("model")

        # 2026-10-25: 評価ハーネス等が llama-server を直接起動している間は切り替えない。
        #   そうしないと systemd 側が同じ :11435 を掴もうとして衝突する。
        #   抑止: LLAMA_SWITCH_DISABLE=1、または評価 sentinel（6時間以内）の存在
        #   2026-12-09: /tmp/opencode/eval-active.<pid> も見る（legacy の eval-active は従来どおり）
        guard = self._eval_guard_active()
        if os.environ.get("LLAMA_SWITCH_DISABLE") == "1" or guard:
            logger.info("Switch disabled (eval guard): model=%s", requested_model)
            return data

        env_filename = self.MODEL_MAP.get(requested_model)

        # CloudモデルやMeigaoなどは何もせず通す
        if env_filename is None:
            return data

        target_env = self.config_dir / env_filename

        if not target_env.is_file():
            logger.error("Environment file does not exist: %s", target_env)
            raise HTTPException(
                status_code=503,
                detail=f"llama-server env file not found: {target_env}",
            )

        async with self._switch_lock:
            if self._is_selected(target_env):
                if await asyncio.to_thread(self._health_ok):
                    logger.info(
                        "Model already selected and healthy: %s",
                        requested_model,
                    )
                    return data

                logger.warning(
                    "Correct model selected but backend is unhealthy: %s",
                    requested_model,
                )
            else:
                logger.info(
                    "Switching llama-server: %s -> %s",
                    requested_model,
                    target_env.name,
                )

                await asyncio.to_thread(
                    self._replace_active_symlink,
                    target_env,
                )

            await self._restart_llama_server()
            await self._wait_for_health()

            logger.info(
                "llama-server is ready: model=%s env=%s",
                requested_model,
                target_env.name,
            )

        return data

    def _eval_guard_active(self) -> bool:
        """評価 sentinel が有効かを判定する。

        - legacy の exact `eval-active`: 存在し 6 時間以内なら有効（従来どおり）
        - `eval-active.<pid>`: /proc/<pid> が存在する限り年齢に関係なく有効。
          6 時間超でも PID が生きていれば有効のまま（警告は sentinel ごとに 1 回）。
        - 死んだ PID: 無視（警告は sentinel ごとに 1 回）。
        """
        base = Path("/tmp/opencode/eval-active")
        try:
            if base.exists() and (time.time() - base.stat().st_mtime) < 6 * 3600:
                return True
        except OSError:
            pass
        # 2026-12-09: PID 付き sentinel (eval-active.<pid>) も対象。
        active = False
        for path in sorted(Path("/tmp/opencode").glob("eval-active.*")):
            pid = path.name[len("eval-active."):]
            if not pid.isdigit():
                self._warn_sentinel_once(
                    path, "Ignoring unrecognized eval sentinel: %s", path
                )
                continue
            if not Path("/proc", pid).exists():
                self._warn_sentinel_once(
                    path,
                    "Ignoring eval sentinel with dead PID: %s (pid %s)",
                    path,
                    pid,
                )
                continue
            # PID が生きている限り有効。年齢は active 判定に使わない。
            try:
                age = time.time() - path.stat().st_mtime
            except OSError:
                age = None
            if age is not None and age >= 6 * 3600:
                self._warn_sentinel_once(
                    path,
                    "Eval sentinel older than 6h but pid %s is alive; "
                    "keeping guard active: %s",
                    pid,
                    path,
                )
            active = True
        return active

    def _warn_sentinel_once(self, path: Path, msg: str, *args: object) -> None:
        """同じ sentinel についての警告は 1 回だけ出す。"""
        key = str(path)
        if key in self._warned_sentinels:
            return
        self._warned_sentinels.add(key)
        logger.warning(msg, *args)

    def _is_selected(self, target_env: Path) -> bool:
        try:
            return self.active_env.resolve(strict=True) == target_env.resolve(
                strict=True
            )
        except (FileNotFoundError, OSError):
            return False

    def _replace_active_symlink(self, target_env: Path) -> None:
        """
        active.envを新しいenvへのシンボリックリンクに置き換える。
        os.replace()により途中状態をなるべく見せない。
        """
        temporary_link = self.config_dir / (f".active.env.{os.getpid()}.tmp")

        try:
            temporary_link.unlink(missing_ok=True)
            temporary_link.symlink_to(target_env)
            os.replace(temporary_link, self.active_env)
        finally:
            temporary_link.unlink(missing_ok=True)

    async def _restart_llama_server(self) -> None:
        process = await asyncio.create_subprocess_exec(
            "systemctl",
            "--user",
            "restart",
            self.service_name,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

        stdout, stderr = await process.communicate()

        if process.returncode == 0:
            return

        stdout_text = stdout.decode(errors="replace").strip()
        stderr_text = stderr.decode(errors="replace").strip()

        logger.error(
            "systemctl restart failed: stdout=%s stderr=%s",
            stdout_text,
            stderr_text,
        )

        raise HTTPException(
            status_code=503,
            detail=(f"Failed to restart llama-server: {stderr_text or stdout_text}"),
        )

    async def _wait_for_health(self) -> None:
        deadline = time.monotonic() + self.switch_timeout

        while time.monotonic() < deadline:
            if await asyncio.to_thread(self._health_ok):
                return

            await asyncio.sleep(self.health_interval)

        raise HTTPException(
            status_code=503,
            detail=(
                "llama-server did not become healthy within "
                f"{self.switch_timeout:.0f} seconds"
            ),
        )

    def _health_ok(self) -> bool:
        try:
            with urllib.request.urlopen(
                self.health_url,
                timeout=2.0,
            ) as response:
                return 200 <= response.status < 300
        except (
            urllib.error.URLError,
            TimeoutError,
            ConnectionError,
        ):
            return False


llama_model_switcher = LlamaModelSwitcher()
