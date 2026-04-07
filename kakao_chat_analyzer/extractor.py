"""Extract messages and URLs from KakaoTalk open chats via kakaocli."""

from __future__ import annotations

import json
import os
import re
import subprocess
from dataclasses import dataclass, field
from urllib.parse import urlparse


@dataclass
class ChatMessage:
    id: int
    chat_id: int
    text: str
    timestamp: str
    sender_id: int | None = None
    sender: str | None = None
    msg_type: str = "text"


@dataclass
class ExtractedUrl:
    url: str
    domain: str
    shared_by: int | None
    shared_at: str
    context: list[str] = field(default_factory=list)
    share_count: int = 1


URL_PATTERN = re.compile(r"https?://[^\s\"',\(\)\[\]<>]+")

# Domains to skip (internal kakao links, etc.)
SKIP_DOMAINS = {"open.kakao.com", "kko.to"}


def get_key() -> str:
    """Get kakaocli key from environment."""
    key = os.environ.get("KAKAOCLI_KEY")
    if not key:
        raise RuntimeError("KAKAOCLI_KEY environment variable not set")
    return key


def run_kakaocli(*args: str) -> str:
    """Run a kakaocli command and return stdout."""
    cmd = ["kakaocli", *args, "--key", get_key(), "--json"]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return result.stdout


def list_chats(min_members: int = 50) -> list[dict]:
    """List chats, optionally filtering by member count for open chats."""
    raw = json.loads(run_kakaocli("chats"))
    if min_members:
        raw = [c for c in raw if c.get("member_count", 0) >= min_members]
    return raw


def fetch_messages(chat_id: int, since: str = "24h", limit: int = 500) -> list[ChatMessage]:
    """Fetch messages from a chat room."""
    raw = json.loads(run_kakaocli("messages", "--chat-id", str(chat_id), "--since", since, "--limit", str(limit)))
    return [
        ChatMessage(
            id=m["id"],
            chat_id=m["chat_id"],
            text=m.get("text", ""),
            timestamp=m["timestamp"],
            sender_id=m.get("sender_id"),
            sender=m.get("sender"),
            msg_type=m.get("type", "text"),
        )
        for m in raw
        if m.get("type") == "text"
    ]


def extract_urls(messages: list[ChatMessage], context_lines: int = 3) -> list[ExtractedUrl]:
    """Extract unique URLs from messages with surrounding context."""
    url_map: dict[str, ExtractedUrl] = {}

    for i, msg in enumerate(messages):
        found = URL_PATTERN.findall(msg.text)
        if not found:
            continue

        start = max(0, i - context_lines)
        end = min(len(messages), i + context_lines + 1)
        context = [
            f"[{messages[j].sender or messages[j].sender_id}] {messages[j].text[:200]}"
            for j in range(start, end)
        ]

        for raw_url in found:
            url = raw_url.rstrip(".,;:!?)")
            domain = urlparse(url).netloc

            if domain in SKIP_DOMAINS:
                continue

            if url in url_map:
                url_map[url].share_count += 1
            else:
                url_map[url] = ExtractedUrl(
                    url=url,
                    domain=domain,
                    shared_by=msg.sender_id,
                    shared_at=msg.timestamp,
                    context=context,
                )

    return list(url_map.values())


def extract_from_chat(chat_id: int, since: str = "24h", limit: int = 500) -> dict:
    """Full extraction pipeline: messages -> URLs + summary data."""
    messages = fetch_messages(chat_id, since=since, limit=limit)
    urls = extract_urls(messages)

    return {
        "chat_id": chat_id,
        "since": since,
        "total_messages": len(messages),
        "total_urls": len(urls),
        "urls": [
            {
                "url": u.url,
                "domain": u.domain,
                "shared_at": u.shared_at,
                "context": u.context,
                "share_count": u.share_count,
            }
            for u in urls
        ],
        "messages_sample": [
            {"text": m.text, "timestamp": m.timestamp}
            for m in messages[:100]
        ],
    }
