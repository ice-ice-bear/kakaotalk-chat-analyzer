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
- Xcode (full installation, not just Command Line Tools)
- [kakaocli](https://github.com/silver-flight-group/kakaocli) 설치 및 인증 완료
- KakaoTalk Mac 앱 로그인 상태
- 시스템 설정 → 개인정보 보호 및 보안 → **전체 디스크 접근 권한** (터미널 앱에 부여)

## Setup

### 1. kakaocli 설치

```bash
brew install silver-flight-group/tap/kakaocli
```

> Xcode가 필요합니다. Command Line Tools만으로는 빌드 불가.
> 설치 후 `sudo xcode-select -s /Applications/Xcode.app/Contents/Developer` 및
> `sudo xcodebuild -license accept` 실행 필요.

### 2. KAKAOCLI_KEY 설정

kakaocli는 KakaoTalk의 SQLCipher 암호화 DB를 복호화하기 위해 **User ID 기반 키**가 필요합니다.

#### 자동 인증 시도

```bash
kakaocli auth
```

성공하면 바로 사용 가능합니다. 실패 시 아래 수동 과정을 따릅니다.

#### User ID 찾기 (자동 인증 실패 시)

kakaocli v0.6.0 기준, SHA-512 brute-force 타임아웃(10초)으로 인해 User ID가 ~22M 이상이면 자동 감지에 실패합니다 ([관련 이슈](https://github.com/silver-flight-group/kakaocli/issues/4)).

Python으로 직접 brute-force하여 User ID를 찾을 수 있습니다:

```bash
# 1) 계정 해시 확인
kakaocli status
# 출력에서 "Account hash: <128자리 hex>" 값을 복사

# 2) Python brute-force (수 분 소요)
python3 -c "
import hashlib, time
target = '<여기에 128자리 account hash 붙여넣기>'
target_bytes = bytes.fromhex(target)
start = time.time()
for i in range(500_000_000):
    if hashlib.sha512(str(i).encode()).digest() == target_bytes:
        print(f'User ID: {i} ({time.time()-start:.0f}s)')
        break
    if i % 10_000_000 == 0 and i > 0:
        print(f'  {i/1_000_000:.0f}M checked...')
"
```

#### 키 생성 및 환경변수 등록

User ID를 찾았으면 키를 확인합니다:

```bash
kakaocli auth --user-id <USER_ID> --verbose
# 출력의 "Secure key: ..." 값이 DB 복호화 키
```

> `--verbose` 출력의 키가 잘릴 수 있습니다. 전체 키는 아래 Python으로 직접 생성할 수 있습니다:

```python
import hashlib, base64

uuid = "<ioreg에서 확인한 IOPlatformUUID>"  # kakaocli status 출력의 Device UUID
user_id = <숫자 User ID>

# hashedDeviceUUID
data = uuid.encode()
hashed = base64.b64encode(hashlib.sha1(data).digest() + hashlib.sha256(data).digest()).decode()

# secureKey
parts = ["A", hashed, "|", "F", uuid[:5], "H", str(user_id), "|", uuid[7:]]
hawawa = "F".join(parts)
salt = uuid[int(len(uuid) * 0.3):]
dk = hashlib.pbkdf2_hmac("sha256", hawawa[::-1].encode(), salt.encode(), 100000, dklen=128)
print(dk.hex())
```

생성된 키를 `~/.zshrc`에 등록합니다:

```bash
# ~/.zshrc
export KAKAOCLI_KEY="<생성된 키>"
```

#### 동작 확인

```bash
source ~/.zshrc
kakaocli chats --key "$KAKAOCLI_KEY"
```

채팅방 목록이 출력되면 설정 완료입니다.

### 3. 프로젝트 의존성 설치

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
