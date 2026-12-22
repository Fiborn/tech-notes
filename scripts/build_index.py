#!/usr/bin/env python3
"""Validate posts and refresh the README index table."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUTHORS_FILE = ROOT / "_authors.md"
POSTS_DIR = ROOT / "posts"
README_FILE = ROOT / "README.md"

AUTHOR_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
POST_DIR_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})-([a-z0-9]+(?:-[a-z0-9]+)*)$")
IMAGE_RE = re.compile(r"^\d{2}-.+\.(png|jpe?g|gif|webp|svg)$", re.I)
INDEX_RE = re.compile(
    r"<!-- index:start -->\n.*?\n<!-- index:end -->",
    re.S,
)


def parse_authors() -> dict[str, str]:
    if not AUTHORS_FILE.exists():
        raise SystemExit("缺少 _authors.md")
    authors: dict[str, str] = {}
    for line in AUTHORS_FILE.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 2:
            continue
        github_id, name = cells[0], cells[1]
        if github_id in {"GitHub ID", "---"} or set(github_id) <= {"-"}:
            continue
        authors[github_id] = name
    return authors


def parse_front_matter(text: str) -> tuple[dict[str, object], str]:
    if not text.startswith("---\n"):
        raise ValueError("缺少 YAML front matter")
    end = text.find("\n---\n", 4)
    if end < 0:
        raise ValueError("front matter 没有结束标记")
    raw = text[4:end]
    body = text[end + 5 :]
    data: dict[str, object] = {}
    current_list: str | None = None
    for line in raw.splitlines():
        if not line.strip():
            continue
        if current_list and line.startswith("  - "):
            data.setdefault(current_list, [])
            assert isinstance(data[current_list], list)
            data[current_list].append(line[4:].strip())
            continue
        current_list = None
        if ":" not in line:
            raise ValueError(f"无法解析 front matter 行: {line}")
        key, value = line.split(":", 1)
        key = key.strip()
        value = value.strip()
        if value == "":
            data[key] = []
            current_list = key
        elif value.startswith("[") and value.endswith("]"):
            items = [item.strip().strip("'\"") for item in value[1:-1].split(",") if item.strip()]
            data[key] = items
        else:
            data[key] = value.strip("'\"")
    return data, body


def collect_posts(authors: dict[str, str]) -> tuple[list[dict[str, str]], list[str]]:
    errors: list[str] = []
    posts: list[dict[str, str]] = []
    if not POSTS_DIR.exists():
        return posts, errors

    for author_dir in sorted(p for p in POSTS_DIR.iterdir() if p.is_dir()):
        author = author_dir.name
        if not AUTHOR_RE.match(author):
            errors.append(f"作者目录名不合法: posts/{author}")
        if author not in authors:
            errors.append(f"作者未在 _authors.md 登记: {author}")
        for post_dir in sorted(p for p in author_dir.iterdir() if p.is_dir()):
            rel = f"posts/{author}/{post_dir.name}"
            match = POST_DIR_RE.match(post_dir.name)
            if not match:
                errors.append(f"帖子目录名不合法: {rel}")
                continue
            index = post_dir / "index.md"
            if not index.exists():
                errors.append(f"缺少 index.md: {rel}")
                continue
            try:
                meta, _ = parse_front_matter(index.read_text(encoding="utf-8"))
            except ValueError as exc:
                errors.append(f"{rel}/index.md: {exc}")
                continue
            title = str(meta.get("title", "")).strip()
            date = str(meta.get("date", "")).strip()
            post_author = str(meta.get("author", "")).strip()
            tags = meta.get("tags", [])
            if not title:
                errors.append(f"{rel}/index.md: 缺少 title")
            if date != match.group(1):
                errors.append(f"{rel}/index.md: date 必须等于目录日期 {match.group(1)}")
            if post_author != author:
                errors.append(f"{rel}/index.md: author 必须等于作者目录 {author}")
            if not isinstance(tags, list) or not tags:
                errors.append(f"{rel}/index.md: 缺少 tags")
                tags = []
            assets = post_dir / "assets"
            if assets.exists():
                for asset in sorted(assets.iterdir()):
                    if asset.is_file() and asset.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg"}:
                        if not IMAGE_RE.match(asset.name):
                            errors.append(f"{rel}/assets/{asset.name}: 图片文件名需以两位序号开头")
            posts.append(
                {
                    "date": date or match.group(1),
                    "author": authors.get(author, author),
                    "title": title or post_dir.name,
                    "path": f"{rel}/index.md",
                    "tags": ", ".join(str(t) for t in tags),
                }
            )
    posts.sort(key=lambda item: (item["date"], item["path"]), reverse=True)
    return posts, errors


def render_index(posts: list[dict[str, str]]) -> str:
    lines = [
        "<!-- index:start -->",
        "| 日期 | 作者 | 标题 | 标签 |",
        "|---|---|---|---|",
    ]
    if not posts:
        lines.append("| — | — | 还没有帖子，第一条等你 | — |")
    else:
        for post in posts:
            title = post["title"].replace("|", "\\|")
            lines.append(
                f"| {post['date']} | {post['author']} | [{title}]({post['path']}) | {post['tags']} |"
            )
    lines.append("<!-- index:end -->")
    return "\n".join(lines)


def main() -> int:
    authors = parse_authors()
    posts, errors = collect_posts(authors)
    readme = README_FILE.read_text(encoding="utf-8")
    if not INDEX_RE.search(readme):
        errors.append("README.md 缺少 <!-- index:start --> / <!-- index:end -->")
    if errors:
        print("校验失败:")
        for error in errors:
            print(f"- {error}")
        return 1
    updated = INDEX_RE.sub(render_index(posts), readme, count=1)
    README_FILE.write_text(updated, encoding="utf-8")
    print(f"已刷新索引，共 {len(posts)} 篇")
    return 0


if __name__ == "__main__":
    sys.exit(main())
