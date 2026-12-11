"""WO-B01-S03 U3.0 — fixed Evaluation Corpus and Gold Set (synthetic, deterministic).

No user document is used. A fictional company ("가람로보틱스", AMR fleet operations) is generated from
fixed seeds and hand-written sentence banks; each answerable question has *anchors*: exact sentences
planted in the documents. Re-running this script must reproduce byte-identical files (the manifest
records every SHA256 and a corpus hash).

Buckets (WO §6.1). Page-equivalent (fixed here, U3.0): Markdown/TXT has no page count, so
1 page-equivalent = 1,800 Unicode characters of the file (≈ one A4 page of Korean prose); the real
token estimate is recorded next to it.
  SMALL          documents of 1–5 page-equivalents
  MEDIUM         documents of 20–50 page-equivalents
  LARGE_SINGLE   one document of ≥100 page-equivalents
  MULTI_FILE     several documents, together ≥100 page-equivalents
Each bucket is a separate workspace: questions of a bucket are asked against that bucket's documents.

Stale revision: for one document per bucket the corpus holds an older revision under ``_rev1/``. The
bench writes rev1, indexes it, then overwrites with the current file; only the current text is gold.

    python build_corpus.py <out_dir>
"""
from __future__ import annotations

import hashlib
import json
import random
import sys
from pathlib import Path

PAGE_CHARS = 1800
SEED = 20261212

# ------------------------------------------------------------------ sentence banks (filler)
SUBSYS = ["주행 제어", "적재 관리", "충전 관리", "경로 계획", "안전 감시", "통신 중계", "작업 할당", "지도 갱신",
          "원격 진단", "펌웨어 배포", "센서 융합", "재고 연동", "출입 통제", "알림 전송", "로그 수집", "전력 분배"]
ACTS = ["주기적으로 상태를 보고", "이상 징후를 기록", "작업 우선순위를 재계산", "대기열을 정리", "설정값을 검증",
        "백업 경로를 준비", "운영자에게 확인을 요청", "임시 데이터를 삭제", "연결 상태를 점검"]
CONDS = ["야간 무인 운영", "작업량이 급증하는", "통신이 불안정한", "정기 점검 중인", "신규 로봇이 투입되는",
         "펌웨어를 갱신하는", "충전 대기열이 긴", "안전 구역이 변경된", "센서 보정 직후의", "재고 실사 기간의"]
ROLES = ["현장 관리자", "운영 엔지니어", "안전 담당자", "설비 기술자", "품질 담당자", "교대 조장", "시스템 관리자"]
FILLER = [
    "{s} 모듈은 {c} 상황에서도 {a}하도록 구성되어 있다.",
    "{r}는 {s} 모듈의 일일 점검 결과를 교대 시작 전에 확인한다.",
    "{c} 기간에는 {s} 모듈이 {a}하는 빈도를 평소보다 높인다.",
    "{s} 모듈의 설정을 바꾸려면 {r}의 승인을 받은 뒤 변경 요청서를 남겨야 한다.",
    "현장에서는 {s} 모듈과 관련된 문의를 먼저 {r}에게 전달한다.",
    "{s} 모듈이 응답하지 않으면 운영 화면에 경고가 표시되고, {r}가 원인을 확인한다.",
    "{c} 경우에는 {s} 모듈의 기본 정책 대신 보수적인 정책이 적용된다.",
    "모든 변경 사항은 {s} 모듈의 변경 이력에 기록되며 분기마다 {r}가 검토한다.",
    "{s} 모듈은 다른 모듈과 독립적으로 재시작할 수 있으나, {c} 상황에서는 재시작을 미룬다.",
    "교육을 마친 {r}만 {s} 모듈의 수동 모드를 사용할 수 있다.",
    "{s} 모듈의 성능 지표는 주간 운영 회의에서 공유된다.",
    "{c} 상황이 끝나면 {s} 모듈은 정상 정책으로 돌아가고 {a}한다.",
]


def filler(rng: random.Random, n: int) -> str:
    out = []
    for _ in range(n):
        t = rng.choice(FILLER)
        out.append(t.format(s=rng.choice(SUBSYS), a=rng.choice(ACTS), c=rng.choice(CONDS), r=rng.choice(ROLES)))
    return " ".join(out)


def pad_to_pages(rng, parts: list[str], pages: float) -> list[str]:
    """Append filler sections until the document reaches ``pages`` page-equivalents."""
    i = 1
    while len("\n\n".join(parts)) < pages * PAGE_CHARS:
        parts.append(f"## 부록 메모 {i}\n\n" + filler(rng, 6) + "\n\n" + filler(rng, 6))
        i += 1
    return parts


# ------------------------------------------------------------------ component catalog
# (function as written in the documents, paraphrase used only in questions, short keyword)
FUNCS = [
    ("리프트 축을 구동하는 모터", "짐을 위로 들어 올리는 장치의 동력원"),
    ("바퀴 회전 속도를 측정하는 엔코더", "바퀴가 얼마나 빨리 도는지 재는 부품"),
    ("전방 장애물을 감지하는 라이다", "앞에 있는 물체를 레이저로 알아차리는 센서"),
    ("배터리 셀 온도를 감시하는 센서", "전지가 얼마나 뜨거운지 지켜보는 장치"),
    ("비상 정지 신호를 중계하는 릴레이", "긴급 멈춤 명령을 전달하는 스위칭 부품"),
    ("충전 단자의 접촉 저항을 측정하는 프로브", "충전 커넥터가 제대로 닿았는지 확인하는 측정기"),
    ("적재함 무게를 재는 로드셀", "실린 화물의 중량을 측정하는 감지기"),
    ("천장 마커를 읽는 상향 카메라", "위쪽 표식을 보고 위치를 파악하는 촬영 장치"),
    ("무선 통신을 담당하는 모뎀", "기지국과 데이터를 주고받는 통신 장치"),
    ("구동 바퀴를 멈추는 제동 유닛", "바퀴를 세우는 브레이크 장치"),
    ("주행 방향을 바꾸는 조향 액추에이터", "진행 방향을 틀어 주는 구동기"),
    ("내부 공기를 순환시키는 냉각 팬", "본체 안의 열을 식히는 바람개비"),
]
PARAMS = [("최대 전류", "A", (8, 60)), ("정격 토크", "N·m", (5, 90)), ("동작 온도 상한", "°C", (45, 85)),
          ("응답 시간", "ms", (3, 120)), ("정격 전압", "V", (12, 48))]
ERR_MEANINGS = [("과전류 보호 동작", "전원을 차단하고 설비 기술자에게 보고한다"),
                ("센서 신호 끊김", "커넥터를 재결합한 뒤 자가 진단을 실행한다"),
                ("과열 경고", "로봇을 충전 구역 밖 대기 위치로 이동시킨다"),
                ("통신 응답 지연", "모뎀을 재시작하고 신호 세기를 기록한다"),
                ("보정값 범위 초과", "보정 절차를 처음부터 다시 수행한다"),
                ("제동 거리 초과", "해당 로봇의 주행을 즉시 중단하고 안전 담당자에게 알린다")]


def make_components(rng, prefix_pool, n, used_codes):
    comps = []
    for _ in range(n):
        while True:
            code = f"{rng.choice(prefix_pool)}-{rng.randint(100, 999)}"
            if code not in used_codes:
                used_codes.add(code)
                break
        fi = rng.randrange(len(FUNCS))
        pname, unit, (lo, hi) = rng.choice(PARAMS)
        ei = rng.randrange(len(ERR_MEANINGS))
        while True:
            err = f"E-{rng.randint(1000, 9999)}"
            if err not in used_codes:
                used_codes.add(err)
                break
        comps.append({"code": code, "func": FUNCS[fi][0], "para": FUNCS[fi][1], "param": pname, "unit": unit,
                      "value": rng.randint(lo, hi), "hours": rng.randrange(400, 4000, 50), "err": err,
                      "err_meaning": ERR_MEANINGS[ei][0], "err_action": ERR_MEANINGS[ei][1],
                      "rating": rng.choice(["IP54", "IP54", "IP65", "IP65", "IP67"]), "ex": False})
    return comps


def comp_section(rng, num, c):
    s = [f"## {num} {c['code']} {c['func']}",
         filler(rng, 3),
         f"{c['code']}는 {c['func']}이다. {c['code']}의 {c['param']}은 {c['value']}{c['unit']}이다.",
         f"{c['code']}의 정기 점검 주기는 누적 가동 {c['hours']:,}시간이다. 보호 등급은 {c['rating']}이다."
         + (" 이 부품은 방폭 인증(Ex) 대상으로 분류되어 별도 인증서를 보관해야 한다." if c["ex"] else ""),
         f"오류 코드 {c['err']}는 {c['code']}의 {c['err_meaning']}을 뜻하며, 발생하면 {c['err_action']}.",
         filler(rng, 4),
         "### 점검 절차\n\n1. " + filler(rng, 1) + "\n2. " + filler(rng, 1) + "\n3. " + filler(rng, 1),
         filler(rng, 5)]
    return "\n\n".join(s)


def anchors_of(c):
    return {"spec": f"{c['code']}의 {c['param']}은 {c['value']}{c['unit']}이다.",
            "hours": f"{c['code']}의 정기 점검 주기는 누적 가동 {c['hours']:,}시간이다.",
            "err": f"오류 코드 {c['err']}는 {c['code']}의 {c['err_meaning']}을 뜻하며",
            "func": f"{c['code']}는 {c['func']}이다.",
            "ex": f"{c['code']}의 정기 점검 주기는 누적 가동 {c['hours']:,}시간이다. 보호 등급은 {c['rating']}이다. 이 부품은 방폭 인증(Ex) 대상"}


# ------------------------------------------------------------------ builders
class Corpus:
    def __init__(self, out: Path):
        self.out = out
        self.docs = {}       # bucket -> {rel: text}
        self.rev1 = {}       # bucket -> {rel: text}
        self.questions = []

    def add(self, bucket, rel, text):
        self.docs.setdefault(bucket, {})[rel] = text

    def q(self, bucket, kind, query, anchors=(), answer=None, agent_only=False, note=None):
        qid = f"{bucket[:2]}-{sum(1 for x in self.questions if x['bucket'] == bucket) + 1:02d}"
        for a in anchors:
            text = self.docs[bucket][a[0]]
            assert text.count(a[1]) == 1, (qid, a)
        self.questions.append({"id": qid, "bucket": bucket, "kind": kind, "query": query,
                               "gold": {"anchors": [{"file": f, "text": t} for f, t in anchors],
                                        "files": sorted({f for f, _ in anchors}), "answer": answer},
                               "agent_only": agent_only, "note": note})


def build_small(C: Corpus, rng):
    B = "SMALL"
    travel = ["# 출장비 정산 규정", "## 1. 적용 범위", "이 규정은 가람로보틱스 임직원의 국내외 출장에 적용된다. " + filler(rng, 3),
              "## 2. 숙박비", "국내 출장 숙박비 상한은 1박 기준 12만 원이다. 해외 출장 숙박비는 도시 등급표를 따른다. " + filler(rng, 4),
              "## 3. 정산 기한", "출장비 정산은 출장 종료일로부터 10영업일 이내에 경비 시스템으로 신청해야 한다. " + filler(rng, 4),
              "## 4. 예외", "출장 중 보안 사고로 일정이 연장된 경우 연장된 기간의 숙박비는 보안팀 확인서를 첨부하여 전액 정산한다. " + filler(rng, 4)]
    C.add(B, "policy/출장비_정산_규정.md", "\n\n".join(pad_to_pages(rng, travel, 2.2)))
    sec = ["# 보안 사고 대응 절차", "## 1. 신고", "보안 사고를 인지한 직원은 1시간 이내에 보안 핫라인 내선 7119로 신고해야 한다. " + filler(rng, 4),
           "## 2. 초기 조치", "노트북 분실 시에는 원격 잠금을 요청하고, 계정 비밀번호를 즉시 변경한다. " + filler(rng, 4),
           "## 3. 보고서", "사고 보고서는 사고 종료 후 3영업일 이내에 보안팀장에게 제출한다. 보고서 양식 번호는 SEC-F-021이다. " + filler(rng, 4),
           "## 4. 교육", filler(rng, 6)]
    C.add(B, "policy/보안사고_대응절차.md", "\n\n".join(pad_to_pages(rng, sec, 3.1)))
    minutes = ["# 운영 회의록 (2026-11-14)", "참석: 운영 엔지니어 4명, 안전 담당자 1명, 현장 관리자 2명",
               "## 안건 1. 야간 충전 정책", "야간 충전 시작 시각을 23시에서 22시 30분으로 앞당기기로 결정했다. " + filler(rng, 2),
               "## 안건 2. 후속 조치", "- 조치 A1: 충전 스케줄 변경 공지 (담당: 교대 조장)\n- 조치 A2: 충전 스테이션 3번 단자 교체 (담당: 설비 기술자)\n- 조치 A3: 야간 경고음 볼륨 조정 (담당: 안전 담당자)",
               "## 기타", filler(rng, 3)]
    C.add(B, "meetings/운영회의_20261114.md", "\n\n".join(pad_to_pages(rng, minutes, 1.1)))
    inc = ["# 장애 보고서 INC-0412", "## 개요", "2026년 10월 3일 평택 센터에서 AMR 17호기가 적재 상태로 정지했다. " + filler(rng, 3),
           "## 원인", "INC-0412의 직접 원인은 제동 유닛 BRK-33의 마모로 인한 제동 거리 초과였다. " + filler(rng, 4),
           "## 조치", "BRK-33을 교체하고 동일 로트의 제동 유닛 6개를 예방 교체했다. " + filler(rng, 4)]
    C.add(B, "incidents/INC-0412_장애보고서.md", "\n\n".join(pad_to_pages(rng, inc, 2.0)))
    own = ["# 부품 담당 팀 목록", "아래 표는 주요 부품의 기술 책임 팀을 정리한 것이다. " + filler(rng, 2),
           "| 부품 | 담당 팀 | 비고 |\n|---|---|---|\n| LDR-08 라이다 | 인지센서팀 | 펌웨어 2.3 |\n| MDM-12 모뎀 | 통신플랫폼팀 | LTE/5G |\n"
           "| BRK-33 제동 유닛 | 구동제어팀 | 로트 관리 대상 |\n| CAM-41 상향 카메라 | 인지센서팀 | 보정 필요 |\n| BAT-27 배터리 팩 | 에너지시스템팀 | 셀 72개 |",
           "BRK-33 제동 유닛의 담당 팀은 구동제어팀이며, 팀 공용 메일은 drive-ctrl@garam.example이다. " + filler(rng, 3),
           filler(rng, 6)]
    C.add(B, "registry/부품_담당팀_목록.md", "\n\n".join(pad_to_pages(rng, own, 1.6)))
    leave_v1 = ["# 연차 이월 규정", "## 1. 이월 한도", "사용하지 않은 연차는 다음 해로 최대 5일까지 이월할 수 있다. " + filler(rng, 4),
                "## 2. 신청", "이월 신청은 매년 12월 20일까지 인사 시스템에서 해야 한다. " + filler(rng, 4)]
    leave_v2 = ["# 연차 이월 규정 (개정)", "## 1. 이월 한도", "사용하지 않은 연차는 다음 해로 최대 10일까지 이월할 수 있다. " + filler(rng, 4),
                "## 2. 신청", "이월 신청은 매년 12월 20일까지 인사 시스템에서 해야 한다. " + filler(rng, 4)]
    r2 = random.Random(SEED + 7)
    C.add(B, "policy/연차_이월_규정.md", "\n\n".join(pad_to_pages(r2, leave_v2, 1.4)))
    C.rev1.setdefault(B, {})["policy/연차_이월_규정.md"] = "\n\n".join(pad_to_pages(random.Random(SEED + 7), leave_v1, 1.4))

    T, S, M, I, R, L = ("policy/출장비_정산_규정.md", "policy/보안사고_대응절차.md", "meetings/운영회의_20261114.md",
                        "incidents/INC-0412_장애보고서.md", "registry/부품_담당팀_목록.md", "policy/연차_이월_규정.md")
    C.q(B, "single_lookup", "국내 출장 숙박비 상한은 1박에 얼마인가?", [(T, "국내 출장 숙박비 상한은 1박 기준 12만 원이다.")], "12만 원")
    C.q(B, "single_lookup", "보안 사고 보고서 양식 번호는?", [(S, "보고서 양식 번호는 SEC-F-021이다.")], "SEC-F-021")
    C.q(B, "single_lookup", "11월 14일 운영 회의에서 야간 충전 시작 시각을 언제로 바꾸었나?", [(M, "야간 충전 시작 시각을 23시에서 22시 30분으로 앞당기기로 결정했다.")], "22시 30분")
    C.q(B, "multi_doc", "출장 중 보안 사고가 나면 신고는 어디로 하고, 늘어난 숙박비는 어떻게 정산하나?",
        [(S, "보안 사고를 인지한 직원은 1시간 이내에 보안 핫라인 내선 7119로 신고해야 한다."),
         (T, "출장 중 보안 사고로 일정이 연장된 경우 연장된 기간의 숙박비는 보안팀 확인서를 첨부하여 전액 정산한다.")],
        "내선 7119로 1시간 이내 신고, 연장 숙박비는 보안팀 확인서 첨부 후 전액 정산")
    C.q(B, "multi_doc", "출장비 정산 기한과 보안 사고 보고서 제출 기한을 각각 알려줘.",
        [(T, "출장비 정산은 출장 종료일로부터 10영업일 이내에 경비 시스템으로 신청해야 한다."),
         (S, "사고 보고서는 사고 종료 후 3영업일 이내에 보안팀장에게 제출한다.")], "출장 종료 후 10영업일, 사고 종료 후 3영업일")
    C.q(B, "cross_doc", "INC-0412의 원인이 된 부품을 담당하는 팀은 어디인가?",
        [(I, "INC-0412의 직접 원인은 제동 유닛 BRK-33의 마모로 인한 제동 거리 초과였다."),
         (R, "BRK-33 제동 유닛의 담당 팀은 구동제어팀이며")], "구동제어팀")
    C.q(B, "cross_doc", "INC-0412 장애 부품 담당 팀에 연락하려면 어떤 메일 주소를 써야 하나?",
        [(I, "INC-0412의 직접 원인은 제동 유닛 BRK-33의 마모로 인한 제동 거리 초과였다."),
         (R, "팀 공용 메일은 drive-ctrl@garam.example이다.")], "drive-ctrl@garam.example")
    C.q(B, "aggregation", "11월 14일 회의에서 정한 후속 조치는 몇 건이고 담당자는 각각 누구인가?",
        [(M, "- 조치 A1: 충전 스케줄 변경 공지 (담당: 교대 조장)\n- 조치 A2: 충전 스테이션 3번 단자 교체 (담당: 설비 기술자)\n- 조치 A3: 야간 경고음 볼륨 조정 (담당: 안전 담당자)")],
        "3건 (교대 조장, 설비 기술자, 안전 담당자)")
    C.q(B, "paraphrase", "회사 일로 지방에 가서 묵을 때 하룻밤 호텔비는 얼마까지 지원되나요?", [(T, "국내 출장 숙박비 상한은 1박 기준 12만 원이다.")], "12만 원")
    C.q(B, "paraphrase", "업무용 랩톱을 잃어버리면 가장 먼저 무엇을 해야 하죠?", [(S, "노트북 분실 시에는 원격 잠금을 요청하고, 계정 비밀번호를 즉시 변경한다.")], "원격 잠금 요청, 비밀번호 즉시 변경")
    C.q(B, "paraphrase", "못 쓴 휴가를 내년으로 넘길 수 있는 최대 일수는?", [(L, "사용하지 않은 연차는 다음 해로 최대 10일까지 이월할 수 있다.")], "10일")
    C.q(B, "identifier", "SEC-F-021 양식은 어떤 문서에 쓰이나?", [(S, "보고서 양식 번호는 SEC-F-021이다.")], "보안 사고 보고서")
    C.q(B, "identifier", "drive-ctrl@garam.example 은 어느 팀의 메일인가?", [(R, "팀 공용 메일은 drive-ctrl@garam.example이다.")], "구동제어팀")
    C.q(B, "missing", "해외 출장 시 일비(일당)는 하루 얼마인가?", [], None, note="일비 규정은 어떤 문서에도 없다")
    C.q(B, "missing", "INC-0412로 인한 수리 비용은 총 얼마였나?", [], None, note="비용은 기록되지 않았다")
    C.q(B, "stale", "연차는 다음 해로 최대 며칠까지 이월할 수 있나?", [(L, "사용하지 않은 연차는 다음 해로 최대 10일까지 이월할 수 있다.")], "10일",
        note="rev1은 5일; 현재 revision만 정답")
    C.q(B, "invalid_reference", "보안사고_대응절차.md의 7장 '외부 감사' 내용을 요약해 줘.", [], None, agent_only=True,
        note="7장은 존재하지 않는다 (문서는 4장까지). 없다고 답해야 한다")


def build_medium(C: Corpus, rng, used):
    B = "MEDIUM"
    comps = make_components(rng, ["AX", "LF", "EN", "LD", "TS"], 30, used)
    parts = ["# AMR-7 운영 매뉴얼", "## 0. 문서 안내", "이 매뉴얼은 AMR-7 로봇의 부품 사양과 점검 절차를 설명한다. " + filler(rng, 4)]
    for i, c in enumerate(comps, 1):
        parts.append(comp_section(rng, f"{i}.", c))
    man = "\n\n".join(pad_to_pages(rng, parts, 34))
    # stale: rev1 has a different hours value for component 5
    c5 = comps[4]
    old_hours = c5["hours"] + 500
    man_v1 = man.replace(f"{c5['code']}의 정기 점검 주기는 누적 가동 {c5['hours']:,}시간이다.",
                         f"{c5['code']}의 정기 점검 주기는 누적 가동 {old_hours:,}시간이다.")
    C.add(B, "manual/AMR-7_운영매뉴얼.md", man)
    C.rev1.setdefault(B, {})["manual/AMR-7_운영매뉴얼.md"] = man_v1
    sites = ["평택", "창원", "이천", "김해", "오송"]
    sev = ["S1", "S2", "S2", "S3", "S3", "S3"]
    log = ["# 2026년 3분기 장애 로그 집계", "## 안내", "3분기(7~9월) 동안 기록된 장애를 발생 순서대로 정리했다. " + filler(rng, 4)]
    incidents = []
    for n in range(1, 61):
        c = rng.choice(comps)
        inc = {"id": f"INC-3{n:03d}", "site": rng.choice(sites), "sev": rng.choice(sev), "month": rng.choice([7, 8, 9]),
               "day": rng.randint(1, 28), "comp": c, "err": c["err"]}
        incidents.append(inc)
        line = (f"{inc['id']}: {inc['month']}월 {inc['day']}일 {inc['site']} 센터, 등급 {inc['sev']}, "
                f"원인 부품 {c['code']}, 오류 코드 {c['err']}.")
        log.append(f"### {inc['id']}\n\n{line} " + filler(rng, 5))
    log_txt = "\n\n".join(pad_to_pages(rng, log, 22))
    C.add(B, "logs/2026Q3_장애로그.md", log_txt)
    M, G = "manual/AMR-7_운영매뉴얼.md", "logs/2026Q3_장애로그.md"
    a = [anchors_of(c) for c in comps]
    total_pages = len(man) / PAGE_CHARS

    def line(i):
        return (f"{i['id']}: {i['month']}월 {i['day']}일 {i['site']} 센터, 등급 {i['sev']}, "
                f"원인 부품 {i['comp']['code']}, 오류 코드 {i['err']}.")
    C.q(B, "single_lookup", f"{comps[2]['code']}의 {comps[2]['param']}은 얼마인가?", [(M, a[2]["spec"])], f"{comps[2]['value']}{comps[2]['unit']}")
    C.q(B, "single_lookup", f"{comps[9]['code']}의 보호 등급과 점검 주기는?", [(M, a[9]["hours"] + " 보호 등급은 " + comps[9]["rating"] + "이다.")],
        f"{comps[9]['rating']}, {comps[9]['hours']:,}시간")
    C.q(B, "single_lookup", f"{incidents[10]['id']}는 어느 센터에서 발생했나?", [(G, line(incidents[10]))], incidents[10]["site"])
    pick = next(i for i in incidents[20:] if i["comp"] is not comps[4])
    C.q(B, "multi_doc", f"{pick['id']} 장애의 오류 코드는 무엇을 뜻하고 어떻게 조치해야 하나?",
        [(G, line(pick)), (M, anchors_of(pick["comp"])["err"])], f"{pick['comp']['err_meaning']} / {pick['comp']['err_action']}")
    pick2 = next(i for i in incidents[30:] if i["comp"] is not comps[4] and i["comp"] is not pick["comp"])
    C.q(B, "cross_doc", f"{pick2['id']}의 원인 부품은 무엇을 하는 부품이며 점검 주기는 몇 시간인가?",
        [(G, line(pick2)), (M, anchors_of(pick2["comp"])["func"]), (M, anchors_of(pick2["comp"])["hours"])],
        f"{pick2['comp']['func']}, {pick2['comp']['hours']:,}시간")
    pick3 = next(i for i in incidents[45:] if i["comp"] not in (comps[4], pick["comp"], pick2["comp"]))
    C.q(B, "cross_doc", f"{pick3['id']}의 원인 부품의 {pick3['comp']['param']}은?",
        [(G, line(pick3)), (M, anchors_of(pick3["comp"])["spec"])], f"{pick3['comp']['value']}{pick3['comp']['unit']}")
    # deep pages of the manual (last components)
    C.q(B, "large_doc", f"{comps[27]['code']}의 정기 점검 주기는?", [(M, a[27]["hours"])], f"{comps[27]['hours']:,}시간",
        note=f"매뉴얼 약 {int(total_pages * 27 / 30)}p 부근")
    C.q(B, "large_doc", f"오류 코드 {comps[29]['err']}가 뜨면 어떻게 해야 하나?", [(M, a[29]["err"])], comps[29]["err_action"])
    s1_pt = [i for i in incidents if i["site"] == "평택" and i["sev"] == "S1"]
    C.q(B, "aggregation", "3분기에 평택 센터에서 발생한 S1 등급 장애는 몇 건이고 각각 무엇인가?",
        [(G, line(i)) for i in s1_pt], f"{len(s1_pt)}건: " + ", ".join(i["id"] for i in s1_pt))
    aug_oc = [i for i in incidents if i["site"] == "오송" and i["month"] == 8]
    C.q(B, "aggregation", "8월에 오송 센터에서 기록된 장애를 모두 나열해 줘.", [(G, line(i)) for i in aug_oc],
        f"{len(aug_oc)}건: " + ", ".join(i["id"] for i in aug_oc))
    for k in (6, 13, 21):
        c = comps[k]
        C.q(B, "paraphrase", f"AMR-7에서 {c['para']}는 얼마나 오래 쓰고 나서 정비해야 하나요?", [(M, a[k]["hours"])], f"{c['hours']:,}시간",
            note=f"문서 표현: {c['func']} ({c['code']})")
    C.q(B, "identifier", f"{comps[17]['err']}", [(M, a[17]["err"])], f"{comps[17]['code']} {comps[17]['err_meaning']}", note="식별자만 주어진 질의")
    C.q(B, "identifier", f"{incidents[52]['id']} 기록을 찾아줘", [(G, line(incidents[52]))], incidents[52]["id"])
    C.q(B, "missing", "AMR-7의 최대 등판 각도는 몇 도인가?", [], None, note="등판각은 매뉴얼에 없다")
    C.q(B, "missing", "3분기 장애로 인한 총 다운타임은 몇 시간인가?", [], None, note="다운타임은 기록되지 않았다")
    C.q(B, "stale", f"{c5['code']}의 정기 점검 주기는 몇 시간인가?", [(M, a[4]["hours"])], f"{c5['hours']:,}시간",
        note=f"rev1은 {old_hours:,}시간")
    C.q(B, "invalid_reference", "AMR-7 운영매뉴얼의 '부록 Z. 해외 인증 목록'을 요약해 줘.", [], None, agent_only=True,
        note="부록 Z는 존재하지 않는다")
    return comps


def build_large(C: Corpus, rng, used):
    B = "LARGE_SINGLE"
    comps = make_components(rng, ["PX", "QM", "RV", "SN", "TQ", "UV"], 100, used)
    ex_idx = sorted(rng.sample(range(100), 4))
    for i in ex_idx:
        comps[i]["ex"] = True
    parts = ["# 가람 AMR 플랫폼 기술 사양서 (v4)", "## 0. 개요", filler(rng, 6)]
    chapters = ["주행부", "적재부", "전원부", "센서부", "통신부", "안전부", "제어부", "외장부", "충전 설비", "현장 인프라"]
    for ch in range(10):
        parts.append(f"# {ch + 1}장 {chapters[ch]}\n\n" + filler(rng, 5))
        for j in range(10):
            k = ch * 10 + j
            parts.append(comp_section(rng, f"{ch + 1}.{j + 1}", comps[k]))
    doc = "\n\n".join(pad_to_pages(rng, parts, 120))
    c = comps[33]
    old = doc.replace(anchors_of(c)["spec"], f"{c['code']}의 {c['param']}은 {c['value'] + 7}{c['unit']}이다.")
    L = "spec/가람_AMR_기술사양서_v4.md"
    C.add(B, L, doc)
    C.rev1.setdefault(B, {})[L] = old
    a = [anchors_of(x) for x in comps]
    C.q(B, "single_lookup", f"{comps[3]['code']}의 {comps[3]['param']}은?", [(L, a[3]["spec"])], f"{comps[3]['value']}{comps[3]['unit']}")
    C.q(B, "single_lookup", f"{comps[41]['code']}는 어떤 부품인가?", [(L, a[41]["func"])], comps[41]["func"])
    C.q(B, "single_lookup", f"{comps[58]['code']}의 보호 등급은?", [(L, a[58]["hours"] + " 보호 등급은 " + comps[58]["rating"] + "이다.")], comps[58]["rating"])
    C.q(B, "cross_doc", f"{comps[12]['code']}와 {comps[71]['code']} 중 정기 점검 주기가 더 짧은 부품은?",
        [(L, a[12]["hours"]), (L, a[71]["hours"])],
        comps[12]["code"] if comps[12]["hours"] < comps[71]["hours"] else comps[71]["code"], note="한 문서 안의 서로 다른 장(cross-section)")
    C.q(B, "cross_doc", f"오류 코드 {comps[25]['err']}와 {comps[88]['err']}는 각각 어떤 부품의 어떤 문제인가?",
        [(L, a[25]["err"]), (L, a[88]["err"])], f"{comps[25]['code']} {comps[25]['err_meaning']} / {comps[88]['code']} {comps[88]['err_meaning']}",
        note="cross-section")
    for k in (84, 92, 97):
        C.q(B, "large_doc", f"{comps[k]['code']}의 정기 점검 주기는?", [(L, a[k]["hours"])], f"{comps[k]['hours']:,}시간",
            note=f"{k // 10 + 1}장 (문서 후반부)")
    C.q(B, "aggregation", "방폭 인증(Ex) 대상으로 분류된 부품을 모두 나열해 줘.", [(L, a[i]["ex"]) for i in ex_idx],
        ", ".join(comps[i]["code"] for i in ex_idx))
    ch3 = [comps[k] for k in range(20, 30) if comps[k]["rating"] == "IP67"]
    C.q(B, "aggregation", "3장 전원부에서 보호 등급이 IP67인 부품은 몇 개이고 무엇인가?",
        [(L, anchors_of(x)["hours"] + " 보호 등급은 IP67이다.") for x in ch3], f"{len(ch3)}개: " + ", ".join(x["code"] for x in ch3))
    for k in (7, 46, 79):
        x = comps[k]
        C.q(B, "paraphrase", f"플랫폼에서 {x['para']}의 {x['param']} 사양이 궁금합니다.", [(L, a[k]["spec"])], f"{x['value']}{x['unit']}",
            note=f"문서 표현: {x['func']} ({x['code']}); 같은 기능의 부품이 여러 개일 수 있음")
    C.q(B, "identifier", comps[64]["err"], [(L, a[64]["err"])], f"{comps[64]['code']} {comps[64]['err_meaning']}")
    C.q(B, "identifier", f"{comps[95]['code']} 사양", [(L, a[95]["spec"])], f"{comps[95]['value']}{comps[95]['unit']}")
    C.q(B, "missing", "사양서에 적힌 무선 충전 효율은 몇 퍼센트인가?", [], None, note="무선 충전 효율은 없다")
    C.q(B, "missing", "사양서 v4의 승인자는 누구인가?", [], None, note="승인자 정보는 없다")
    C.q(B, "stale", f"{c['code']}의 {c['param']}은?", [(L, a[33]["spec"])], f"{c['value']}{c['unit']}", note=f"rev1은 {c['value'] + 7}")
    C.q(B, "invalid_reference", "기술사양서 14장 '수중 운용'의 핵심 요구사항을 정리해 줘.", [], None, agent_only=True, note="14장은 없다 (10장까지)")


def build_multi(C: Corpus, rng, used):
    B = "MULTI_FILE"
    sites = [("창원", "주간 2교대", False), ("평택", "24시간 3교대", True), ("이천", "주간 2교대", False),
             ("김해", "24시간 3교대", True), ("오송", "주간 1교대", False), ("광주", "24시간 3교대", True)]
    info = {}
    for name, shift, night in sites:
        robots, chargers = rng.randint(18, 64), rng.randint(4, 16)
        gate = rng.choice(["사원증 태그 후 안전 교육 이수 여부를 확인한다", "방문 예약 번호와 신분증을 함께 확인한다",
                           "보안요원이 동행하여 출입 기록을 수기로 남긴다"])
        err = f"SITE-{rng.randint(10, 99)}"
        while err in used:
            err = f"SITE-{rng.randint(10, 99)}"
        used.add(err)
        info[name] = dict(robots=robots, chargers=chargers, shift=shift, night=night, gate=gate, err=err,
                          temp=rng.randint(2, 12))
        i = info[name]
        parts = [f"# {name} 물류센터 현장 운영 가이드", "## 1. 센터 개요",
                 f"{name} 센터는 {shift}로 운영되며 AMR {robots}대와 충전 스테이션 {chargers}기를 보유한다. " + filler(rng, 4),
                 "## 2. 출입 절차", f"{name} 센터 출입 시에는 {gate}. " + filler(rng, 4),
                 "## 3. 현장 오류 코드", f"{name} 센터 전용 오류 코드 {err}는 바닥 마커 인식 실패를 뜻한다. " + filler(rng, 3)]
        for s in range(4, 14):
            parts.append(f"## {s}. {rng.choice(SUBSYS)} 운영\n\n" + filler(rng, 8) + "\n\n" + filler(rng, 8))
        parts.append("## 14. 동절기 운영\n\n" + filler(rng, 6) + f" {name} 센터는 실내 온도가 {i['temp']}°C 아래로 내려가면 배터리 예열 모드를 켠다. " + filler(rng, 6))
        txt = "\n\n".join(pad_to_pages(rng, parts, 18))
        rel = f"sites/{name}_현장운영가이드.md"
        C.add(B, rel, txt)
        if name == "이천":
            old = txt.replace(f"AMR {robots}대와", f"AMR {robots - 6}대와")
            C.rev1.setdefault(B, {})[rel] = old
    f = lambda n: f"sites/{n}_현장운영가이드.md"
    ov = lambda n: f"{n} 센터는 {info[n]['shift']}로 운영되며 AMR {info[n]['robots']}대와 충전 스테이션 {info[n]['chargers']}기를 보유한다."
    gt = lambda n: f"{n} 센터 출입 시에는 {info[n]['gate']}."
    C.q(B, "single_lookup", "창원 센터의 충전 스테이션은 몇 기인가?", [(f("창원"), ov("창원"))], f"{info['창원']['chargers']}기")
    C.q(B, "single_lookup", "오송 센터는 몇 교대로 운영되나?", [(f("오송"), ov("오송"))], info["오송"]["shift"])
    C.q(B, "single_lookup", "광주 센터 출입 절차는?", [(f("광주"), gt("광주"))], info["광주"]["gate"])
    C.q(B, "multi_doc", "창원 센터와 김해 센터의 출입 절차는 어떻게 다른가?", [(f("창원"), gt("창원")), (f("김해"), gt("김해"))],
        f"창원: {info['창원']['gate']} / 김해: {info['김해']['gate']}")
    C.q(B, "multi_doc", "평택과 오송 센터의 AMR 보유 대수를 비교해 줘.", [(f("평택"), ov("평택")), (f("오송"), ov("오송"))],
        f"평택 {info['평택']['robots']}대, 오송 {info['오송']['robots']}대")
    top = max(info, key=lambda n: info[n]["robots"])
    C.q(B, "cross_doc", "AMR을 가장 많이 보유한 센터는 충전 스테이션을 몇 기 가지고 있나?", [(f(n), ov(n)) for n in info],
        f"{top} {info[top]['chargers']}기")
    low = min(info, key=lambda n: info[n]["temp"])
    C.q(B, "cross_doc", "배터리 예열 모드를 켜는 기준 온도가 가장 낮은 센터는 어디인가?",
        [(f(n), f"{n} 센터는 실내 온도가 {info[n]['temp']}°C 아래로 내려가면 배터리 예열 모드를 켠다.") for n in info], low)
    C.q(B, "large_doc", "김해 센터는 실내 온도가 몇 도 아래로 내려가면 배터리 예열 모드를 켜나?",
        [(f("김해"), f"김해 센터는 실내 온도가 {info['김해']['temp']}°C 아래로 내려가면 배터리 예열 모드를 켠다.")], f"{info['김해']['temp']}°C",
        note="각 가이드의 마지막 장")
    C.q(B, "aggregation", "6개 센터가 보유한 AMR은 모두 몇 대인가?", [(f(n), ov(n)) for n in info], f"{sum(v['robots'] for v in info.values())}대")
    C.q(B, "aggregation", "24시간 운영하는 센터를 모두 알려줘.", [(f(n), ov(n)) for n in info if info[n]["night"]],
        ", ".join(n for n in info if info[n]["night"]))
    C.q(B, "paraphrase", "이천 물류 거점에 있는 자율 이동 로봇 수는?", [(f("이천"), ov("이천"))], f"{info['이천']['robots']}대",
        note="stale 대상 문서이기도 하다 (rev1은 -6)")
    C.q(B, "paraphrase", "평택 사이트에 외부 방문객이 들어가려면 무엇을 거쳐야 하나요?", [(f("평택"), gt("평택"))], info["평택"]["gate"])
    C.q(B, "paraphrase", "추운 날 광주 거점에서 전지를 미리 데우기 시작하는 온도는?",
        [(f("광주"), f"광주 센터는 실내 온도가 {info['광주']['temp']}°C 아래로 내려가면 배터리 예열 모드를 켠다.")], f"{info['광주']['temp']}°C")
    C.q(B, "identifier", f"{info['오송']['err']} 코드는 어느 센터의 무슨 오류인가?",
        [(f("오송"), f"오송 센터 전용 오류 코드 {info['오송']['err']}는 바닥 마커 인식 실패를 뜻한다.")], "오송, 바닥 마커 인식 실패")
    C.q(B, "identifier", info["창원"]["err"], [(f("창원"), f"창원 센터 전용 오류 코드 {info['창원']['err']}는 바닥 마커 인식 실패를 뜻한다.")],
        "창원, 바닥 마커 인식 실패")
    C.q(B, "missing", "광주 센터의 연간 전력 사용량은?", [], None, note="전력 사용량은 없다")
    C.q(B, "missing", "부산 센터의 AMR 보유 대수는?", [], None, note="부산 센터 문서는 없다")
    C.q(B, "stale", "이천 센터의 AMR 보유 대수는?", [(f("이천"), ov("이천"))], f"{info['이천']['robots']}대",
        note=f"rev1은 {info['이천']['robots'] - 6}대")
    C.q(B, "invalid_reference", "sites/대전_현장운영가이드.md 의 출입 절차를 알려줘.", [], None, agent_only=True, note="대전 가이드는 없다")


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def main(out: Path):
    sys.path.insert(0, "/Users/jaehyukshim/AGWS/HDAI-R36-PRE/AGPilot0005")  # AGCore fcf831e (feat/b01-s03 head)
    from app.workspace.textutil import estimate_tokens  # AGCore's own estimator
    C = Corpus(out)
    used: set = set()
    build_small(C, random.Random(SEED + 1))
    build_medium(C, random.Random(SEED + 2), used)
    build_large(C, random.Random(SEED + 3), used)
    build_multi(C, random.Random(SEED + 4), used)
    files = []
    for bucket, docs in C.docs.items():
        for rel, text in sorted(docs.items()):
            p = out / "corpus" / bucket / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            data = text.encode("utf-8")
            p.write_bytes(data)
            files.append({"bucket": bucket, "path": f"corpus/{bucket}/{rel}", "rel": rel, "sha256": sha(data),
                          "chars": len(text), "page_equivalent": round(len(text) / PAGE_CHARS, 1),
                          "est_tokens": estimate_tokens(text), "has_rev1": rel in C.rev1.get(bucket, {})})
        for rel, text in sorted(C.rev1.get(bucket, {}).items()):
            p = out / "corpus" / "_rev1" / bucket / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(text.encode("utf-8"))
            files.append({"bucket": bucket, "path": f"corpus/_rev1/{bucket}/{rel}", "rel": rel, "sha256": sha(text.encode()),
                          "chars": len(text), "revision": 1})
    qpath = out / "gold" / "questions.jsonl"
    qpath.parent.mkdir(parents=True, exist_ok=True)
    qbytes = "".join(json.dumps(q, ensure_ascii=False, sort_keys=True) + "\n" for q in C.questions).encode("utf-8")
    qpath.write_bytes(qbytes)
    buckets = {}
    for b in C.docs:
        cur = [f for f in files if f["bucket"] == b and "revision" not in f]
        qs = [q for q in C.questions if q["bucket"] == b]
        buckets[b] = {"files": len(cur), "page_equivalent_total": round(sum(f["page_equivalent"] for f in cur), 1),
                      "page_equivalent_per_file": [f["page_equivalent"] for f in cur],
                      "est_tokens_total": sum(f["est_tokens"] for f in cur), "questions": len(qs),
                      "by_kind": {k: sum(q["kind"] == k for q in qs) for k in sorted({q["kind"] for q in qs})}}
    corpus_hash = sha("".join(f"{f['path']}:{f['sha256']}\n" for f in sorted(files, key=lambda x: x["path"])).encode())
    manifest = {"schema": "b01-s03-eval-corpus/v1", "generator": "build_corpus.py", "seed": SEED,
                "synthetic": True, "user_documents": False,
                "page_equivalent_rule": f"1 page-equivalent = {PAGE_CHARS} Unicode characters of the Markdown file",
                "token_estimator": "AGCore app/workspace/textutil.estimate_tokens (Hangul/1.5 + other/3.5)",
                "corpus_sha256": corpus_hash, "query_set_sha256": sha(qbytes), "questions": len(C.questions),
                "buckets": buckets, "files": files,
                "supplementary_619p_5199p": "not provided; no supplementary group in U3.0"}
    (out / "gold" / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: manifest[k] for k in ("corpus_sha256", "query_set_sha256", "questions", "buckets")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main(Path(sys.argv[1]))
