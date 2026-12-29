#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把技能文件同步到各本地 AI 的技能目录（单一来源：DSH 技能目录）。

来源（source of truth）：
    %USERPROFILE%\\.agents\\skills\\daliuren-bifa\\SKILL.md
    %USERPROFILE%\\.agents\\skills\\daliuren-bifa\\prompts\\大六壬提示词V10.3.md

目标：
    %USERPROFILE%\\.workbuddy\\skills\\daliuren-bifa\\   （WorkBuddy / OpenClaw 系）
    %USERPROFILE%\\.claude\\skills\\daliuren-bifa\\      （Claude Code，若存在）
    <repo>\\skill\\daliuren-bifa\\                      （仓库内留一份可入库副本）

用法：
    python tools\\sync_skills.py            # 复制（目标目录存在则覆盖同名文件）
    python tools\\sync_skills.py --check    # 只比对，不写；有差异退码 1
    python tools\\sync_skills.py --only workbuddy
"""

import argparse
import filecmp
import os
import shutil
import sys

HOME = os.path.expanduser("~")
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SRC = os.path.join(HOME, ".agents", "skills", "daliuren-bifa")

TARGETS = {
    "workbuddy": os.path.join(HOME, ".workbuddy", "skills", "daliuren-bifa"),
    "claude": os.path.join(HOME, ".claude", "skills", "daliuren-bifa"),
    "repo": os.path.join(ROOT, "skill", "daliuren-bifa"),
}

FILES = ["SKILL.md", os.path.join("prompts", "大六壬提示词V10.3.md")]


def source_files():
    out = []
    for rel in FILES:
        p = os.path.join(SRC, rel)
        if not os.path.isfile(p):
            raise SystemExit("源文件缺失：%s" % p)
        out.append((rel, p))
    return out


def do_check(targets):
    bad = 0
    for name in targets:
        dst_dir = TARGETS[name]
        if not os.path.isdir(dst_dir):
            print("SKIP  %-9s 目标目录不存在（未同步过）" % name)
            continue
        for rel, src in source_files():
            dst = os.path.join(dst_dir, rel)
            if not os.path.isfile(dst):
                print("MISS  %-9s %s" % (name, rel))
                bad += 1
            elif not filecmp.cmp(src, dst, shallow=False):
                print("DIFF  %-9s %s" % (name, rel))
                bad += 1
            else:
                print("OK    %-9s %s" % (name, rel))
    print("—— %s" % ("全部一致" if bad == 0 else "有 %d 处差异（跑一次不带 --check 即可同步）" % bad))
    return 0 if bad == 0 else 1


def do_copy(targets):
    for name in targets:
        dst_dir = TARGETS[name]
        os.makedirs(dst_dir, exist_ok=True)
        for rel, src in source_files():
            dst = os.path.join(dst_dir, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True) if os.path.dirname(dst) else None
            shutil.copy2(src, dst)
            print("COPY  %-9s %s -> %s" % (name, rel, dst))
    print("—— 完成；%s" % "、".join(targets))


def main(argv=None):
    ap = argparse.ArgumentParser(description="同步大六壬技能到本地 AI 的技能目录")
    ap.add_argument("--check", action="store_true", help="只比对不写")
    ap.add_argument("--only", default="", help="只同步一个目标：workbuddy/claude/repo")
    args = ap.parse_args(argv)

    if args.only:
        if args.only not in TARGETS:
            raise SystemExit("未知目标：%s（可选 %s）" % (args.only, "/".join(TARGETS)))
        targets = [args.only]
    else:
        # 只同步「宿主已存在或仓库内固定」的目标：不在别人机器上凭空造 .workbuddy / .claude
        targets = []
        for n, d in TARGETS.items():
            host = os.path.dirname(d)
            if n == "repo" or os.path.isdir(host):
                targets.append(n)

    return do_check(targets) if args.check else (do_copy(targets) or 0)


if __name__ == "__main__":
    sys.exit(main())
