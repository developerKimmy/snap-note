"""실행: llm/ 에서 python -m unittest"""

import json
import random
import tempfile
import unittest
from pathlib import Path

from harness.checks import check_generated, check_input, check_verify, parse_json
from harness.client import Reply
from harness.pipeline import MAX_ATTEMPTS, VARIANTS, Pipeline
from harness.problem import load_problems
from harness.recorder import Recorder

ORIGINAL = {
    "source": "TEST 2",
    "number": "112",
    "question": "Most picture ___ at Glowing Photo Lab go on sale at 3:00 P.M. today.",
    "choices": {"A": "framer", "B": "framing", "C": "framed", "D": "frames"},
    "correct_answer": "D",
    "my_answer": "C",
    "result": "wrong",
    "my_reason": "과거로 생각함",
}

ANALYSIS = {"point": "복합명사 수일치", "why_correct": "frames가 복수", "gap": "시제로 착각"}


def generated(question: str, correct="D") -> dict:
    return {
        "question": question,
        "choices": {"A": "printer", "B": "printing", "C": "printed", "D": "prints"},
        "correct_answer": correct,
        "explanation": "prints가 복수 명사라서 맞다.",
    }


class ChecksTest(unittest.TestCase):
    def test_parse_json_with_fence_and_text(self):
        self.assertEqual(parse_json('여기요\n```json\n{"a": 1}\n```'), {"a": 1})
        with self.assertRaises(ValueError):
            parse_json("JSON 없음")

    def test_valid_input(self):
        self.assertEqual(check_input(ORIGINAL), [])

    def test_input_errors(self):
        bad = {**ORIGINAL, "question": "no blank", "choices": {"A": "x", "B": "x", "C": "y"}, "my_answer": "E"}
        errors = check_input(bad)
        self.assertEqual(len(errors), 3)  # 빈칸, 보기 키, my_answer

    def test_result_required_and_consistent(self):
        self.assertTrue(check_input({k: v for k, v in ORIGINAL.items() if k != "result"}))
        # 틀렸는데 wrong이 아님 / 맞혔는데 wrong
        self.assertTrue(check_input({**ORIGINAL, "result": "weak_basis"}))
        self.assertTrue(check_input({**ORIGINAL, "my_answer": "D", "result": "wrong"}))
        for r in ("no_basis", "weak_basis", "solid"):
            self.assertEqual(check_input({**ORIGINAL, "my_answer": "D", "result": r}), [])

    def test_two_blanks(self):
        self.assertTrue(check_input({**ORIGINAL, "question": "___ and ___"}))

    def test_duplicate_choice_ignores_case_and_space(self):
        q = {**ORIGINAL, "choices": {"A": "Frames", "B": "framing", "C": "framed", "D": " frames"}}
        self.assertIn("같은 보기가 두 번 이상 있습니다.", check_input(q))

    def test_generated_same_as_original(self):
        g = generated(ORIGINAL["question"])
        self.assertTrue(check_generated(g, [ORIGINAL["question"]]))

    def test_explanation_with_choice_letter(self):
        g = {**generated("All photo ___ ship today."), "explanation": "D가 정답이다."}
        self.assertTrue(check_generated(g, []))
        g["explanation"] = "I'm 처럼 쓰지 않는다. prints가 맞다."
        self.assertEqual(check_generated(g, []), [])

    def test_chinese_leak(self):
        g = {**generated("All photo ___ ship today."), "explanation": "prints가 맞다. 选项是名词形式"}
        self.assertIn("중국어(한자)가 섞여 있습니다. 한국어로만 써야 합니다.", check_generated(g, []))

    def test_verify(self):
        self.assertEqual(check_verify({"answer": "D", "possible": ["D"]}, "D"), [])
        self.assertTrue(check_verify({"answer": "C", "possible": ["C"]}, "D"))
        self.assertTrue(check_verify({"answer": "D", "possible": ["C", "D"]}, "D"))
        self.assertTrue(check_verify({"answer": "E", "possible": []}, "D"))


class FakeLLM:
    """단계마다 정해 둔 응답을 순서대로 돌려준다. verify는 정답 단어를 찾아 고른다."""

    name = "fake"

    def __init__(self, generate_outputs: list, verify_wrong: int = 0):
        self.generate_outputs = list(generate_outputs)
        self.verify_wrong = verify_wrong

    def ask(self, system, user, *, max_new_tokens, temperature):
        if "분석하는" in system:
            text = json.dumps(ANALYSIS, ensure_ascii=False)
        elif "출제자" in system:
            out = self.generate_outputs.pop(0)
            text = out if isinstance(out, str) else json.dumps(out, ensure_ascii=False)
        else:
            letter = next(line[1] for line in user.splitlines() if line.endswith(") prints"))
            if self.verify_wrong:
                self.verify_wrong -= 1
                letter = "A" if letter != "A" else "B"
            text = json.dumps({"reasons": {}, "possible": [letter], "answer": letter})
        return Reply(text, 10, 5, 1)


class PipelineTest(unittest.TestCase):
    def run_pipeline(self, llm, problem=ORIGINAL):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        rec = Recorder(Path(tmp.name))
        p = {**problem, "id": "TEST 2-112", "cycle": 0}
        Pipeline(llm, rec, random.Random(0)).run_problem(p)
        rec.close()
        log = [json.loads(line) for line in (Path(tmp.name) / "log.jsonl").read_text().splitlines()]
        return rec, log

    def test_three_variants_pass(self):
        outs = [generated(f"Photo ___ number {i} ship today.") for i in range(VARIANTS)]
        rec, _ = self.run_pipeline(FakeLLM(outs))
        self.assertEqual(len(rec.passed), VARIANTS)
        self.assertEqual([q["id"] for q in rec.passed], ["TEST 2-112.1", "TEST 2-112.2", "TEST 2-112.3"])
        self.assertTrue(all(q["cycle"] == 1 and q["parent_id"] == "TEST 2-112" for q in rec.passed))
        # 보기를 섞어도 정답은 같은 단어를 가리킨다.
        self.assertTrue(all(q["choices"][q["correct_answer"]] == "prints" for q in rec.passed))

    def test_retry_with_feedback_then_pass(self):
        outs = ["not json", generated("bad"), generated("Photo ___ ship today.")]
        outs += [generated(f"Other ___ {i}.") for i in range(VARIANTS - 1)]
        rec, log = self.run_pipeline(FakeLLM(outs))
        self.assertEqual(rec.passed[0]["attempts"], 3)
        third_prompt = [r for r in log if r["stage"] == "generate"][2]["input"]["user"]
        self.assertIn("빈칸(___)이 0개", third_prompt)

    def test_verify_failure_counts_as_attempt(self):
        outs = [generated(f"Photo ___ {i}.") for i in range(VARIANTS + 1)]
        rec, _ = self.run_pipeline(FakeLLM(outs, verify_wrong=1))
        self.assertEqual(rec.passed[0]["attempts"], 2)
        self.assertEqual(len(rec.passed), VARIANTS)

    def test_gives_up_after_max_attempts(self):
        outs = ["x"] * MAX_ATTEMPTS + [generated(f"Photo ___ {i}.") for i in range(VARIANTS - 1)]
        rec, _ = self.run_pipeline(FakeLLM(outs))
        self.assertEqual(len(rec.failed), 1)
        self.assertEqual(len(rec.failed[0]["attempts"]), MAX_ATTEMPTS)
        self.assertEqual(len(rec.passed), VARIANTS - 1)

    def test_correct_but_weak_basis_is_generated(self):
        outs = [generated(f"Photo ___ {i}.") for i in range(VARIANTS)]
        llm = FakeLLM(outs)
        prompts_seen = []
        ask = llm.ask
        llm.ask = lambda system, user, **kw: (prompts_seen.append(user), ask(system, user, **kw))[1]
        rec, _ = self.run_pipeline(llm, {**ORIGINAL, "my_answer": "D", "result": "weak_basis"})
        self.assertEqual(len(rec.passed), VARIANTS)
        self.assertTrue(all(q["made_for"] == "weak_basis" for q in rec.passed))
        self.assertIn("근거가 틀렸거나 부족했다", prompts_seen[0])
        self.assertIn("그 방법으로 고른 보기는 정답이 아니어야 한다", prompts_seen[1])

    def test_skip_solid_problem(self):
        rec, log = self.run_pipeline(FakeLLM([]), {**ORIGINAL, "my_answer": "D", "result": "solid"})
        self.assertEqual((rec.passed, rec.failed), ([], []))
        self.assertEqual(log[0]["stage"], "skip")

    def test_next_cycle_input_loads(self):
        """quiz가 저장하는 모양이 다시 입력으로 읽히고 사이클이 이어진다."""
        nxt = {**generated("Photo ___ ship."), "id": "TEST 2-112.1", "source": "TEST 2",
               "number": "112", "cycle": 1, "point": "x", "my_answer": "C", "result": "wrong",
               "my_reason": ""}
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "next.json"
            path.write_text(json.dumps([nxt]))
            problems, invalid = load_problems(path)
        self.assertEqual(invalid, [])
        self.assertEqual((problems[0]["id"], problems[0]["cycle"]), ("TEST 2-112.1", 1))


if __name__ == "__main__":
    unittest.main()
