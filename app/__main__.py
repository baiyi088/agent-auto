from __future__ import annotations

import argparse
import json
import tempfile
from datetime import date
from pathlib import Path

from .context import AccountContext, clone_account, init_account, list_accounts, validate_account
from .pipeline import check_output, load_events, run_daily


def _run_args(parser: argparse.ArgumentParser, *, account_required: bool) -> None:
    parser.add_argument("--account", required=account_required, default="ai-programming")
    parser.add_argument("--date", type=date.fromisoformat, default=date.today())
    parser.add_argument("--demo", action="store_true", help="使用明确标记的离线示例数据")
    parser.add_argument("--events", type=Path, help="默认读取 data/{account_id}/events.json")
    parser.add_argument("--output", type=Path, default=Path("output"))
    parser.add_argument("--dry-run", action="store_true", help="完整生成和检查，但不保留产物")


def _run_account(args: argparse.Namespace) -> Path | None:
    context = AccountContext.load(args.account)
    events_path = (None if args.command == "run-all" else args.events) or context.data_dir / "events.json"
    events = None if args.demo else load_events(context, events_path)
    if args.dry_run:
        with tempfile.TemporaryDirectory() as directory:
            result = run_daily(context, args.date, Path(directory), events)
            errors = check_output(result)
            if errors:
                raise SystemExit("dry-run failed:\n- " + "\n- ".join(errors))
            posts = json.loads((result / "manifest.json").read_text(encoding="utf-8"))["posts"]
        print(f"dry-run passed: {args.account}, {posts} posts (no files kept)")
        return None
    result = run_daily(context, args.date, args.output, events)
    print(f"generated: {result} ({args.account}, {'demo' if args.demo else 'codex'}, manual review required)")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("accounts", help="列出账号")
    for name, help_text, required in (
        ("daily", "生成每日待审核内容（兼容命令）", True),
        ("run", "运行一个账号", True),
        ("run-all", "运行全部账号", False),
    ):
        _run_args(commands.add_parser(name, help=help_text), account_required=required)
    check = commands.add_parser("check", help="检查已生成的 drafts 目录")
    check.add_argument("path", type=Path)
    validate = commands.add_parser("validate-account", help="检查账号配置")
    validate.add_argument("--account", required=True)
    initialize = commands.add_parser("init-account", help="生成完整账号配置模板")
    initialize.add_argument("--account", required=True)
    clone = commands.add_parser("clone-account", help="复制账号配置")
    clone.add_argument("--from", dest="source", required=True)
    clone.add_argument("--to", dest="target", required=True)
    args = parser.parse_args()

    try:
        if args.command == "accounts":
            for account_id in list_accounts():
                if account_id != "_template":
                    context = AccountContext.load(account_id)
                    print(f"{account_id}\t{context.profile['name']}\t{context.profile['domain']}")
        elif args.command in {"daily", "run"}:
            _run_account(args)
        elif args.command == "run-all":
            for account_id in list_accounts():
                if account_id == "_template":
                    continue
                args.account = account_id
                _run_account(args)
        elif args.command == "validate-account":
            errors = validate_account(args.account)
            if errors:
                raise SystemExit("account invalid:\n- " + "\n- ".join(errors))
            print(f"account valid: {args.account}")
        elif args.command == "init-account":
            print(f"initialized: {init_account(args.account)}")
        elif args.command == "clone-account":
            print(f"cloned: {clone_account(args.source, args.target)}")
        else:
            errors = check_output(args.path)
            if errors:
                raise SystemExit("check failed:\n- " + "\n- ".join(errors))
            print(f"check passed: {args.path}")
    except (ValueError, FileNotFoundError, FileExistsError, KeyError) as exc:
        raise SystemExit(str(exc)) from exc


if __name__ == "__main__":
    main()
