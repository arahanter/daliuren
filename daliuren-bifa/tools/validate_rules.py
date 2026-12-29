# -*- coding: utf-8 -*-
"""规则文件校验器。

用法：
    python3 tools/validate_rules.py data/rules_part_A.json
    python3 tools/validate_rules.py data/rules_part_A.json --expect
"""
import sys, os, json, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))

from pan import parse_file                      # noqa: E402
from engine import Engine, PREDICATES           # noqa: E402

REQUIRED = ["id", "name", "name_simp", "original", "plain", "category",
            "judge", "conditions", "evidence_note", "annotation",
            "machine_note", "needs"]
JUDGES = {"auto", "hint", "manual"}

ENTITIES = {
    "日干", "日支", "干上神", "干阴神", "支上神", "支阴神",
    "初传", "中传", "末传", "年命", "年命上神", "行年", "行年上神",
    "太岁", "太岁上神", "月将", "旬首", "旬尾", "昼贵", "夜贵",
    "贵人", "螣蛇", "朱雀", "六合", "勾陈", "青龙", "天空",
    "白虎", "太常", "玄武", "太阴", "天后",
}
ZHI = set("子丑寅卯辰巳午未申酉戌亥")
COLLECTIONS = {"三传", "四课", "四课上神", "干支上神", "六处"}

# 标准两课的已知命中（来自既有验证）
EXPECTED = {
    "cases/case_20261014_xinyou.txt": {25, 32, 37},
    "cases/case_20261019_bingyin.txt": {21, 63, 76, 79},
}
CASES = list(EXPECTED.keys())


def check_entity(v, where, errors):
    if not isinstance(v, str):
        errors.append("%s：实体应为字符串，得到 %r" % (where, v))
        return
    if v == "@":
        return
    if v in ENTITIES or v in ZHI:
        return
    errors.append("%s：未知实体「%s」" % (where, v))


def walk(node, rule_id, base, errors):
    if not isinstance(node, dict):
        errors.append("第%d法：条件节点应为对象，得到 %r" % (rule_id, node))
        return
    keys = set(node.keys())
    if keys == {"all"} or keys == {"any"}:
        if not isinstance(node[keys.pop()], list):
            errors.append("第%d法：all/any 的值必须是数组" % rule_id)
            return
        for sub in (node.get("all") or node.get("any") or []):
            walk(sub, rule_id, base, errors)
        return
    if keys == {"not"}:
        walk(node["not"], rule_id, base, errors)
        return
    if "p" not in node:
        errors.append("第%d法：叶子条件缺少 p：%r" % (rule_id, node))
        return
    pred = node["p"]
    if pred not in PREDICATES:
        errors.append("第%d法：未知谓词「%s」" % (rule_id, pred))
        return
    args = node.get("args", {})
    if not isinstance(args, dict):
        errors.append("第%d法：%s 的 args 必须是对象" % (rule_id, pred))
        return
    if pred in ("all_of", "any_of", "none_of", "count_of"):
        tgt = args.get("target")
        if tgt not in COLLECTIONS:
            errors.append("第%d法：%s 的 target「%s」不是合法集合（%s）" % (
                rule_id, pred, tgt, "/".join(sorted(COLLECTIONS))))
        if "cond" not in args:
            errors.append("第%d法：%s 缺少 cond" % (rule_id, pred))
        else:
            walk(args["cond"], rule_id, base, errors)
        for k in ("gte", "lte", "eq"):
            if k in args and not isinstance(args[k], int):
                errors.append("第%d法：%s 的 %s 应为整数" % (rule_id, pred, k))
        return
    # 检查实体参数（集合类谓词的目标位允许集合名）
    coll_target_preds = {"has_jiang", "sanxing", "xing_pairs", "jiangs_all"}
    for key in ("target", "a", "b", "base"):
        if key not in args:
            continue
        if key == "target" and pred in coll_target_preds:
            if args[key] not in COLLECTIONS:
                errors.append("第%d法：%s 的 target「%s」不是合法集合" % (
                    rule_id, pred, args[key]))
            continue
        check_entity(args[key], "第%d法 %s.%s" % (rule_id, pred, key), errors)
    if pred == "jiaoche":
        if args.get("kind") not in ("合", "三合", "害", "刑", "冲", "克", "长生", "空"):
            errors.append("第%d法：jiaoche.kind 非法：%r" % (rule_id, args.get("kind")))
    if pred == "tri_chain":
        if args.get("kind") not in ("递生", "递克"):
            errors.append("第%d法：tri_chain.kind 非法" % rule_id)
    if pred == "wx":
        if args.get("op") not in ("克", "生", "同", "被克", "被生"):
            errors.append("第%d法：wx.op 非法" % rule_id)
    if pred == "zhi":
        if args.get("op") not in ("冲", "合", "害", "刑", "破", "同"):
            errors.append("第%d法：zhi.op 非法" % rule_id)
    if pred == "kong":
        if args.get("kind", "日") not in ("日", "时", "任一"):
            errors.append("第%d法：kong.kind 非法" % rule_id)
    if pred == "stage":
        stages = set("长生 沐浴 冠带 临官 帝旺 旺 衰 病 死 墓 绝 胎 养".split())
        for s in args.get("in", []):
            if s not in stages:
                errors.append("第%d法：stage 宫名非法「%s」" % (rule_id, s))
    if pred == "shensha":
        names = set("驿马 天马 禄 昼贵 夜贵 生气 死气 月厌 天喜 火鬼 游都 病符 丧门 吊客 旬首 旬尾 月将 丁神 关神".split())
        req = args.get("name", [])
        req = req if isinstance(req, list) else [req]
        for n in req:
            if n not in names:
                errors.append("第%d法：shensha 名非法「%s」" % (rule_id, n))
    if pred == "structural":
        kinds = set("伏吟 返吟 八专 昴星 别责 遥克 连茹 退茹 连茹空 退茹空 三合局 三刑传 重审 元首 比用 涉害 伏吟有克 伏吟自任 伏吟自信".split())
        if args.get("kind") not in kinds and not str(args.get("kind", "")).startswith("三合局"):
            errors.append("第%d法：structural.kind 非法「%s」" % (rule_id, args.get("kind")))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--expect", action="store_true", help="对照标准两课已知命中")
    ap.add_argument("--strict", action="store_true", help="hint 也必须有 conditions")
    args = ap.parse_args()

    errors, warnings = [], []
    try:
        rules = json.load(open(args.file, encoding="utf-8"))
    except Exception as e:
        print("✗ JSON 解析失败：%s" % e)
        return 1
    if not isinstance(rules, list):
        print("✗ 顶层必须是数组")
        return 1
    if not rules:
        print("✗ 空文件")
        return 1

    ids = []
    for r in rules:
        rid = r.get("id")
        if not isinstance(rid, int):
            errors.append("条号不是整数：%r" % rid)
            continue
        ids.append(rid)
        for f in REQUIRED:
            if f not in r:
                errors.append("第%d法：缺字段 %s" % (rid, f))
        if r.get("judge") not in JUDGES:
            errors.append("第%d法：judge 非法 %r" % (rid, r.get("judge")))
        if r.get("judge") == "manual":
            if r.get("conditions"):
                warnings.append("第%d法：manual 条目带了 conditions（程序会忽略）" % rid)
        else:
            if not r.get("conditions"):
                errors.append("第%d法：%s 条目缺 conditions" % (rid, r.get("judge")))
            else:
                walk(r["conditions"], rid, "", errors)
        for sc in (r.get("subcases") or []):
            if "conditions" in sc and sc["conditions"]:
                walk(sc["conditions"], rid, "", errors)
        if not isinstance(r.get("needs", []), list):
            errors.append("第%d法：needs 应为数组" % rid)
        if not isinstance(r.get("category", []), list):
            errors.append("第%d法：category 应为数组" % rid)
        # 法名比对
        try:
            meta = {x["id"]: x for x in json.load(open(os.path.join(ROOT, "data", "bifa_100.json"), encoding="utf-8"))}
            m = meta.get(rid)
            if m:
                if r.get("name") != m["name"]:
                    errors.append("第%d法：name「%s」与底本「%s」不符" % (rid, r.get("name"), m["name"]))
                if r.get("name_simp") != m["name_simp"]:
                    warnings.append("第%d法：name_simp「%s」与底本「%s」不符" % (rid, r.get("name_simp"), m["name_simp"]))
        except Exception:
            pass
    dup = {i for i in ids if ids.count(i) > 1}
    if dup:
        errors.append("重复条号：%s" % sorted(dup))
    gap = [i for i in range(min(ids), max(ids) + 1) if i not in ids] if ids else []
    if gap:
        warnings.append("范围内缺条号：%s（若为分段文件属正常）" % gap)

    print("读取 %s：%d 条" % (os.path.basename(args.file), len(rules)))
    if errors:
        print("\n✗ %d 个错误：" % len(errors))
        for e in errors:
            print("  -", e)
    if warnings:
        print("\n⚠ %d 个提醒：" % len(warnings))
        for w in warnings:
            print("  -", w)

    # 跑标准两课
    pans = {}
    for c in CASES:
        pans[c] = parse_file(os.path.join(ROOT, c))
    print("\n标准课命中情况（auto=命中 / hint=提示 / ·=未命中 / m=人工）：")
    for r in rules:
        rid = r.get("id")
        if r.get("judge") == "manual":
            print("  %3d %-8s m" % (rid, "manual"))
            continue
        eng = Engine(pans[CASES[0]])
        try:
            ok1, _ = eng.eval(r["conditions"])
        except Exception as e:
            errors.append("第%d法：在第一课求值异常 %s" % (rid, e))
            ok1 = False
        eng = Engine(pans[CASES[1]])
        try:
            ok2, _ = eng.eval(r["conditions"])
        except Exception as e:
            errors.append("第%d法：在第二课求值异常 %s" % (rid, e))
            ok2 = False
        mark = lambda ok: ("auto" if r.get("judge") == "auto" else "hint") if ok else "·"
        print("  %3d %-14s 20261014=%-4s 20261019=%-4s" % (rid, r.get("name", "")[:14], mark(ok1), mark(ok2)))
        if args.expect:
            for i, (c, ok) in enumerate([(CASES[0], ok1), (CASES[1], ok2)]):
                exp = EXPECTED[c]
                if rid in exp and not ok and r.get("judge") == "auto":
                    errors.append("第%d法：标准课 %s 应命中但未命中" % (rid, c))
                if rid not in exp and ok and r.get("judge") == "auto":
                    warnings.append("第%d法：标准课 %s 意外命中（请复核是否过宽）" % (rid, c))

    if errors:
        print("\n结果：✗ 未通过（%d 错）" % len(errors))
        return 1
    print("\n结果：✓ 通过校验")
    return 0


if __name__ == "__main__":
    sys.exit(main())
