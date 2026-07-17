from __future__ import annotations

import json
import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from string import Template
from typing import Any


ACCOUNT_ID = re.compile(r"^[a-z0-9][a-z0-9-]{1,62}$")
CONFIG_FILES = (
    "profile.yaml",
    "sources.yaml",
    "ranking.yaml",
    "content-types.yaml",
    "visual-style.yaml",
    "style-guide.md",
    "quality-rules.md",
)
PROFILE_FIELDS = (
    "account_id",
    "name",
    "domain",
    "target_audience",
    "positioning",
    "content_pillars",
    "forbidden_content",
    "keywords",
    "writing_style",
    "title_style",
    "daily_output_count",
    "recommended_publish_times",
)


def _read_json_yaml(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"{path}: 必须是 JSON 兼容 YAML：{exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{path}: 顶层必须是对象")
    return value


@dataclass(frozen=True)
class AccountContext:
    account_id: str
    root: Path
    profile: dict[str, Any]
    sources: dict[str, Any]
    ranking: dict[str, Any]
    content_types: dict[str, Any]
    visual_style: dict[str, Any]
    style_guide: str
    quality_rules: str
    prompts: dict[str, str]

    @classmethod
    def load(cls, account_id: str, project_root: Path = Path(".")) -> "AccountContext":
        errors = validate_account(account_id, project_root)
        if errors:
            raise ValueError("账号配置无效：\n- " + "\n- ".join(errors))
        root = project_root / "accounts" / account_id
        prompts = {
            path.stem: path.read_text(encoding="utf-8")
            for path in sorted((root / "prompts").glob("*.md"))
        }
        return cls(
            account_id=account_id,
            root=root,
            profile=_read_json_yaml(root / "profile.yaml"),
            sources=_read_json_yaml(root / "sources.yaml"),
            ranking=_read_json_yaml(root / "ranking.yaml"),
            content_types=_read_json_yaml(root / "content-types.yaml"),
            visual_style=_read_json_yaml(root / "visual-style.yaml"),
            style_guide=(root / "style-guide.md").read_text(encoding="utf-8"),
            quality_rules=(root / "quality-rules.md").read_text(encoding="utf-8"),
            prompts=prompts,
        )

    @property
    def data_dir(self) -> Path:
        return Path("data") / self.account_id

    @property
    def daily_output_count(self) -> int:
        return int(self.profile["daily_output_count"])

    def prompt(self, *, topic: str, source: str) -> str:
        variables = {
            "account_id": self.account_id,
            "account_name": str(self.profile["name"]),
            "domain": str(self.profile["domain"]),
            "target_audience": str(self.profile["target_audience"]),
            "positioning": str(self.profile["positioning"]),
            "topic": topic,
            "source": source,
            "style_guide": self.style_guide,
            "quality_rules": self.quality_rules,
        }
        layers = ["common", "task", "account", "output"]
        return "\n\n".join(Template(self.prompts[name]).safe_substitute(variables) for name in layers)


def validate_account(account_id: str, project_root: Path = Path(".")) -> list[str]:
    if not ACCOUNT_ID.fullmatch(account_id):
        return ["account_id 只能包含小写字母、数字和连字符，长度 2–63"]
    root = project_root / "accounts" / account_id
    if not root.is_dir():
        return [f"账号目录不存在：{root}"]
    errors = [f"缺少文件：{name}" for name in CONFIG_FILES if not (root / name).is_file()]
    prompt_dir = root / "prompts"
    required_prompts = ("common.md", "task.md", "account.md", "output.md")
    errors.extend(f"缺少 Prompt：prompts/{name}" for name in required_prompts if not (prompt_dir / name).is_file())
    if errors:
        return errors
    try:
        profile = _read_json_yaml(root / "profile.yaml")
        sources = _read_json_yaml(root / "sources.yaml")
        ranking = _read_json_yaml(root / "ranking.yaml")
        content_types = _read_json_yaml(root / "content-types.yaml")
        visual = _read_json_yaml(root / "visual-style.yaml")
    except ValueError as exc:
        return [str(exc)]
    errors.extend(f"profile.yaml 缺少字段：{field}" for field in PROFILE_FIELDS if field not in profile)
    if profile.get("account_id") != account_id:
        errors.append("profile.yaml 的 account_id 与目录名不一致")
    if not isinstance(profile.get("daily_output_count"), int) or not 1 <= profile.get("daily_output_count", 0) <= 3:
        errors.append("daily_output_count 必须是 1–3 的整数")
    source_items = sources.get("sources")
    if not isinstance(source_items, list):
        errors.append("sources.yaml 的 sources 必须是列表")
    else:
        for index, source in enumerate(source_items, 1):
            if not isinstance(source, dict) or not {"name", "url", "type", "trust", "enabled"} <= source.keys():
                errors.append(f"sources.yaml 第 {index} 个来源字段不完整")
    weights = ranking.get("weights")
    rules = ranking.get("rules")
    if not isinstance(weights, dict) or not weights or any(not isinstance(value, (int, float)) or value < 0 for value in weights.values()):
        errors.append("ranking.yaml 的 weights 必须是非负数字对象")
    elif abs(sum(weights.values()) - 1) > 0.001:
        errors.append("ranking.yaml 的 weights 权重之和必须为 1")
    if not isinstance(rules, dict) or not {"minimum_credibility", "maximum_age_hours", "reject_if_no_primary_source", "reject_keywords", "required_keywords"} <= rules.keys():
        errors.append("ranking.yaml 的 rules 字段不完整")
    if not isinstance(content_types.get("content_types"), list) or not content_types["content_types"]:
        errors.append("content-types.yaml 至少配置一种内容类型")
    if not {"theme_id", "canvas", "colors", "fonts", "logo", "footer", "cover_layout"} <= visual.keys():
        errors.append("visual-style.yaml 字段不完整")
    return errors


def list_accounts(project_root: Path = Path(".")) -> list[str]:
    root = project_root / "accounts"
    return sorted(path.name for path in root.iterdir() if path.is_dir()) if root.is_dir() else []


def init_account(account_id: str, project_root: Path = Path(".")) -> Path:
    if not ACCOUNT_ID.fullmatch(account_id):
        raise ValueError("account_id 只能包含小写字母、数字和连字符，长度 2–63")
    source = project_root / "accounts" / "_template"
    target = project_root / "accounts" / account_id
    if target.exists():
        raise FileExistsError(f"账号已存在：{target}")
    shutil.copytree(source, target)
    profile_path = target / "profile.yaml"
    profile = _read_json_yaml(profile_path)
    profile["account_id"] = account_id
    profile["name"] = account_id
    profile_path.write_text(json.dumps(profile, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (project_root / "data" / account_id).mkdir(parents=True, exist_ok=True)
    return target


def clone_account(source_id: str, target_id: str, project_root: Path = Path(".")) -> Path:
    source = AccountContext.load(source_id, project_root).root
    if not ACCOUNT_ID.fullmatch(target_id):
        raise ValueError("account_id 只能包含小写字母、数字和连字符，长度 2–63")
    target = project_root / "accounts" / target_id
    if target.exists():
        raise FileExistsError(f"账号已存在：{target}")
    shutil.copytree(source, target)
    profile_path = target / "profile.yaml"
    profile = _read_json_yaml(profile_path)
    profile["account_id"] = target_id
    profile["name"] = target_id
    profile_path.write_text(json.dumps(profile, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (project_root / "data" / target_id).mkdir(parents=True, exist_ok=True)
    return target
