"""실행 기록. 한 번 실행하면 runs/<시각>/ 아래에 남는다.

- log.jsonl    단계별 입력, 출력, 실패 이유, 토큰, 시간 (한 줄씩 바로 덧붙여서 중간에 죽어도 남는다)
- passed.json  통과한 문제 (문제 하나 끝날 때마다 다시 쓴다)
- failed.json  3번 시도해도 통과 못 한 문제와 이유
- summary.json 개수, 통과율, 토큰, 시간
"""

import json
from datetime import datetime
from pathlib import Path


class Recorder:
    def __init__(self, run_dir: Path):
        self.dir = run_dir
        self.dir.mkdir(parents=True, exist_ok=True)
        self._log = (self.dir / "log.jsonl").open("a", encoding="utf-8")
        self.passed: list[dict] = []
        self.failed: list[dict] = []
        self.calls = self.input_tokens = self.output_tokens = self.elapsed_ms = 0

    def log(self, **record):
        if "input_tokens" in record:
            self.calls += 1
            self.input_tokens += record["input_tokens"]
            self.output_tokens += record["output_tokens"]
            self.elapsed_ms += record["elapsed_ms"]
        record = {"ts": datetime.now().isoformat(timespec="seconds"), **record}
        self._log.write(json.dumps(record, ensure_ascii=False) + "\n")
        self._log.flush()

    def add_passed(self, item: dict):
        self.passed.append(item)
        self._write("passed.json", self.passed)

    def add_failed(self, item: dict):
        self.failed.append(item)
        self._write("failed.json", self.failed)

    def summary(self, **extra) -> dict:
        total = len(self.passed) + len(self.failed)
        s = {
            **extra,
            "generated": len(self.passed),
            "failed": len(self.failed),
            "pass_rate": round(len(self.passed) / total, 3) if total else None,
            "llm_calls": self.calls,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "llm_seconds": round(self.elapsed_ms / 1000, 1),
        }
        self._write("summary.json", s)
        return s

    def close(self):
        # 결과가 하나도 없어도 파일은 남겨 둔다.
        self._write("passed.json", self.passed)
        self._write("failed.json", self.failed)
        self._log.close()

    def _write(self, name: str, data):
        tmp = self.dir / f"{name}.tmp"
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        tmp.replace(self.dir / name)
