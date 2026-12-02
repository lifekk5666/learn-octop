"""tools/check_links.py — 检查全部 Markdown 的相对链接与图片路径（死链检查）。

用法：python tools/check_links.py（任意目录均可运行，路径按仓库根解析）

范围：仓库内所有 .md 文件；抓 `[文本](路径)` 与 `<img src="路径">` 两种写法。
跳过：http(s) / mailto 外链、页内锚点（# 开头）、目录分隔的空路径。
"""

import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent

MD_LINK = re.compile(r"\]\(([^()\s]+)(?:\s+\"[^\"]*\")?\)")
HTML_IMG = re.compile(r'<img[^>]*\bsrc="([^"]+)"')
HTML_A = re.compile(r'<a[^>]*\bhref="([^"]+)"')

EXTERNAL = ("http://", "https://", "mailto:")


def strip_code(text):
    """剔除围栏代码块与行内代码，避免把代码里的 `](…)` 当成链接。"""
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    text = re.sub(r"`[^`\n]*`", "", text)
    return text


def links_in(text):
    text = strip_code(text)
    found = []
    for match in MD_LINK.finditer(text):
        found.append(match.group(1))
    for match in HTML_IMG.finditer(text):
        found.append(match.group(1))
    for match in HTML_A.finditer(text):
        found.append(match.group(1))
    return found


def main():
    failures = []
    checked = 0
    for md in sorted(ROOT.rglob("*.md")):
        parts = md.relative_to(ROOT).parts
        if any(p in {".git", "node_modules", "__pycache__"} for p in parts):
            continue
        text = md.read_text(encoding="utf-8")
        for link in links_in(text):
            if link.startswith(EXTERNAL) or link.startswith("#"):
                continue
            if link.startswith("/"):
                # 站点绝对路由（VitePress 的 /chapters/…、/en/ 等），不按文件路径解析
                continue
            path_part = link.split("#", 1)[0]
            if not path_part:
                continue
            target = (md.parent / unquote(path_part)).resolve()
            checked += 1
            if not target.exists():
                failures.append((md.relative_to(ROOT).as_posix(), link))
    for src, link in failures:
        print(f"[死链] {src} -> {link}")
    print(f"\n检查相对链接 {checked} 条，发现死链 {len(failures)} 条。")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
