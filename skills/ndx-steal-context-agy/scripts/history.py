"""Read visible messages from Antigravity CLI transcript logs."""
import argparse
from collections import deque
import json
from pathlib import Path
import re
import sys
from datetime import datetime, timezone


def catalog(root):
    for folder in root.iterdir():
        if not re.fullmatch(r'[0-9a-fA-F-]{36}', folder.name):
            continue
        logs = folder / '.system_generated' / 'logs'
        for name in ('transcript_full.jsonl', 'transcript.jsonl'):
            path = logs / name
            if path.is_file() and root in path.resolve().parents and path.stat().st_size:
                yield path.stat().st_mtime, folder.name, path
                break


def messages(path):
    roles = {'USER_INPUT': 'user', 'PLANNER_RESPONSE': 'assistant'}
    with path.open('rb') as stream:
        for number, line in enumerate(stream, 1):
            try:
                event = json.loads(line)
            except (ValueError, UnicodeError):
                print(f'Skipped malformed line {number}', file=sys.stderr)
                continue
            if not isinstance(event, dict):
                continue
            role = roles.get(event.get('type'))
            body = event.get('content')
            if not role or not isinstance(body, str):
                continue
            if role == 'user':
                body = body.partition('<ADDITIONAL_METADATA>')[0]
                if '<USER_REQUEST>' in body:
                    body = body.partition('<USER_REQUEST>')[2].partition('</USER_REQUEST>')[0]
            if body.strip():
                yield dict(step=event.get('step_index'), time=event.get('created_at'),
                           role=role, text=body.strip())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--brain', type=Path,
                        default=Path.home() / '.gemini/antigravity-cli/brain')
    commands = parser.add_subparsers(required=True, dest='command')
    listing = commands.add_parser('list')
    listing.add_argument('--limit', type=int, default=20)
    listing.add_argument('--preview', action='store_true', help='Show first user text')
    read = commands.add_parser('read')
    read.add_argument('id', help='Full ID or unique prefix')
    read.add_argument('--tail', type=int, help='Only the last N messages')
    read.add_argument('--from-step', type=int, default=0)
    read.add_argument('--through-step', type=int)
    args = parser.parse_args()
    count = args.limit if args.command == 'list' else args.tail
    if count is not None and count < 1:
        parser.error('Counts must be positive')
    entries = sorted(catalog(args.brain.expanduser().resolve()), reverse=True)
    if not entries:
        parser.error('No local JSONL transcripts found. Check --brain.')
    if args.command == 'list':
        for stamp, uid, path in entries[:args.limit]:
            item = dict(id=uid, modified=datetime.fromtimestamp(stamp, timezone.utc).isoformat())
            if args.preview:
                first = next((m['text'] for m in messages(path) if m['role'] == 'user'), '')
                item['preview'] = ' '.join(first.split())[:120]
            print(json.dumps(item, ensure_ascii=False))
        return
    matches = [p for _, uid, p in entries if uid.lower().startswith(args.id.lower())]
    if not args.id or len(matches) != 1:
        parser.error(f'{len(matches)} matches. Supply a unique ID from list.')
    path = matches[0]
    if path.name == 'transcript.jsonl':
        print('Using potentially truncated transcript.jsonl', file=sys.stderr)
    rows = (m for m in messages(path) if isinstance(m['step'], int)
            and m['step'] >= args.from_step
            and (args.through_step is None or m['step'] <= args.through_step))
    count = 0
    for message in deque(rows, maxlen=args.tail) if args.tail else rows:
        print(json.dumps(message, ensure_ascii=False))
        count += 1
    if not count:
        parser.error('No visible messages in this range or unsupported transcript format.')


if __name__ == '__main__':
    try:
        main()
    except BrokenPipeError:
        pass
    except OSError as error:
        sys.exit(str(error))
