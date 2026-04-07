"""CLI for kakaotalk-chat-analyzer."""

from __future__ import annotations

import argparse
import json
import sys

from kakao_chat_analyzer.extractor import extract_from_chat, list_chats


def cmd_chats(args):
    """List open chat rooms."""
    chats = list_chats(min_members=args.min_members)
    for c in chats:
        name = c.get("display_name", "(unknown)")
        members = c.get("member_count", 0)
        chat_id = c["id"]
        print(f"[{chat_id}] {name} ({members} members)")


def cmd_extract(args):
    """Extract URLs and messages from a chat."""
    result = extract_from_chat(args.chat_id, since=args.since, limit=args.limit)

    if args.json:
        json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
        print()
    else:
        print(f"Chat {result['chat_id']}: {result['total_messages']} messages, {result['total_urls']} URLs")
        print()
        for u in result["urls"]:
            print(f"  [{u['shared_at']}] {u['url']}")
            print(f"    domain: {u['domain']}, shared {u['share_count']}x")
            if u["context"]:
                print(f"    context: {u['context'][0][:100]}...")
            print()


def main():
    parser = argparse.ArgumentParser(description="KakaoTalk Open Chat -> Blog Material")
    sub = parser.add_subparsers(dest="command")

    p_chats = sub.add_parser("chats", help="List open chat rooms")
    p_chats.add_argument("--min-members", type=int, default=50, help="Minimum member count")

    p_extract = sub.add_parser("extract", help="Extract URLs and messages from a chat")
    p_extract.add_argument("chat_id", type=int, help="Chat room ID")
    p_extract.add_argument("--since", default="24h", help="Time range (e.g. 24h, 7d)")
    p_extract.add_argument("--limit", type=int, default=500, help="Max messages")
    p_extract.add_argument("--json", action="store_true", help="Output as JSON")

    args = parser.parse_args()
    if args.command == "chats":
        cmd_chats(args)
    elif args.command == "extract":
        cmd_extract(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
