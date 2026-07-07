from __future__ import annotations

from datetime import date

from openai import OpenAI

from .config import Config
from .history import format_previous_urls


def build_prompt(config: Config, report_date: date, previous_urls: set[str]) -> str:
    previous_url_text = format_previous_urls(previous_urls)
    return f"""
다음 조건에 맞는 산업용 부동산 매물 리포트를 한국어로 작성하세요.

목표:
- 매일 오전 발송되는 실무용 후보 매물 리포트입니다.
- 새 매물이 없더라도 반드시 "오늘 확인된 신규 적합 매물 없음" 형태로 보고하세요.
- 허위 매물, 확인되지 않은 수치, 추정 연락처를 만들지 마세요.
- 조건을 완전히 충족하지 못하지만 검토 가치가 있는 후보는 "확인 필요"로 분리하세요.

검색일: {report_date.isoformat()} (Asia/Seoul)

검색 조건:
{config.search_brief}

필수 검색/확인 소스:
- 네이버부동산
- 당근부동산
- 온비드 또는 법원경매 등 경공매 관련 공식/준공식 출처
- 현지 중개업소·매물 상세 페이지

매물 유형:
1. 토지/임야를 매입해 창고·공장 용도로 건축허가 후 신축하는 방법
2. 기존 공장 또는 창고 매입
3. 공장·창고·토지 경매/공매

중복 판정 참고:
아래 URL은 최근 리포트에서 이미 발송된 이력이 있는 URL입니다. 같은 URL이면 "기존", 새로운 URL이면 "신규"로 표시하세요.
{previous_url_text}

출력 형식:
1. 제목 한 줄
2. 요약: 신규 후보 수, 기존 재확인 후보 수, 확인 필요 후보 수, 제외 후보 수
3. 우선검토 후보 표
   - 신규/기존
   - 지역
   - 유형
   - 가격
   - 토지면적
   - 건물/바닥면적
   - 층고
   - 화물차 진입
   - 용도지역/허가상태
   - 적합성 판단
   - 링크
   - 연락처가 공개된 경우 연락처
4. 확인 필요 후보
5. 제외 후보와 제외 사유
6. 오늘의 연락 우선순위
7. 소스/접근 제한 메모

판단 기준:
- 금액은 30억 이하가 원칙입니다.
- 토지는 대지 또는 부지 500평 이상을 우선합니다.
- 기존 건물은 건물 바닥면적 150평 이상, 층고 7m 이상, 대형 화물차 진입 가능 여부를 중점 확인합니다.
- 네이버부동산/당근부동산 접근 제한, 동적 페이지 제한, 로그인 필요, 상세 수치 미표기 등은 숨기지 말고 명시하세요.
- 모든 후보에는 클릭 가능한 출처 URL을 포함하세요.
""".strip()


def generate_report(config: Config, report_date: date, previous_urls: set[str]) -> str:
    client = OpenAI(api_key=config.openai_api_key)
    response = client.responses.create(
        model=config.openai_model,
        reasoning={"effort": config.reasoning_effort},
        tools=[
            {
                "type": "web_search",
                "search_context_size": "high",
                "external_web_access": True,
            }
        ],
        tool_choice="required",
        include=["web_search_call.action.sources"],
        input=build_prompt(config, report_date, previous_urls),
    )
    return response.output_text.strip()
