# kakaotalk-chat-analyzer

KakaoTalk 오픈 채팅방의 메시지와 공유 링크를 추출하여 블로그 포스트 소재로 활용하는 CLI 도구.

[kakaocli](https://github.com/silver-flight-group/kakaocli)를 통해 KakaoTalk Mac 클라이언트의 로컬 DB에서 데이터를 읽습니다.

## Architecture

```
KakaoTalk Mac DB (SQLCipher)
        │
        ▼
   kakaocli (CLI)          ← DB 복호화 & 메시지 조회
        │
        ▼
kakao_chat_analyzer         ← 메시지 파싱, URL 추출, 컨텍스트 수집
   ├── extractor.py         ← 핵심 추출 로직
   └── cli.py               ← CLI 인터페이스
        │
        ▼
   JSON output              ← log-blog 등 하위 파이프라인 연동용
```

## Prerequisites

- macOS
- [kakaocli](https://github.com/silver-flight-group/kakaocli) 설치 및 인증 완료
- `KAKAOCLI_KEY` 환경변수 설정

## Setup

```bash
uv sync
```

## Usage

### 오픈 채팅방 목록 조회

```bash
uv run kakao-chat chats
uv run kakao-chat chats --min-members 100
```

### 메시지 및 URL 추출

```bash
# 최근 24시간
uv run kakao-chat extract <chat_id>

# 최근 7일, JSON 출력
uv run kakao-chat extract <chat_id> --since 7d --limit 2000 --json

# 예시
uv run kakao-chat extract 18472992720722154 --since 7d --json
```

### 출력 예시

```
Chat 18472992720722154: 1846 messages, 28 URLs

  [2026-04-07T07:31:48Z] https://youtu.be/DgX6PKcWKMU
    domain: youtu.be, shared 1x
    context: [6610602843444558784] 네 맞아요 스택오버플로우 기반이니까...
```

## Roadmap

- [ ] URL 콘텐츠 fetch (httpx + Playwright)
- [ ] 대화 흐름 요약 (Claude API)
- [ ] log-blog 플러그인 연동
- [ ] 톡방 이름 자동 수집 (`kakaocli harvest`)
