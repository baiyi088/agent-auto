from __future__ import annotations

import json
import re
import shutil
from time import perf_counter
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

from .context import AccountContext

FALSE_EXPERIENCE = (
    "我用了三天",
    "我测试发现",
    "我实际项目跑过",
    "我在项目里验证过",
    "我亲自测试",
    "我踩坑总结",
)
FIXED_HEADINGS = ("发生了什么", "为什么重要", "怎么使用", "适合谁", "限制", "我的判断")
CANVAS = (244, 239, 229)
PAPER = (255, 253, 248)
INK = (28, 31, 38)
MUTED = (91, 96, 107)
ACCENTS = ((235, 92, 62), (72, 104, 226), (35, 151, 128))


@dataclass(frozen=True)
class Event:
    product: str
    title: str
    claim: str
    action: str
    limitation: str
    source_name: str
    source_url: str
    published_at: datetime
    evidence: str
    cover_text: str
    reader_problem: str
    opinion: str
    recommendation: str
    visual: dict[str, object] | None = None
    content_kind: str = "update"
    trust: str = "official"
    demo: bool = True


@dataclass(frozen=True)
class Post:
    title: str
    cover: str
    body: str
    tags: tuple[str, ...]


class PostAssembler:
    """把 Codex 写入的结构化字段组装为发布文案。"""

    def generate(self, context: AccountContext, event: Event) -> Post:
        body = "\n\n".join(
            (
                event.reader_problem,
                event.claim,
                event.opinion,
                event.action,
                f"{event.limitation}{event.recommendation}",
            )
        )
        tags = context.content_types.get("default_tags", [event.product])
        return Post(event.title, event.cover_text, body, tuple(dict.fromkeys([event.product, *tags])))


def load_events(context: AccountContext, path: Path) -> list[Event]:
    sources = [
        *context.sources["sources"],
        *context.sources.get("reference_sources", []),
    ]
    allowed = {
        source["url"]
        for source in sources
        if source.get("enabled") and source.get("trust") == "official"
    }
    payload = json.loads(path.read_text(encoding="utf-8"))
    events: list[Event] = []
    for item in payload["events"]:
        if item["source_url"] not in allowed:
            raise ValueError(f"未配置或未启用的官方来源：{item['source_url']}")
        events.append(
            Event(
                **{
                    key: value
                    for key, value in item.items()
                    if key not in {"published_at", "trust", "demo"}
                },
                published_at=datetime.fromisoformat(item["published_at"]),
                trust="official",
                demo=False,
            )
        )
    return events


def demo_events(day: date) -> list[Event]:
    observed = datetime.combine(day, time(12), timezone(timedelta(hours=8)))
    return [
        Event(
            product="Codex",
            title="用 Codex 前，我更建议你先做这件小事",
            claim="OpenAI 的官方文档把 Codex 定位成能在代码仓库里执行任务的编程 Agent。它不只是回答一段代码是什么意思，还会读文件、改代码、跑命令。能力越完整，任务边界反而越重要。",
            action="真要开始，我会先挑一个能随时回滚的小任务。把目标、不能碰的文件和验收命令写清楚，让它先读仓库规则，再动手。做完别急着接受结果，顺着改动看一遍调用链，确认它解决的是原问题。",
            limitation="这里说的是官方文档描述的能力，不是我在某个真实项目里的实测结论。权限、模型和界面都可能变化。",
            source_name="OpenAI Codex 文档",
            source_url="https://developers.openai.com/codex/",
            published_at=observed,
            evidence="官方产品文档是该示例陈述的直接依据。",
            cover_text="先让 Codex 读懂仓库",
            reader_problem="很多人第一次用 Codex，会直接丢一句「帮我把这个项目优化一下」。这句话看着省事，真正麻烦的是，它既没有边界，也没有告诉 Codex 什么叫做完。最后改了一堆文件，人还得从头猜它做了什么。",
            opinion="我真正看重的不是它一次能改多少，而是能不能把一个模糊需求慢慢收紧。先读懂仓库，再做一处可验证的改动，这种节奏没那么炫，但出了问题容易退，自己心里也有底。",
            recommendation="所以我更建议把这篇当成一个起步方法，而不是产品能力清单。发布前再打开原始链接核对一次，会比照着二手教程抄命令稳得多。",
        ),
        Event(
            product="Claude Code",
            title="Claude Code 不用一上来就接管整个项目",
            claim="Anthropic 的官方概览把 Claude Code 放在终端工作流里。对开发者来说，这个位置很实际，它就在代码、命令和测试旁边，不需要来回复制大段上下文。",
            action="我会从解释一段陌生代码、追一条调用链，或者只改一个文件开始。任务说具体一点，比如「找出这个接口为什么返回空值，并告诉我证据」，比一句「帮我修好」更容易判断结果靠不靠谱。",
            limitation="安装方式和可用能力会随版本变化，这里也没有真实环境的操作记录。",
            source_name="Claude Code 文档",
            source_url="https://docs.anthropic.com/en/docs/claude-code/overview",
            published_at=observed,
            evidence="官方概览页是该示例陈述的直接依据。",
            cover_text="别急着让它接管项目",
            reader_problem="终端里的 Agent 很容易给人一种错觉，既然它能看项目，那就把整个需求都交过去。可项目越老，默认规则越多，一次塞进去的范围越大，人越难看出它在哪一步理解偏了。",
            opinion="我更愿意把 Claude Code 当成坐在旁边的搭档，而不是临时接手项目的人。搭档可以帮你查、帮你改，也可以提醒你漏了什么，但代码为什么这样走，最终还是得有人说得清楚。",
            recommendation="我的建议很朴素，先拿低风险任务磨合，确认它读仓库和执行命令的方式符合预期，再慢慢放大范围。发布这类教程前，也要回到官方页面核对当前版本。",
        ),
        Event(
            product="Grok Code",
            title="接入 Grok Code 前，先别急着抄示例代码",
            claim="xAI 提供了开发者文档，具体可用的编码模型、接口参数和限制，需要回到当前模型页面确认。文档入口只是起点，不能替代接入当天的核对。",
            action="如果要做对比，我会先固定同一个小任务，再记下模型名、上下文限制、价格和返回结果。别一边换提示词一边换模型，那样跑完一圈，看着有很多数据，其实很难知道差异从哪来。",
            limitation="模型名称、区域和接口参数都可能调整，这个 demo 没有在线调用，也没有性能结论。",
            source_name="xAI 开发者文档",
            source_url="https://docs.x.ai/",
            published_at=observed,
            evidence="官方开发者文档是后续人工核验入口。",
            cover_text="接入前先核对这几项",
            reader_problem="看到一段能跑的 API 示例，最顺手的动作就是复制、填 Key、发请求。可真正让接入返工的，往往不是那几行代码，而是模型名已经变了、限制没看清，或者成本跟自己的任务根本对不上。",
            opinion="我对新模型的态度一直比较克制。能不能用是一回事，适不适合自己的代码库又是另一回事。没有同一任务下的对照，单看宣传页或别人的截图，我不太愿意下结论。",
            recommendation="所以这篇只给一个判断框架，不替你选模型。真准备接入时，把官方模型页重新读一遍，再用可回滚的小任务做验证，得到的答案才跟你有关。",
        ),
    ]


def within_age(event: Event, now: datetime, maximum_age_hours: int = 72) -> bool:
    age = now - event.published_at.astimezone(now.tzinfo)
    return timedelta(0) <= age <= timedelta(hours=maximum_age_hours)


def within_72_hours(event: Event, now: datetime) -> bool:
    return within_age(event, now)


def fact_grade(event: Event) -> str:
    if event.trust == "official" and event.source_url.startswith("https://") and event.evidence:
        return "A"
    if event.evidence and event.trust in {"official_person", "developer"}:
        return "B" if event.trust == "official_person" else "C"
    return "U"


def score(context: AccountContext, event: Event, now: datetime) -> int:
    rules = context.ranking["rules"]
    text = f"{event.product} {event.title} {event.claim} {event.action}".casefold()
    keyword_match = any(str(word).casefold() in text for word in context.profile["keywords"])
    dimensions = {
        "timeliness": 90 if event.content_kind == "evergreen" else (
            100 if within_age(event, now, int(rules["maximum_age_hours"])) else 0
        ),
        "relevance": 100 if keyword_match else 60,
        "usefulness": 100 if event.action else 0,
        "novelty": 80,
        "visual_potential": 100 if event.cover_text else 0,
        "credibility": {"A": 100, "B": 85, "C": 75}.get(fact_grade(event), 0),
    }
    return round(sum(dimensions.get(name, 0) * weight for name, weight in context.ranking["weights"].items()))


def analyze_events(
    context: AccountContext, events: list[Event], now: datetime
) -> tuple[list[Event], list[dict[str, object]]]:
    rules = context.ranking["rules"]
    rejected = [str(word).casefold() for word in rules["reject_keywords"]]
    required = [str(word).casefold() for word in rules["required_keywords"]]
    unique: dict[tuple[str, str], Event] = {}
    decisions: list[dict[str, object]] = []
    for event in events:
        text = f"{event.product} {event.title} {event.claim}".casefold()
        key = (event.product.casefold(), re.sub(r"\W", "", event.title).casefold())
        credibility = {"A": 100, "B": 85, "C": 75}.get(fact_grade(event), 0)
        reasons: list[str] = []
        if event.content_kind != "evergreen" and not within_age(event, now, int(rules["maximum_age_hours"])):
            reasons.append(f"超出 {rules['maximum_age_hours']} 小时时间窗")
        if credibility < int(rules["minimum_credibility"]):
            reasons.append("事实可信度不足")
        if any(word in text for word in rejected):
            reasons.append("包含拒绝关键词")
        if required and not any(word in text for word in required):
            reasons.append("未命中必需关键词")
        if rules["reject_if_no_primary_source"] and fact_grade(event) != "A":
            reasons.append("缺少一级官方来源")
        if not reasons and key in unique:
            reasons.append("批次重复")
        elif not reasons:
            unique.setdefault(key, event)
        decisions.append(
            {
                "topic": event.title,
                "product": event.product,
                "source_url": event.source_url,
                "score": score(context, event, now),
                "target_user": context.profile["target_audience"],
                "recommended_angles": [event.reader_problem, event.action],
                "avoid_points": [event.limitation],
                "selected": False,
                "rejection_reasons": reasons,
            }
        )
    selected = sorted(unique.values(), key=lambda item: score(context, item, now), reverse=True)[
        : context.daily_output_count
    ]
    selected_ids = {id(event) for event in selected}
    for event, decision in zip(events, decisions, strict=True):
        reasons = decision["rejection_reasons"]
        if not reasons:
            if id(event) in selected_ids:
                decision["selected"] = True
            else:
                reasons.append("超过每日输出上限")
    return selected, decisions


def select_events(context: AccountContext, events: list[Event], now: datetime) -> list[Event]:
    return analyze_events(context, events, now)[0]


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    names = [
        "C:/Windows/Fonts/msyhbd.ttc" if bold else "C:/Windows/Fonts/msyh.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
        if bold
        else "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",
    ]
    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default()


def _wrap_pixels(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, width: int) -> list[str]:
    lines: list[str] = []
    for paragraph in text.splitlines() or [text]:
        if not paragraph:
            lines.append("")
            continue
        line = ""
        for character in paragraph:
            candidate = line + character
            if line and draw.textlength(candidate, font=font) > width:
                if character in "，。！？；：、）】》」』…":
                    lines.append(candidate)
                    line = ""
                else:
                    lines.append(line)
                    line = character
            else:
                line = candidate
        if line:
            lines.append(line)
    return lines


def _fit_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    box: tuple[int, int, int, int],
    size: int,
    minimum: int,
    *,
    bold: bool = False,
) -> tuple[ImageFont.ImageFont, list[str], int]:
    width, height = box[2] - box[0], box[3] - box[1]
    for candidate in range(size, minimum - 1, -2):
        font = _font(candidate, bold)
        lines = _wrap_pixels(draw, text, font, width)
        line_height = candidate + max(10, candidate // 3)
        if len(lines) * line_height <= height:
            return font, lines, line_height
    raise ValueError("内容超出排版区域")


def _draw_fitted(
    draw: ImageDraw.ImageDraw,
    text: str,
    box: tuple[int, int, int, int],
    size: int,
    minimum: int,
    *,
    bold: bool = False,
    fill: tuple[int, int, int] = INK,
) -> None:
    font, lines, line_height = _fit_text(draw, text, box, size, minimum, bold=bold)
    y = box[1]
    for line in lines:
        draw.text((box[0], y), line, font=font, fill=fill)
        y += line_height


def _color(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return tuple(int(value[index : index + 2], 16) for index in (0, 2, 4))


PAGE_FILES = (
    "01_cover.png",
    "02_problem.png",
    "03_fact.png",
    "04_java_workflow.png",
    "05_action.png",
    "06_conclusion.png",
)


def _clean_visual_text(value: object) -> str:
    return re.sub(r"\s+", " ", str(value).replace("`", "")).strip()


def _short(value: object, maximum: int) -> str:
    text = _clean_visual_text(value)
    return text if len(text) <= maximum else text[: maximum - 1].rstrip("，,；;：:") + "…"


def _sentences(value: object, *, count: int = 3, maximum: int = 42) -> list[str]:
    parts = [part for part in re.split(r"(?<=[。！？；])", _clean_visual_text(value)) if part]
    return [_short(part.rstrip("。；"), maximum) for part in parts[:count]] or [_short(value, maximum)]


def _visual_list(visual: dict[str, object], name: str, fallback: object, count: int) -> list[str]:
    value = visual.get(name)
    if isinstance(value, list) and value:
        return [_clean_visual_text(item) for item in value[:count]]
    return _sentences(fallback, count=count)


def build_visual_plan(context: AccountContext, post: Post, event: Event) -> dict[str, object]:
    visual = event.visual or {}
    custom_pages = visual.get("pages")
    if isinstance(custom_pages, list) and custom_pages:
        pages = custom_pages
        return {
            "template": "engineering-carousel",
            "style_id": context.visual_style["theme_id"],
            "page_count": len(pages),
            "pages": pages,
        }
    pages = [
        {
            "role": "cover",
            "title": _clean_visual_text(visual.get("cover_title", post.cover)),
            "subtitle": _clean_visual_text(visual.get("cover_subtitle", post.title)),
        },
        {
            "role": "problem",
            "title": _clean_visual_text(visual.get("problem_title", "为什么值得关注")),
            "points": _visual_list(visual, "problem_points", event.reader_problem, 3),
        },
        {
            "role": "fact",
            "title": _clean_visual_text(visual.get("fact_title", "官方更新了什么")),
            "points": _visual_list(visual, "fact_points", event.claim, 3),
        },
        {
            "role": "workflow",
            "title": _clean_visual_text(visual.get("workflow_title", "放进 Java 研发流程看")),
            "steps": _visual_list(
                visual,
                "workflow_steps",
                "核对官方变化。映射到 Java 仓库。小范围验证。记录结果与边界。",
                4,
            ),
        },
        {
            "role": "action",
            "title": _clean_visual_text(visual.get("action_title", "建议先做这 3 步")),
            "points": _visual_list(visual, "action_points", event.action, 3),
        },
        {
            "role": "conclusion",
            "title": _clean_visual_text(visual.get("conclusion_title", "我的建议")),
            "conclusion": _clean_visual_text(visual.get("conclusion", event.opinion)),
            "boundary": _clean_visual_text(visual.get("boundary", event.limitation)),
        },
    ]
    return {
        "template": "engineering-carousel",
        "style_id": context.visual_style["theme_id"],
        "page_count": len(pages),
        "pages": pages,
    }


def visual_plan_issues(plan: dict[str, object]) -> list[str]:
    pages = plan.get("pages", [])
    if not isinstance(pages, list) or not 6 <= len(pages) <= 10:
        return ["视觉计划必须包含 6–10 页"]
    issues: list[str] = []
    seen: set[str] = set()
    for index, page in enumerate(pages, 1):
        if not isinstance(page, dict):
            issues.append(f"第 {index} 页结构无效")
            continue
        title = _clean_visual_text(page.get("title", ""))
        maximum = 14 if index == 1 else 18
        if not title or len(title) > maximum:
            issues.append(f"第 {index} 页标题应为 1–{maximum} 字，实际 {len(title)}")
        if index == 1:
            subtitle = _clean_visual_text(page.get("subtitle", ""))
            if not 8 <= len(subtitle) <= 36:
                issues.append(f"封面副标题应为 8–36 字，实际 {len(subtitle)}")
        values = page.get("points", page.get("steps"))
        items = page.get("items")
        if isinstance(items, list):
            if len(items) != 2:
                issues.append(f"第 {index} 页应包含 2 个 Skill")
            values = [
                f"{_clean_visual_text(item.get('name', ''))}{_clean_visual_text(item.get('use', ''))}"
                for item in items
                if isinstance(item, dict)
            ]
        if values is not None and isinstance(values, list):
            if not 2 <= len(values) <= 4:
                issues.append(f"第 {index} 页应有 2–4 个信息点")
            for value in values:
                if len(_clean_visual_text(value)) > 48:
                    issues.append(f"第 {index} 页信息点超过 48 字")
        body = "|".join(_clean_visual_text(value) for value in values) if isinstance(values, list) else ""
        body += _clean_visual_text(page.get("conclusion", ""))
        body += _clean_visual_text(page.get("boundary", ""))
        if index > 1 and not 18 <= len(body.replace("|", "")) <= 180:
            issues.append(f"第 {index} 页信息密度异常：{len(body.replace('|', ''))} 字")
        if body and body in seen:
            issues.append(f"第 {index} 页与前页内容重复")
        seen.add(body)
    return issues


def _soft_color(paper: tuple[int, int, int], accent: tuple[int, int, int], ratio: float = 0.1) -> tuple[int, int, int]:
    return tuple(round(base + (highlight - base) * ratio) for base, highlight in zip(paper, accent, strict=True))


def _new_page(
    context: AccountContext, event: Event, page_number: int, page_count: int
) -> tuple[Image.Image, ImageDraw.ImageDraw, dict[str, tuple[int, int, int]]]:
    visual = context.visual_style
    width, height = int(visual["canvas"]["width"]), int(visual["canvas"]["height"])
    colors = {
        "accent": _color(visual["colors"]["accent"]),
        "paper": _color(visual["colors"]["background"]),
        "ink": _color(visual["colors"]["text"]),
        "muted": _color(visual["colors"]["muted"]),
    }
    colors["soft"] = _soft_color(colors["paper"], colors["accent"])
    image = Image.new("RGB", (width, height), colors["paper"])
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 20, height), fill=colors["accent"])
    draw.text((84, 68), event.product, font=_font(28, True), fill=colors["accent"])
    page_text = f"{page_number}/{page_count}"
    page_width = draw.textlength(page_text, font=_font(26, True))
    draw.text((width - 84 - page_width, 70), page_text, font=_font(26, True), fill=colors["muted"])
    draw.line((84, 126, width - 84, 126), fill=colors["muted"], width=2)
    draw.text((84, height - 74), f"来源：{event.source_name}", font=_font(21), fill=colors["muted"])
    return image, draw, colors


def _draw_page_title(draw: ImageDraw.ImageDraw, title: str, colors: dict[str, tuple[int, int, int]]) -> None:
    _draw_fitted(draw, title, (84, 174, 996, 318), 64, 48, bold=True, fill=colors["ink"])


def _draw_cards(
    draw: ImageDraw.ImageDraw,
    values: list[str],
    colors: dict[str, tuple[int, int, int]],
    *,
    numbered: bool = True,
) -> None:
    tops = (374, 666, 958)
    for index, (top, value) in enumerate(zip(tops, values, strict=False), 1):
        draw.rounded_rectangle((84, top, 996, top + 224), radius=28, fill=colors["soft"])
        if numbered:
            draw.text((118, top + 30), f"0{index}", font=_font(30, True), fill=colors["accent"])
            left = 220
        else:
            left = 124
        _draw_fitted(draw, value, (left, top + 34, 950, top + 190), 38, 30, bold=True, fill=colors["ink"])


def _render_page(
    context: AccountContext,
    event: Event,
    page: dict[str, object],
    page_number: int,
    page_count: int,
) -> tuple[Image.Image, list[str]]:
    image, draw, colors = _new_page(context, event, page_number, page_count)
    issues: list[str] = []
    try:
        role = str(page["role"])
        title = _clean_visual_text(page["title"])
        if role == "cover":
            draw.rounded_rectangle((84, 186, 430, 246), radius=28, fill=colors["soft"])
            draw.text((118, 198), "JAVA × AI 工程实践", font=_font(24, True), fill=colors["accent"])
            _draw_fitted(draw, title, (84, 312, 996, 548), 82, 60, bold=True, fill=colors["ink"])
            _draw_fitted(draw, str(page["subtitle"]), (84, 586, 996, 724), 38, 30, fill=colors["muted"])
            draw.rounded_rectangle((84, 808, 996, 1218), radius=36, fill=colors["soft"])
            for index, label in enumerate(("问题", "事实", "行动"), 1):
                left = 124 + (index - 1) * 286
                draw.ellipse((left, 882, left + 92, 974), fill=colors["accent"])
                draw.text((left + 31, 904), str(index), font=_font(32, True), fill=colors["paper"])
                draw.text((left - 4, 1016), label, font=_font(34, True), fill=colors["ink"])
                if index < 3:
                    draw.line((left + 118, 928, left + 250, 928), fill=colors["muted"], width=4)
            draw.text((124, 1132), "先看事实，再决定怎么用", font=_font(30, True), fill=colors["muted"])
        elif role in {"problem", "fact", "action"}:
            _draw_page_title(draw, title, colors)
            values = page.get("points", [])
            if not isinstance(values, list):
                raise ValueError("信息点结构无效")
            _draw_cards(draw, [_clean_visual_text(value) for value in values], colors)
        elif role == "workflow":
            _draw_page_title(draw, title, colors)
            steps = page.get("steps", [])
            if not isinstance(steps, list):
                raise ValueError("流程结构无效")
            for index, step in enumerate(steps[:4], 1):
                top = 364 + (index - 1) * 224
                draw.rounded_rectangle((188, top, 892, top + 150), radius=28, fill=colors["soft"])
                draw.ellipse((116, top + 35, 196, top + 115), fill=colors["accent"])
                draw.text((141, top + 55), str(index), font=_font(28, True), fill=colors["paper"])
                _draw_fitted(draw, str(step), (236, top + 34, 844, top + 122), 38, 30, bold=True, fill=colors["ink"])
                if index < len(steps[:4]):
                    draw.line((540, top + 156, 540, top + 214), fill=colors["accent"], width=5)
                    draw.polygon(((528, top + 202), (552, top + 202), (540, top + 220)), fill=colors["accent"])
        elif role == "skill-pair":
            _draw_page_title(draw, title, colors)
            items = page.get("items", [])
            if not isinstance(items, list) or len(items) != 2:
                raise ValueError("Skill 卡片必须正好包含 2 项")
            for index, item in enumerate(items, 1):
                if not isinstance(item, dict):
                    raise ValueError("Skill 卡片结构无效")
                top = 380 + (index - 1) * 410
                draw.rounded_rectangle((84, top, 996, top + 342), radius=34, fill=colors["soft"])
                draw.text((124, top + 38), f"0{item.get('rank', index)}", font=_font(28, True), fill=colors["accent"])
                _draw_fitted(draw, str(item.get("name", "")), (220, top + 30, 950, top + 112), 42, 32, bold=True, fill=colors["ink"])
                _draw_fitted(draw, str(item.get("use", "")), (124, top + 138, 950, top + 292), 34, 28, fill=colors["ink"])
        else:
            _draw_page_title(draw, title, colors)
            draw.rounded_rectangle((84, 374, 996, 782), radius=36, fill=colors["soft"])
            _draw_fitted(draw, str(page["conclusion"]), (132, 430, 948, 724), 42, 32, bold=True, fill=colors["ink"])
            draw.text((84, 850), "边界提醒", font=_font(28, True), fill=colors["accent"])
            draw.rounded_rectangle((84, 906, 996, 1186), radius=28, outline=colors["muted"], width=3)
            _draw_fitted(draw, str(page["boundary"]), (128, 954, 952, 1138), 34, 28, fill=colors["ink"])
    except (KeyError, ValueError) as exc:
        issues.append(f"第 {page_number} 页排版失败：{exc}")
        draw.text((84, 1260), "排版失败，不可发布", font=_font(30, True), fill=(170, 45, 35))
    return image, issues


def _write_contact_sheet(paths: list[Path], target: Path, paper: tuple[int, int, int]) -> None:
    columns = 4
    thumb = (228, 304)
    gap_x, gap_y = 34, 42
    rows = (len(paths) + columns - 1) // columns
    sheet = Image.new("RGB", (1080, 40 + rows * (thumb[1] + gap_y)), paper)
    positions = [
        (42 + (index % columns) * (thumb[0] + gap_x), 28 + (index // columns) * (thumb[1] + gap_y))
        for index in range(len(paths))
    ]
    for path, position in zip(paths, positions, strict=True):
        with Image.open(path) as image:
            preview = image.copy()
            preview.thumbnail(thumb)
            sheet.paste(preview, position)
    sheet.save(target)


def render_images(context: AccountContext, post: Post, event: Event, target: Path) -> list[str]:
    target.mkdir(parents=True, exist_ok=True)
    plan = build_visual_plan(context, post, event)
    issues = visual_plan_issues(plan)
    (target.parent / "visual-plan.json").write_text(
        json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    paths: list[Path] = []
    pages = plan["pages"]
    if not isinstance(pages, list):
        return [*issues, "视觉计划 pages 无效"]
    page_count = len(pages)
    for page_number, page in enumerate(pages, 1):
        if not isinstance(page, dict):
            issues.append(f"第 {page_number} 页结构无效")
            continue
        default_name = PAGE_FILES[page_number - 1] if page_number <= len(PAGE_FILES) else f"{page_number:02d}_page.png"
        filename = Path(str(page.get("filename", default_name))).name
        image, page_issues = _render_page(context, event, page, page_number, page_count)
        path = target / filename
        image.save(path)
        paths.append(path)
        issues.extend(page_issues)
    if len(paths) == page_count:
        _write_contact_sheet(paths, target.parent / "contact-sheet.png", _color(context.visual_style["colors"]["background"]))
    return issues


def _content_paragraphs(post: Post) -> list[str]:
    return [paragraph.strip() for paragraph in post.body.split("\n\n")]


def _content_length(post: Post) -> int:
    return len(re.sub(r"\s", "", "".join(_content_paragraphs(post))))


def text_issues(context: AccountContext, post: Post, peers: tuple[Post, ...] = ()) -> list[str]:
    text = f"{post.title}\n{post.body}"
    banned = context.profile.get("forbidden_expressions", [])
    issues = [f"禁用表达：{word}" for word in banned if word in text]
    if all(word in text for word in ("首先", "其次", "最后")):
        issues.append("禁用表达：首先/其次/最后")
    issues.extend(f"未经验证的体验：{word}" for word in FALSE_EXPERIENCE if word in text)
    paragraphs = _content_paragraphs(post)
    issues.extend(f"固定问答标题：{heading}" for heading in FIXED_HEADINGS if heading in paragraphs)
    if not 4 <= len(paragraphs) <= 7:
        issues.append(f"自然段数量应为 4–7，实际 {len(paragraphs)}")
    length = _content_length(post)
    if not 250 <= length <= 450:
        issues.append(f"正文长度应为 250–450，实际 {length}")
    if "我" not in "".join(paragraphs):
        issues.append("缺少克制的第一人称判断")
    peer_paragraphs = {
        paragraph
        for peer in peers
        for paragraph in _content_paragraphs(peer)
        if len(paragraph) >= 20
    }
    duplicates = sorted(set(paragraphs) & peer_paragraphs)
    if duplicates:
        issues.append(f"批次重复段落：{duplicates[0][:24]}…")
    return issues


def _write_post(
    context: AccountContext,
    root: Path,
    index: int,
    event: Event,
    post: Post,
    issues: list[str],
    now: datetime,
) -> list[str]:
    folder = root / f"post{index:02d}"
    images = folder / "images"
    folder.mkdir(parents=True)
    publish = f"{post.title}\n\n{post.body}\n\n" + " ".join(f"#{tag}" for tag in post.tags) + "\n"
    (folder / "publish.txt").write_text(publish, encoding="utf-8")
    mode = "DEMO" if event.demo else "CODEX + 官方源"
    source_note = "（demo 观测时间，不代表真实更新）" if event.demo else ""
    time_label = "核验时间" if event.content_kind == "evergreen" else "发布时间"
    warning = "> DEMO：发布前必须在线重新核验。\n" if event.demo else "> 已由 Codex 从配置的官方源整理；发布前仍需人工核验。\n"
    (folder / "sources.md").write_text(
        f"# 来源\n\n- 账号：{context.account_id}\n- [{event.source_name}]({event.source_url})\n"
        f"- {time_label}：{event.published_at.isoformat()}{source_note}\n"
        f"- 抓取时间：{now.isoformat()}\n- 事实等级：{fact_grade(event)}\n"
        f"- 证据摘要：{event.evidence}\n\n{warning}",
        encoding="utf-8",
    )
    layout_issues = render_images(context, post, event, images)
    image_count = len(list(images.glob("*.png")))
    issues = [*issues, *layout_issues]
    review = max(0, 100 - 12 * len(issues))
    paragraphs = _content_paragraphs(post)
    (folder / "review.md").write_text(
        "# 审核报告\n\n"
        f"- 账号：{context.account_id}\n"
        f"- 选题分：{score(context, event, now)}/100\n- 文案质量：{review}/100\n"
        f"- 正文结构：{len(paragraphs)} 个自然段，{_content_length(post)} 字符\n"
        f"- 批次重复：{'有' if any('批次重复' in issue for issue in issues) else '无'}\n"
        f"- 图片：{image_count} 张，1080×1440；含整套审核预览\n"
        f"- 排版：{'通过' if not layout_issues else '失败'}\n"
        f"- 状态：{'通过自动检查，待人工审核' if not issues else '拒绝'}\n"
        f"- 问题：{'; '.join(issues) if issues else '无'}\n- 数据模式：{mode}\n",
        encoding="utf-8",
    )
    return layout_issues


def run_daily(
    context: AccountContext,
    day: date,
    output: Path = Path("output"),
    events: list[Event] | None = None,
) -> Path:
    started = datetime.now().astimezone()
    timer = perf_counter()
    now = datetime.combine(day, time(18), timezone(timedelta(hours=8)))
    candidates = demo_events(day) if events is None else events
    selected, analysis = analyze_events(context, candidates, now)
    batch = output / context.account_id / day.isoformat()
    root = batch / "drafts"
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)
    provider = PostAssembler()
    posts = [provider.generate(context, event) for event in selected]
    image_counts = [int(build_visual_plan(context, post, event)["page_count"]) for event, post in zip(selected, posts, strict=True)]
    layout_issues: list[str] = []
    quality_issues: list[str] = []
    for index, (event, post) in enumerate(zip(selected, posts, strict=True), 1):
        peers = tuple(candidate for candidate in posts if candidate is not post)
        post_issues = text_issues(context, post, peers)
        quality_issues.extend(f"post{index:02d}: {issue}" for issue in post_issues)
        post_layout_issues = _write_post(
            context,
            root,
            index,
            event,
            post,
            post_issues,
            now,
        )
        layout_issues.extend(f"post{index:02d}: {issue}" for issue in post_layout_issues)
    manifest = {
        "generated_at": now.isoformat(),
        "account_id": context.account_id,
        "mode": "demo" if events is None else "codex",
        "posts": len(selected),
        "images_per_post": image_counts[0] if len(set(image_counts)) <= 1 and image_counts else image_counts,
        "image_size": [
            int(context.visual_style["canvas"]["width"]),
            int(context.visual_style["canvas"]["height"]),
        ],
        "layout_issues": layout_issues,
        "quality_issues": quality_issues,
        "stage_artifacts": ["discovery.json", "analysis.json"],
        "manual_review_required": True,
    }
    (root / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    finished = datetime.now().astimezone()
    elapsed = perf_counter() - timer
    ranking = [
        {"title": event.title, "score": score(context, event, now), "source_url": event.source_url}
        for event in selected
    ]
    discovery = [
        {
            "product": event.product,
            "title": event.title,
            "claim": event.claim,
            "limitation": event.limitation,
            "source_name": event.source_name,
            "source_url": event.source_url,
            "published_at": event.published_at.isoformat(),
            "content_kind": event.content_kind,
            "evidence": event.evidence,
        }
        for event in candidates
    ]
    (batch / "discovery.json").write_text(
        json.dumps(
            {"account_id": context.account_id, "generated_at": now.isoformat(), "items": discovery},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    (batch / "analysis.json").write_text(
        json.dumps(
            {"account_id": context.account_id, "generated_at": now.isoformat(), "items": analysis},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    (batch / "topic-ranking.json").write_text(
        json.dumps({"account_id": context.account_id, "topics": ranking}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (batch / "daily-summary.md").write_text(
        f"# 每日摘要\n\n- 账号：{context.profile['name']}（{context.account_id}）\n"
        f"- 日期：{day.isoformat()}\n- 候选：{len(candidates)}\n- 草稿：{len(selected)}\n",
        encoding="utf-8",
    )
    report = batch / "run-report.md"
    report.write_text(
        "# 运行报告\n\n"
        f"- 账号：{context.profile['name']}（{context.account_id}）\n"
        f"- 开始时间：{started.isoformat()}\n"
        f"- 结束时间：{finished.isoformat()}\n"
        f"- 总耗时：{elapsed:.3f} 秒\n"
        f"- 输入事件：{len(candidates)}\n"
        f"- 过滤去重后：{len(selected)}\n"
        f"- 最终生成：{len(selected)}\n"
        f"- 跳过：{len(candidates) - len(selected)}\n"
        f"- 质量问题：{len(quality_issues) + len(layout_issues)}\n"
        "- 模型调用：0\n"
        "- Token 消耗：0\n"
        f"- 生成图片：{'是' if selected else '否'}\n"
        f"- 自动检查：{'通过' if not quality_issues and not layout_issues else '失败'}\n"
        "- 自动发布：禁用\n"
        "- 分步骤耗时：Phase 1 尚未单独采样，仅记录总耗时\n",
        encoding="utf-8",
    )
    return root


def check_output(root: Path) -> list[str]:
    errors: list[str] = []
    manifest_path = root / "manifest.json"
    manifest: dict[str, object] = {}
    if manifest_path.is_file():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            errors.append("manifest.json 无效")
    else:
        errors.append("缺少 manifest.json")
    expected_posts = manifest.get("posts", 3)
    expected_images = manifest.get("images_per_post", 1)
    expected_size = tuple(manifest.get("image_size", [1080, 1440]))
    layout_issues = manifest.get("layout_issues", [])
    quality_issues = manifest.get("quality_issues", [])
    stage_artifacts = manifest.get("stage_artifacts", [])
    if isinstance(layout_issues, list):
        errors.extend(str(issue) for issue in layout_issues)
    if isinstance(quality_issues, list):
        errors.extend(str(issue) for issue in quality_issues)
    if isinstance(stage_artifacts, list):
        for name in stage_artifacts:
            if not (root.parent / str(name)).is_file():
                errors.append(f"缺少阶段产物：{name}")
    posts = sorted(root.glob("post*"))
    if len(posts) != expected_posts:
        errors.append(f"应有 {expected_posts} 篇，实际 {len(posts)} 篇")
    for post_index, post in enumerate(posts):
        for name in ("publish.txt", "sources.md", "visual-plan.json", "contact-sheet.png", "review.md"):
            if not (post / name).is_file():
                errors.append(f"{post.name} 缺少 {name}")
        images = sorted((post / "images").glob("*.png"))
        post_expected = expected_images[post_index] if isinstance(expected_images, list) else expected_images
        if len(images) != post_expected:
            errors.append(f"{post.name} 应有 {post_expected} 张图，实际 {len(images)} 张")
        for path in images:
            try:
                with Image.open(path) as image:
                    if image.size != expected_size:
                        errors.append(f"{path} 尺寸错误：{image.size}")
                    image.verify()
            except OSError as exc:
                errors.append(f"{path} 图片损坏：{exc}")
    return errors
