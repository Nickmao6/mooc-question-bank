#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""题库查询 / 在线答题辅助（纯本地 JSON，无需联网）。

用法：
  # 1. 关键字搜题
  python query.py 显露了信息化战争
  python query.py --course 国家安全教育 总体国家安全观

  # 2. 带选项查答案（自动处理超星选项乱序！强烈建议用这个）
  python query.py --opts "海湾战争,科索沃战争,阿富汗战争,伊拉克战争" 显露了信息化战争的雏形

  # 3. 从 JSON 文件批量查（格式：[{"stem": "...", "options": ["A. ...", "B. ..."]}, ...]）
  python query.py --batch exam.json
"""
import json, re, os, sys, argparse

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(ROOT, 'data')

FILE_ALIAS = {
    '军事理论': 'military-theory.json', 'jsll': 'military-theory.json',
    '国家安全教育': 'national-security-education.json', 'gja': 'national-security-education.json',
    '大学体育': 'physical-education.json', 'ty': 'physical-education.json',
}


def norm(s):
    return re.sub(r'[\s，。、（）()“”"‘’《》〈〉【】·．\.\,\:\;；？！\?\!—\-_/↗→\[\]]', '', s or '').lower()


def load_courses(which=None):
    idx = json.load(open(os.path.join(DATA_DIR, 'index.json'), encoding='utf-8'))
    out = []
    for cname, info in idx['courses'].items():
        if which and which not in (cname, info['file']):
            if which != cname[:4]:
                continue
        data = json.load(open(os.path.join(DATA_DIR, info['file']), encoding='utf-8'))
        out.append((cname, data['questions']))
    return out


def find_best(stem, courses):
    ns = norm(stem)
    exact, fuzzy = [], []
    for cname, qs in courses:
        for q in qs:
            nq = norm(q['question'])
            if nq == ns:
                exact.append((cname, q))
            elif len(ns) >= 8 and (ns in nq or nq in ns):
                fuzzy.append((cname, q))
    if exact:
        return exact, 'exact'
    fuzzy.sort(key=lambda x: -sum(x[0][0] == x[0][0] for _ in [0]))  # keep order
    return fuzzy[:5], 'fuzzy'


def map_options_to_letters(q, given_opts):
    """根据用户当前页面上的选项顺序（可能乱序），返回正确答案在当前页面的字母。"""
    opts = []
    for i, o in enumerate(given_opts):
        m = re.match(r'^\s*([A-H])[\.、\s]\s*(.*)$', o)
        opts.append(m.group(2) if m else o)
    if q['type'] == 'judge':
        # 判断题按文本映射
        want = q['answer_texts'][0]
        target = '对' if want in ('对', '正确', 'A') else '错'
        for i, o in enumerate(opts):
            if o.strip().startswith(target):
                return chr(65 + i), [opts[i]]
        return q['answer'][0] if q.get('answer') else '?', [target]
    letters, texts = [], []
    for a in q['answer_texts']:
        hit = next((i for i, o in enumerate(opts) if norm(o) == norm(a)), None)
        if hit is None:
            hit = next((i for i, o in enumerate(opts) if norm(a) in norm(o) or norm(o) in norm(a)), None)
        if hit is not None:
            letters.append(chr(65 + hit))
            texts.append(opts[hit])
        else:
            texts.append(a)
    return ''.join(sorted(set(letters))) or '?', texts


def print_result(cname, q, given_opts=None):
    tag = '[实测验证✓]' if q.get('verified') else '[题库参考]'
    tname = {'single': '单选', 'multiple': '多选', 'judge': '判断', 'fill': '填空'}.get(q['type'], q['type'])
    print(f"\n{tag} ({cname} · {tname}) {q['question'][:100]}")
    if given_opts:
        letter, texts = map_options_to_letters(q, given_opts)
        print(f"  ★ 你当前页面应选: {letter}  ->  {' / '.join(texts)}")
        print(f"  （注意：页面字母可能与题库标准字母不同，以上按你传入的选项顺序计算）")
    else:
        print(f"  标准答案字母: {''.join(q.get('answer', []))}   答案内容: {' / '.join(q['answer_texts'])}")
    if q.get('alternative_answers'):
        print('  ⚠ 其他来源有分歧的答案:')
        for alt in q['alternative_answers'][:2]:
            print(f"     - {' / '.join(alt['answer_texts'])}  ({', '.join(alt['sources'])})")
    if q.get('explanation'):
        print(f"  解析: {q['explanation'][:160]}")


def main():
    ap = argparse.ArgumentParser(description='军事理论 & 国家安全教育 & 大学体育 题库查询')
    ap.add_argument('keyword', nargs='?', help='题干关键词（支持部分匹配）')
    ap.add_argument('--course', '-c', default=None, help='限定课程：军事理论 / 国家安全教育')
    ap.add_argument('--opts', '-o', default=None, help='当前页面选项，逗号分隔，按页面显示顺序填，如 "A. ..." 或直接文字')
    ap.add_argument('--batch', '-b', default=None, help='批量查询 JSON 文件')
    args = ap.parse_args()

    if args.batch:
        items = json.load(open(args.batch, encoding='utf-8'))
        courses = load_courses(args.course)
        found = 0
        for it in items:
            hits, kind = find_best(it['stem'], courses)
            if hits:
                found += 1
                print_result(hits[0][0], hits[0][1], it.get('options'))
            else:
                print(f"\n[未命中] {it['stem'][:80]}")
        print(f"\n共 {len(items)} 题，命中 {found} 题")
        return

    if not args.keyword:
        ap.print_help()
        return

    courses = load_courses(args.course)
    opts = args.opts.split(',') if args.opts else None
    hits, kind = find_best(args.keyword, courses)
    if not hits:
        kw = norm(args.keyword)
        for cname, qs in courses:
            for q in qs:
                nq = norm(q['question'])
                if all(k in nq for k in kw.split(' ')[:3] if len(k) >= 2) and kw[:6] in nq:
                    hits.append((cname, q))
                    if len(hits) >= 5:
                        break
            if len(hits) >= 5:
                break
    print(f"匹配方式: {kind}, 命中 {len(hits)} 条")
    for cname, q in hits[:5]:
        print_result(cname, q, opts)


if __name__ == '__main__':
    main()
