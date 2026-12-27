"""LLM 없이 코드로 하는 확인. 각 함수는 오류 메시지 목록을 돌려준다 (비면 통과)."""

import json
import re

LETTERS = ("A", "B", "C", "D")
# 틀림 / 맞았지만 근거 없음 / 맞았지만 근거가 틀렸거나 부족함 / 맞았고 근거도 맞음
RESULTS = ("wrong", "no_basis", "weak_basis", "solid")
BLANK = re.compile(r"_{2,}")
# 보기를 섞기 때문에 해설에 A~D 같은 기호가 있으면 틀린 해설이 된다.
CHOICE_LETTER = re.compile(r"(?<![A-Za-z])[A-D](?![A-Za-z'’])")
# Qwen은 가끔 중국어로 새어 나간다. 한자가 있으면 다시 만들게 한다.
HAN = re.compile(r"[\u4e00-\u9fff]")


def parse_json(text: str) -> dict:
    """LLM 출력에서 JSON 객체를 꺼낸다. ```json 울타리나 앞뒤 말이 붙어도 된다."""
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end < start:
        raise ValueError("JSON 객체가 없습니다.")
    data = json.loads(text[start : end + 1])
    if not isinstance(data, dict):
        raise ValueError("JSON 객체가 아닙니다.")
    return data


def _norm(s: str) -> str:
    return " ".join(s.split()).casefold()


def _blank_str(d: dict, key: str) -> bool:
    return not isinstance(d.get(key), str) or not d[key].strip()


def check_question(q: dict) -> list[str]:
    """문제, 보기, 정답 확인. 입력과 생성한 문제에 똑같이 쓴다."""
    errors = []
    if _blank_str(q, "question"):
        errors.append("question이 비어 있습니다.")
    else:
        blanks = len(BLANK.findall(q["question"]))
        if blanks != 1:
            errors.append(f"빈칸(___)이 {blanks}개입니다. 정확히 1개여야 합니다.")

    choices = q.get("choices")
    if not isinstance(choices, dict) or sorted(choices) != list(LETTERS):
        errors.append("choices는 A, B, C, D 네 개의 키를 가진 객체여야 합니다.")
    else:
        if any(not isinstance(v, str) or not v.strip() for v in choices.values()):
            errors.append("비어 있는 보기가 있습니다.")
        else:
            normed = [_norm(v) for v in choices.values()]
            if len(set(normed)) != len(normed):
                errors.append("같은 보기가 두 번 이상 있습니다.")

    if q.get("correct_answer") not in LETTERS:
        errors.append("correct_answer는 A, B, C, D 중 하나여야 합니다.")
    return errors


def check_input(p: dict) -> list[str]:
    if not isinstance(p, dict):
        return ["문제는 객체여야 합니다."]
    errors = []
    for key in ("source", "number"):
        if p.get(key) is None or not str(p[key]).strip():
            errors.append(f"{key}가 비어 있습니다.")
    errors += check_question(p)
    if p.get("my_answer") not in LETTERS:
        errors.append("my_answer는 A, B, C, D 중 하나여야 합니다.")
    result = p.get("result")
    if result not in RESULTS:
        errors.append(f"result는 {', '.join(RESULTS)} 중 하나여야 합니다.")
    elif p.get("my_answer") in LETTERS and p.get("correct_answer") in LETTERS:
        wrong = p["my_answer"] != p["correct_answer"]
        if wrong and result != "wrong":
            errors.append("my_answer가 정답과 다르면 result는 wrong이어야 합니다.")
        if not wrong and result == "wrong":
            errors.append("my_answer가 정답과 같으면 result는 wrong일 수 없습니다.")
    return errors


def _has_han(d: dict, keys: tuple[str, ...]) -> bool:
    return any(isinstance(d.get(k), str) and HAN.search(d[k]) for k in keys)


ANALYSIS_KEYS = ("point", "why_correct", "gap")


def check_analysis(a: dict) -> list[str]:
    keys = ANALYSIS_KEYS
    errors = [f"{k}가 비어 있습니다." for k in keys if _blank_str(a, k)]
    if _has_han(a, keys):
        errors.append("중국어(한자)가 섞여 있습니다. 한국어로만 써야 합니다.")
    return errors


def check_generated(g: dict, existing_questions: list[str]) -> list[str]:
    """생성한 문제 확인. existing_questions는 원본과 이미 통과한 문제들."""
    errors = check_question(g)
    if _blank_str(g, "explanation"):
        errors.append("explanation이 비어 있습니다.")
    elif CHOICE_LETTER.search(g["explanation"]):
        errors.append("explanation에 A~D 같은 보기 기호를 쓰지 말고 보기 단어로 설명해야 합니다.")
    if _has_han(g, ("question", "explanation")):
        errors.append("중국어(한자)가 섞여 있습니다. 한국어로만 써야 합니다.")
    if isinstance(g.get("question"), str):
        if _norm(g["question"]) in {_norm(q) for q in existing_questions}:
            errors.append("원본이나 이미 만든 문제와 문장이 같습니다.")
    return errors


def check_verify(v: dict, correct: str) -> list[str]:
    """정답을 모르는 풀이 결과가 정답 하나만 고르고 그게 맞는지 확인."""
    answer, possible = v.get("answer"), v.get("possible")
    if answer not in LETTERS:
        return ["풀이 결과의 answer가 A, B, C, D 중 하나가 아닙니다."]
    if not isinstance(possible, list) or any(x not in LETTERS for x in possible):
        return ["풀이 결과의 possible이 A~D 목록이 아닙니다."]

    reasons = v.get("reasons") if isinstance(v.get("reasons"), dict) else {}
    errors = []
    if answer != correct:
        why = reasons.get(answer, "")
        errors.append(f"정답을 모르는 풀이에서 정답 대신 '{answer}'를 골랐습니다. 풀이 이유: {why}")
    extra = sorted(set(possible) - {correct})
    if extra:
        errors.append(f"정답 말고도 답이 될 수 있는 보기가 있습니다: {', '.join(extra)}")
    return errors
