import argparse
import json
import sys
from pathlib import Path

from jsonschema import ValidationError

from .mineru_markdown import prepare_mineru_markdown
from .schema import validate_document
from .xmind import prepare_xmind


def _write_json(data: dict, output: Path, force: bool) -> Path:
    if output.exists() and not force:
        raise FileExistsError(f"输出文件已存在：{output}（如需覆盖，请加 --force）")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return output


def _default_output(input_path: Path) -> Path:
    return Path("output") / "cards" / "intermediate" / f"{input_path.stem}.json"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="日语语法卡 JSON 本地工具")
    sub = parser.add_subparsers(dest="command", required=True)
    validate = sub.add_parser("validate", help="校验最终卡片 JSON")
    validate.add_argument("input", type=Path)
    mineru = sub.add_parser("prepare-mineru", help="将 MinerU Markdown 整理为中间 JSON")
    mineru.add_argument("input", type=Path)
    mineru.add_argument("--title", required=True)
    mineru.add_argument("--type", required=True, choices=["ordinary_pdf", "scanned_pdf"])
    mineru.add_argument("--method", required=True, choices=["mineru_text", "mineru_ocr"])
    mineru.add_argument("--output", type=Path)
    mineru.add_argument("--force", action="store_true")
    xmind = sub.add_parser("prepare-xmind", help="将 XMind 整理为中间 JSON")
    xmind.add_argument("input", type=Path)
    xmind.add_argument("--output", type=Path)
    xmind.add_argument("--force", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)
    try:
        if args.command == "validate":
            data = json.loads(args.input.read_text(encoding="utf-8"))
            validate_document(data)
            print(f"校验通过：{args.input}")
            return 0
        if args.command == "prepare-mineru":
            envelope = prepare_mineru_markdown(args.input.read_text(encoding="utf-8"), {"title": args.title, "type": args.type}, args.method)
        else:
            envelope = prepare_xmind(args.input)
        output = args.output or _default_output(args.input)
        print(_write_json(envelope.to_dict(), output, args.force))
        return 0
    except (OSError, ValueError, json.JSONDecodeError, ValidationError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
