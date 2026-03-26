"""AI-powered script generation for YouTube Shorts."""

import httpx
import json
from config.settings import settings


STYLE_PROMPTS = {
    "informative": "정보 전달 위주로 핵심 내용을 명확하게",
    "funny": "유머러스하고 재미있는 톤으로, 반전 요소 포함",
    "educational": "교육적이고 쉽게 이해할 수 있도록 설명",
    "dramatic": "드라마틱하고 감성적인 스토리텔링 방식으로",
}

# Built-in templates for offline script generation (no API key needed)
SCRIPT_TEMPLATES = {
    "informative": [
        "알고 계셨나요?\n\n{topic}에 대해\n놀라운 사실을 알려드릴게요.\n\n첫째, 많은 사람들이 모르는 사실이 있습니다.\n\n{topic}은(는) 우리 일상에\n큰 영향을 미치고 있어요.\n\n둘째, 전문가들에 따르면\n이 분야는 계속 발전하고 있습니다.\n\n마지막으로,\n이 정보가 도움이 되셨다면\n좋아요와 구독 부탁드려요!",
        "오늘의 주제는 {topic}입니다.\n\n핵심만 빠르게 정리해드릴게요.\n\n1번, {topic}의 기본 개념을\n쉽게 설명드리면\n누구나 알아야 할 상식입니다.\n\n2번, 실생활에서 활용하는 방법!\n생각보다 간단합니다.\n\n3번, 전문가들이 추천하는 팁!\n이것만 알면 충분해요.\n\n더 알고 싶다면\n팔로우 해주세요!",
    ],
    "funny": [
        "{topic} 이야기를 해볼까요?\n\n여러분 이거 실화입니다.\n\n{topic}을(를) 처음 접했을 때\n저도 믿기 어려웠어요.\n\n근데 알고 보니까\n완전 반전이었습니다!\n\n여러분도 한번\n경험해 보세요.\n\n후회 안 하실 겁니다.\n아마도요... ㅋㅋ\n\n공감되시면 좋아요!",
    ],
    "educational": [
        "오늘 배워볼 것은\n{topic}입니다!\n\n차근차근 알아볼게요.\n\n먼저, 기본 개념부터!\n{topic}이란\n쉽게 말해서\n우리 생활과 밀접한 것이에요.\n\n핵심 포인트를 정리하면\n이 세 가지가 중요합니다.\n\n하나, 기초를 탄탄히!\n둘, 꾸준한 관심!\n셋, 실천이 중요!\n\n오늘도 한 가지 배웠네요!\n구독하고 매일 배워요!",
    ],
    "dramatic": [
        "이것은 {topic}에 대한\n이야기입니다.\n\n아무도 예상하지 못했던\n놀라운 일이 벌어졌습니다.\n\n{topic}이(가)\n모든 것을 바꿔놓았죠.\n\n그 순간,\n세상은 달라졌습니다.\n\n지금부터 그 이야기를\n들려드리겠습니다.\n\n끝까지 보시면\n소름 돋을 겁니다.\n\n구독과 좋아요는 필수!",
    ],
}


async def generate_script_with_api(topic: str, style: str, duration: int, language: str) -> dict:
    """Generate script using Claude API if available."""
    if not settings.ANTHROPIC_API_KEY:
        return generate_script_offline(topic, style, duration)

    style_desc = STYLE_PROMPTS.get(style, STYLE_PROMPTS["informative"])
    words_estimate = duration * 3  # ~3 words per second for Korean

    prompt = f"""유튜브 쇼츠용 스크립트를 작성해주세요.

주제: {topic}
스타일: {style_desc}
목표 길이: 약 {duration}초 (약 {words_estimate}자)
언어: {'한국어' if language == 'ko' else language}

요구사항:
1. 쇼츠에 맞게 짧고 임팩트 있게 작성
2. 첫 3초 안에 시청자의 관심을 끌 수 있는 훅(hook)으로 시작
3. 중간에 반전이나 핵심 정보 전달
4. 마지막에 행동 유도(CTA) 포함
5. 자막으로 표시하기 좋게 짧은 문장으로 구성
6. 줄바꿈으로 자막 단위를 구분

스크립트만 출력해주세요 (제목이나 설명 없이 내용만):"""

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": settings.ANTHROPIC_API_KEY,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json={
                    "model": "claude-sonnet-4-20250514",
                    "max_tokens": 1024,
                    "messages": [{"role": "user", "content": prompt}],
                },
            )
            response.raise_for_status()
            data = response.json()
            script = data["content"][0]["text"].strip()
            estimated_duration = len(script.replace("\n", "").replace(" ", "")) // 3
            return {"script": script, "estimated_duration": min(estimated_duration, 60)}
    except Exception:
        return generate_script_offline(topic, style, duration)


def generate_script_offline(topic: str, style: str, duration: int) -> dict:
    """Generate script using built-in templates (no API key needed)."""
    import random

    templates = SCRIPT_TEMPLATES.get(style, SCRIPT_TEMPLATES["informative"])
    template = random.choice(templates)
    script = template.format(topic=topic)

    estimated_duration = len(script.replace("\n", "").replace(" ", "")) // 3
    return {"script": script, "estimated_duration": min(estimated_duration, 60)}


async def generate_script_from_news(
    title: str, content: str, style: str = "informative", duration: int = 30, language: str = "ko"
) -> dict:
    """Generate a Shorts script from a news article."""
    if not settings.ANTHROPIC_API_KEY:
        return _generate_news_script_offline(title, content, style)

    style_desc = STYLE_PROMPTS.get(style, STYLE_PROMPTS["informative"])
    words_estimate = duration * 3

    # Truncate content to avoid token limits
    truncated_content = content[:3000] if len(content) > 3000 else content

    prompt = f"""다음 뉴스 기사를 바탕으로 유튜브 쇼츠 스크립트를 작성해주세요.

뉴스 제목: {title}
뉴스 내용:
{truncated_content}

스타일: {style_desc}
목표 길이: 약 {duration}초 (약 {words_estimate}자)
언어: {'한국어' if language == 'ko' else language}

요구사항:
1. 뉴스의 핵심 내용을 쇼츠에 맞게 짧고 임팩트 있게 요약
2. 첫 3초 안에 "이 뉴스 보셨나요?" 같은 훅(hook)으로 시작
3. 기사의 핵심 팩트를 2-3개 전달
4. 시청자가 더 알고 싶게 만드는 마무리
5. 자막으로 표시하기 좋게 짧은 문장으로 구성
6. 줄바꿈으로 자막 단위를 구분
7. 출처를 밝히거나 "자세한 내용은 기사를 확인하세요" 같은 문구 포함

스크립트만 출력해주세요 (제목이나 설명 없이 내용만):"""

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": settings.ANTHROPIC_API_KEY,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json={
                    "model": "claude-sonnet-4-20250514",
                    "max_tokens": 1024,
                    "messages": [{"role": "user", "content": prompt}],
                },
            )
            response.raise_for_status()
            data = response.json()
            script = data["content"][0]["text"].strip()
            estimated_duration = len(script.replace("\n", "").replace(" ", "")) // 3
            return {"script": script, "estimated_duration": min(estimated_duration, 60)}
    except Exception:
        return _generate_news_script_offline(title, content, style)


def _generate_news_script_offline(title: str, content: str, style: str = "informative") -> dict:
    """Generate a news-based Shorts script using templates (no API needed)."""
    # Extract first few meaningful sentences from content
    import re
    sentences = re.split(r"[.!?。]\s*", content)
    key_points = [s.strip() for s in sentences if len(s.strip()) > 15][:3]
    points_text = ".\n\n".join(key_points) if key_points else "자세한 내용은 기사를 확인해보세요"

    templates = [
        f"이 뉴스 보셨나요?\n\n{title}\n\n핵심만 정리해드릴게요.\n\n{points_text}.\n\n자세한 내용은\n기사를 확인해보세요!\n\n유익했다면 좋아요와 구독!",
        f"속보입니다!\n\n{title}\n\n무슨 일이 있었냐면요.\n\n{points_text}.\n\n앞으로 어떻게 될지\n주목해봐야 할 것 같습니다.\n\n팔로우하고 소식 받아보세요!",
        f"오늘의 핫뉴스!\n\n{title}\n\n알아야 할 것만\n빠르게 정리합니다.\n\n{points_text}.\n\n더 많은 뉴스가 궁금하다면\n구독 눌러주세요!",
    ]

    import random
    script = random.choice(templates)

    # Trim if too long (target ~60 sec max)
    if len(script) > 500:
        script = script[:500] + "\n\n구독과 좋아요 부탁드려요!"

    estimated_duration = len(script.replace("\n", "").replace(" ", "")) // 3
    return {"script": script, "estimated_duration": min(estimated_duration, 60)}
