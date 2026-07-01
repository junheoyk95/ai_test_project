"""펀드 추천 근거에 인용할 실제 뉴스 헤드라인 조회.

Google News RSS(키 불필요)에서 검색해 실제 기사 제목·매체·링크를 가져온다.
네트워크 실패 시에는 가짜 기사를 만들어내지 않고 빈 리스트를 반환한다 — 상담
근거에 존재하지 않는 출처를 인용하면 안 되기 때문이다.
"""

import logging
import xml.etree.ElementTree as ET
from urllib.parse import quote

import httpx

logger = logging.getLogger(__name__)

FUND_TYPE_QUERY_HINT: dict[str, str] = {
    "주식형": "글로벌 증시",
    "혼합형": "자산배분 시장",
    "채권형": "채권 금리",
    "머니마켓": "단기금리 시장",
}


async def fetch_fund_news(fund_name: str, fund_type: str = "", max_items: int = 2) -> list[dict]:
    """펀드명 관련 최근 뉴스 헤드라인을 최대 max_items개 반환. 실패 시 []."""
    hint = FUND_TYPE_QUERY_HINT.get(fund_type, "펀드 시장")
    query = quote(f"{fund_name} {hint}")
    url = f"https://news.google.com/rss/search?q={query}&hl=ko&gl=KR&ceid=KR:ko"
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            root = ET.fromstring(resp.text)
            items = []
            for item in root.findall(".//item")[:max_items]:
                title = (item.findtext("title") or "").strip()
                link = (item.findtext("link") or "").strip()
                pub_date = (item.findtext("pubDate") or "").strip()
                source_el = item.find("source")
                source = source_el.text.strip() if source_el is not None and source_el.text else ""
                if title and link:
                    items.append(
                        {"title": title, "url": link, "source": source, "published": pub_date}
                    )
            return items
    except Exception as e:
        logger.warning("News fetch failed for %s: %s", fund_name, e)
        return []
