"""ID 검사 공통 로직 — notes/FEATURE_MAP.md(기능–코드–테스트 매핑)와 테스트 주석의 ID가 서로 맞는지 본다.

검사하는 것
    1. 형식     기능 ID F-{DOMAIN}-{NNN}, 테스트 ID T-{DOMAIN}-{NNN}-{TYPE}-{NNN}
    2. 중복     같은 기능 ID · 같은 테스트 ID가 두 번 나오지 않는다
    3. 참조     테스트 ID의 DOMAIN · NNN이 그 행의 기능 ID와 같다. 매핑에 적은 테스트 이름이 테스트 파일에 실제로 있다
    4. 주석     테스트 바로 위 주석의 ID가 매핑과 같다. 주석 ID가 필수인 영역(MANDATORY)은 주석이 없으면 어긋난 것이다
    5. 빈 칸    기능 행의 코드 칸이 비어 있으면 안 된다. 테스트 칸이 빈 행(아직 테스트를 만들기 전인 기능)은 건너뛴다

문제 1의 테스트(baseline-1에 커밋)는 고치지 않으므로 CATALOG 영역의 주석 ID는 선택이다.
"""

import re
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
MAP_FILE = APP / "notes" / "FEATURE_MAP.md"
TEST_DIRS = [APP / "catalog" / "tests", APP / "reservations" / "tests"]
DOMAINS = {"CATALOG", "PRICING", "PICKUP", "COMMON"}
TYPES = {"FUNC", "REG", "INT", "PERF"}
MANDATORY = {"PRICING", "PICKUP"}  # 이 영역의 테스트는 위 주석에 ID가 있어야 한다

FEATURE_RE = re.compile(r"F-([A-Z]+)-(\d{3})")
TEST_RE = re.compile(r"T-([A-Z]+)-(\d{3})-([A-Z]+)-(\d{3})")
ANY_F = re.compile(r"\bF-[\w-]+")
ANY_T = re.compile(r"\bT-[\w-]+")
TEST_PAIR = re.compile(r"(T-[\w-]+)\s*→\s*([^;]+)")
DEF_RE = re.compile(r"^\s*def (test_\w+)\(")


def read_map():
    """매핑의 기능 행 목록: [{"id", "feature", "code", "tests": {테스트 ID: [테스트 이름]}, "raw_tests", "criteria"}]."""
    rows = []
    for line in MAP_FILE.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) < 5 or not cells[0].startswith("F-"):
            continue
        tests = {}
        for test_id, names in TEST_PAIR.findall(cells[3]):
            tests[test_id.strip()] = [name.strip() for name in names.split(",") if name.strip()]
        rows.append({"id": cells[0], "feature": cells[1], "code": cells[2], "tests": tests,
                     "raw_tests": cells[3], "criteria": cells[4]})
    return rows


def read_test_comments():
    """테스트 함수 이름 → {"file", "features": [기능 ID], "tests": [테스트 ID]}. 함수 바로 위 주석 줄에서 ID를 읽는다."""
    found = {}
    for folder in TEST_DIRS:
        for path in sorted(folder.glob("test_*.py")):
            pending = []
            for line in path.read_text(encoding="utf-8").splitlines():
                stripped = line.strip()
                if stripped.startswith("#"):
                    pending.append(stripped)
                    continue
                match = DEF_RE.match(line)
                if match:
                    text = " ".join(pending)
                    found[match.group(1)] = {"file": f"{path.parent.parent.name}/tests/{path.name}",
                                             "features": ANY_F.findall(text), "tests": ANY_T.findall(text)}
                if stripped:
                    pending = []
    return found


def in_scope(row_id, domains):
    match = FEATURE_RE.fullmatch(row_id)
    return match is not None and match.group(1) in domains


def format_problems(rows):
    problems = []
    for row in rows:
        match = FEATURE_RE.fullmatch(row["id"])
        if not match:
            problems.append(f"기능 ID 형식이 틀림: {row['id']}")
        elif match.group(1) not in DOMAINS:
            problems.append(f"기능 ID의 DOMAIN이 틀림: {row['id']}(허용: {', '.join(sorted(DOMAINS))})")
        for test_id in row["tests"]:
            t = TEST_RE.fullmatch(test_id)
            if not t:
                problems.append(f"테스트 ID 형식이 틀림: {test_id}")
            elif t.group(1) not in DOMAINS or t.group(3) not in TYPES:
                problems.append(f"테스트 ID의 DOMAIN · TYPE이 틀림: {test_id}(TYPE 허용: {', '.join(sorted(TYPES))})")
    return problems


def duplicate_problems(rows):
    problems, seen_f, seen_t = [], set(), set()
    for row in rows:
        if row["id"] in seen_f:
            problems.append(f"기능 ID가 중복됨: {row['id']}")
        seen_f.add(row["id"])
        for test_id in row["tests"]:
            if test_id in seen_t:
                problems.append(f"테스트 ID가 중복됨: {test_id}")
            seen_t.add(test_id)
    return problems


def reference_problems(rows, comments):
    problems = []
    for row in rows:
        if not row["code"]:
            problems.append(f"{row['id']}: 코드 칸이 비어 있다")
        f = FEATURE_RE.fullmatch(row["id"])
        for test_id, names in row["tests"].items():
            t = TEST_RE.fullmatch(test_id)
            if f and t and (t.group(1), t.group(2)) != (f.group(1), f.group(2)):
                problems.append(f"{test_id}: 기능 ID와 맞지 않는 행({row['id']})에 적혀 있다")
            if not names:
                problems.append(f"{test_id}: 테스트 이름이 비어 있다")
            for name in names:
                if name not in comments:
                    problems.append(f"{test_id}: 매핑의 테스트 {name}이(가) 테스트 파일에 없다")
    return problems


def comment_problems(rows, comments, all_rows, domains, mandatory=MANDATORY):
    """테스트 주석의 ID가 매핑과 같은지. 필수 영역은 주석이 없어도 어긋난 것이다.

    rows는 이번에 검사하는 영역의 행, all_rows는 전체 매핑이다. 주석 → 매핑 방향은 전체 매핑을 기준으로 하되,
    이 영역의 ID가 적힌 주석만 본다(다른 영역의 주석은 그 영역의 검사가 본다).
    """
    problems = []
    for row in rows:
        f = FEATURE_RE.fullmatch(row["id"])
        domain = f.group(1) if f else None
        for test_id, names in row["tests"].items():
            for name in names:
                info = comments.get(name)
                if info is None:
                    continue  # 참조 검사가 알린다
                if not info["tests"] and not info["features"]:
                    if domain in mandatory:
                        problems.append(f"{name}: 위 주석에 ID가 없다(매핑은 {row['id']} · {test_id})")
                    continue
                if row["id"] not in info["features"]:
                    problems.append(f"{name}: 주석의 기능 ID {info['features']}가 매핑의 {row['id']}와 다르다")
                if test_id not in info["tests"]:
                    problems.append(f"{name}: 주석의 테스트 ID {info['tests']}가 매핑의 {test_id}와 다르다")
    mapped_f = {row["id"] for row in all_rows}
    mapped_t = {t for row in all_rows for t in row["tests"]}
    for name, info in comments.items():
        for f in info["features"]:
            if in_scope(f, domains) and f not in mapped_f:
                problems.append(f"{name}: 주석의 기능 ID {f}가 매핑에 없다")
        for t in info["tests"]:
            t_match = TEST_RE.fullmatch(t)
            if t_match and t_match.group(1) in domains and t not in mapped_t:
                problems.append(f"{name}: 주석의 테스트 ID {t}가 매핑에 없다")
    return problems


def all_problems(domains):
    """주어진 영역(DOMAIN 집합)의 매핑 행에 대한 모든 어긋남 목록. 비어 있으면 통과."""
    all_rows = read_map()
    rows = [row for row in all_rows if in_scope(row["id"], domains) or not FEATURE_RE.fullmatch(row["id"])]
    comments = read_test_comments()
    return (format_problems(rows) + duplicate_problems(rows)
            + reference_problems(rows, comments) + comment_problems(rows, comments, all_rows, domains))
