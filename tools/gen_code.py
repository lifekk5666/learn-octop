"""tools/gen_code.py — 生成每章的完整可运行代码文件。

用法（任意目录均可运行，路径按仓库根解析）：
  python tools/gen_code.py            # 生成 chapters/chNN-*/code/ 下的成品文件
  python tools/gen_code.py --check    # 不写盘，比对成品与按 md 重新拼装的结果（CI 防漂移）

拼装规则与 tools/verify_chapters.py 同源（复用其 DATA / blocks_of / assemble）：
每章骨架（docstring / import / UTF-8 护栏 / 常量）+ 正文里的裸 ```python 块
按顺序拼装（ch02/ch13 按 select 筛选）。文件名取各章正文约定的 chNN_*.py
（正文中第一个出现的 chNN_ 开头文件名），目录与 md 同名并列。
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_chapters import CHAPTERS, DATA, assemble, blocks_of

FILENAME = re.compile(r"ch\d{2}_[a-z0-9_]+\.py")
GITIGNORE = "# 章节脚本运行时在旁边落盘的历史/记忆文件\n*_store.json\n# ch03 的登记簿与客房流水账\nch03_rooms/\n"


def target_of(md_name, text):
    stem = Path(md_name).stem
    match = FILENAME.search(text)
    if match is None:
        raise SystemExit(f"[{md_name}] 正文里找不到约定的 chNN_*.py 文件名")
    filename = match.group(0)
    if not filename.startswith(stem.split("-")[0] + "_"):
        raise SystemExit(f"[{md_name}] 文件名 {filename} 与章号不符")
    return CHAPTERS / stem / "code" / filename


def main():
    check = "--check" in sys.argv[1:]
    failures = 0
    for md_name, spec in DATA.items():
        text = (CHAPTERS / md_name).read_text(encoding="utf-8")
        assembled = assemble(md_name, spec, blocks_of(text))
        target = target_of(md_name, text)

        if check:
            if not target.exists():
                print(f"[{md_name}] FAIL  缺少 {target.name}（运行 python tools/gen_code.py 生成）")
                failures += 1
            elif target.read_text(encoding="utf-8") != assembled:
                print(f"[{md_name}] FAIL  {target.name} 与 md 拼装结果不一致（运行 python tools/gen_code.py 重新生成）")
                failures += 1
            else:
                print(f"[{md_name}] OK    {target.name} 与 md 一致")
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(assembled, encoding="utf-8", newline="\n")
            (target.parent / ".gitignore").write_text(GITIGNORE, encoding="utf-8", newline="\n")
            print(f"[{md_name}] 写出 {target.name}（{len(assembled.splitlines())} 行）")

    print(f"\n共处理 {len(DATA)} 章，失败 {failures} 章。")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
