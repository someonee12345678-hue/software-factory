"""Chatbot service layer shared by the phone bridge and the HTTP API."""

import fcntl
import json
import math
import os
import tempfile
import time
import urllib.error
import urllib.request


class SpendingLimitError(Exception):
    """Raised when a paid AI call is blocked by spending or pricing rules."""


class ChatbotError(RuntimeError):
    """The AI couldn't be reached or gave something unreadable."""


class ChatbotService:
    def complete(self, prompt: str) -> str:
        raise NotImplementedError


class MockChatbot(ChatbotService):
    """Deterministic offline bot. A prompt containing 'flaky' fails on the
    first attempt and succeeds once a fingerprint note is present (retry).
    """

    def complete(self, prompt: str) -> str:
        plan = (
            "PLAN: 1) read the request 2) write the module "
            "3) prove with checks 4) polish and package"
        )
        if "flaky" in prompt and "fingerprint" not in prompt:
            code = "def solved():\n    raise RuntimeError('boom')\n"
        else:
            code = "def solved():\n    return 42\n"
        return plan + "\n```python\n" + code + "```\n"


class _SpendLedger:
    """Tracks daily USD spend in a JSON file with file locking."""

    def __init__(self, path: str):
        self._path = path

    @staticmethod
    def _today() -> str:
        return time.strftime("%Y-%m-%d", time.gmtime())

    def _read_locked(self) -> dict:
        if not os.path.exists(self._path):
            return {}
        # A damaged record must stop spending, not start the day again at zero.
        try:
            with open(self._path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            if not isinstance(data, dict):
                raise ValueError("not an object")
            for amount in data.values():
                if type(amount) not in (int, float) or not math.isfinite(amount) or amount < 0:
                    raise ValueError("bad amount")
            return data
        except (OSError, ValueError):
            raise SpendingLimitError("the spending record can't be read; AI calls disabled") from None

    def _write_locked(self, data: dict) -> None:
        parent = os.path.dirname(self._path) or "."
        os.makedirs(parent, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix=".spend-", dir=parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(data, handle, sort_keys=True)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp, self._path)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)

    def spent_today(self) -> float:
        parent = os.path.dirname(self._path) or "."
        os.makedirs(parent, exist_ok=True)
        with open(self._path + ".lock", "a+b") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            try:
                data = self._read_locked()
                return float(data.get(self._today(), 0.0))
            finally:
                fcntl.flock(lock, fcntl.LOCK_UN)

    def reserve(self, amount: float, limit: float) -> str:
        """Book the most a call can cost before it's made. Returns the day booked."""
        def change(data, day):
            spent = float(data.get(day, 0.0))
            if not spent + amount <= limit:
                raise SpendingLimitError(
                    f"daily limit {limit:.4f} USD would be exceeded "
                    f"(spent {spent:.4f}, worst-case call {amount:.4f})"
                )
            data[day] = spent + amount
            return day
        return self._change(change)

    def correct(self, day: str, difference: float) -> None:
        """Replace the booked amount by the real one."""
        def change(data, _today):
            data[day] = max(0.0, float(data.get(day, 0.0)) + difference)
        self._change(change)

    def _change(self, change):
        os.makedirs(os.path.dirname(self._path) or ".", exist_ok=True)
        with open(self._path + ".lock", "a+b") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            try:
                data = self._read_locked()
                result = change(data, self._today())
                self._write_locked(data)
                return result
            finally:
                fcntl.flock(lock, fcntl.LOCK_UN)


class ChatCompletionsChatbot(ChatbotService):
    """Any OpenAI-compatible /chat/completions endpoint with spending guardrails."""

    def __init__(
        self,
        base_url: str,
        model: str,
        api_key: str,
        prices: dict = None,
        spend_path: str = "data/daily_spend.json",
        max_output_tokens: int = 4096,
        limit_env: str = "FACTORY_DAILY_USD",
    ):
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._api_key = api_key or ""
        self._prices = prices if isinstance(prices, dict) else {}
        self._spend = _SpendLedger(spend_path)
        self._max_output_tokens = max(1, int(max_output_tokens))
        self._limit_env = limit_env
        self.last_cost_usd = 0.0
        self.total_cost_usd = 0.0

    def _sanitize(self, text: str) -> str:
        if self._api_key and self._api_key in text:
            return text.replace(self._api_key, "[REDACTED]")
        return text

    def _daily_limit(self) -> float:
        raw = os.environ.get(self._limit_env, "")
        try:
            value = float(raw)
        except (TypeError, ValueError):
            raise SpendingLimitError(
                f"{self._limit_env} is missing or unreadable; AI calls disabled"
            )
        if not math.isfinite(value) or value <= 0.0:
            raise SpendingLimitError(
                f"{self._limit_env} is 0 or negative; AI calls disabled"
            )
        return value

    def _model_price(self) -> tuple:
        entry = self._prices.get(self._model)
        if not isinstance(entry, dict):
            raise SpendingLimitError(f"no price configured for model {self._model!r}")
        if "input_per_1m" in entry and "output_per_1m" in entry:
            in_rate = float(entry["input_per_1m"]) / 1_000_000.0
            out_rate = float(entry["output_per_1m"]) / 1_000_000.0
        elif "input_per_1k" in entry and "output_per_1k" in entry:
            in_rate = float(entry["input_per_1k"]) / 1_000.0
            out_rate = float(entry["output_per_1k"]) / 1_000.0
        else:
            raise SpendingLimitError(f"incomplete price for model {self._model!r}")
        if not all(math.isfinite(r) and r >= 0 for r in (in_rate, out_rate)) or in_rate + out_rate == 0:
            raise SpendingLimitError(f"invalid price for model {self._model!r}")
        return in_rate, out_rate

    def complete(self, prompt: str) -> str:
        limit_usd = self._daily_limit()
        in_rate, out_rate = self._model_price()
        if not self._api_key:
            raise SpendingLimitError("no AI key; AI calls disabled")

        est_in_tokens = len(prompt.encode("utf-8")) + 64  # never more tokens than bytes
        worst_case_cost = est_in_tokens * in_rate + self._max_output_tokens * out_rate
        day = self._spend.reserve(worst_case_cost, limit_usd)

        payload = json.dumps({
            "model": self._model,
            "max_tokens": self._max_output_tokens,
            "messages": [{"role": "user", "content": prompt}],
        }).encode("utf-8")
        request = urllib.request.Request(
            self._base_url + "/chat/completions",
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer " + self._api_key,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                data = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if 400 <= exc.code < 500:  # refused, so nothing was made
                self._spend.correct(day, -worst_case_cost)
            raise ChatbotError(f"the AI company answered {exc.code}") from None
        except Exception as exc:  # it may have been billed, so the booking stays
            raise ChatbotError(self._sanitize(f"chatbot request failed: {exc}")) from None

        if not isinstance(data, dict):
            raise ChatbotError("unreadable answer from the AI company")
        choices = data.get("choices")
        content = ""
        if isinstance(choices, list) and choices and isinstance(choices[0], dict):
            msg = choices[0].get("message")
            content = msg.get("content") if isinstance(msg, dict) else ""
        content = content if isinstance(content, str) else ""

        usage = data.get("usage") if isinstance(data.get("usage"), dict) else {}
        numbers = [usage.get(k) for k in ("prompt_tokens", "completion_tokens", "total_tokens")]
        if all(type(n) is int and n >= 0 for n in numbers[:2]):
            in_tokens, out_tokens, total = numbers
            if type(total) is int:  # thinking is billed but can be missing from completion_tokens
                out_tokens = max(out_tokens, total - in_tokens)
            actual_cost = in_tokens * in_rate + out_tokens * out_rate
        else:
            actual_cost = worst_case_cost
        self.last_cost_usd = actual_cost
        self.total_cost_usd += actual_cost
        self._spend.correct(day, actual_cost - worst_case_cost)
        return content


def chatbot_from_config(config: dict) -> ChatbotService:
    chat = config.get("chatbot", {})
    if chat.get("adapter") == "chat_completions":
        key = os.environ.get(chat.get("api_key_env", ""), "")
        storage = config.get("storage", {})
        spend_path = (
            chat.get("spend_path")
            or storage.get("spend_path")
            or "data/daily_spend.json"
        )
        prices = chat.get("prices") or config.get("llm", {}).get("prices") or {}
        max_out = chat.get("max_output_tokens", 4096)
        limit_env = chat.get("limit_env", "FACTORY_DAILY_USD")
        return ChatCompletionsChatbot(
            chat["base_url"],
            chat["model"],
            key,
            prices=prices,
            spend_path=spend_path,
            max_output_tokens=max_out,
            limit_env=limit_env,
        )
    return MockChatbot()
