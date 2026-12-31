# -*- coding: utf-8 -*-
"""增量合并 v2：
- 军事理论：合并 B 站同济军理答案笔记、74 分实测卷的判对题与错题修正
- 国家安全教育：合并 97 分实测卷的判对题与本次错题反推/核实答案
- 大学体育：合并川大创高题库(5.8万题)与复旦体育理论题库
统一格式、按题干+题型去重、保留已有 answer_texts。
"""
import json, re, os, sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)


def norm(s):
    return re.sub(r'[\s，。、（）()“”"‘’《》〈〉【】·．\.\,\:\;；？！\?\!—\-_/↗→\[\]]', '', s or '').lower()


def clean(s):
    return re.sub(r'\s+', ' ', s or '').strip()


def convert_entry(typ, stem, opts, ans, source, verified=False, exp=''):
    stem = clean(stem)
    opts = [clean(o) for o in (opts or [])]
    ans = [clean(a) for a in ans if a is not None and clean(a) != '']
    if not stem or not ans:
        return None
    if typ == 'judge':
        conv = []
        for a in ans:
            if a in ('对', '正确', 'A', 'true', 'True', '√', '是'):
                conv.append('对')
            elif a in ('错', '错误', 'B', 'false', 'False', '×', '否'):
                conv.append('错')
            else:
                return None
        ans = list(dict.fromkeys(conv))
        opts = ['对', '错']
    letters = []
    if typ != 'fill':
        for a in ans:
            if typ == 'judge':
                letters.append('A' if a == '对' else 'B')
            else:
                found = next((chr(65 + i) for i, o in enumerate(opts) if norm(o) == norm(a)), None)
                if found is None:
                    found = next((chr(65 + i) for i, o in enumerate(opts) if norm(a) in norm(o) or norm(o) in norm(a)), None)
                letters.append(found or '?')
    item = {
        'type': typ, 'question': stem, 'options': opts,
        'answer': sorted(set(letters)) if letters else [],
        'answer_texts': ans,
        'verified': bool(verified),
        'sources': [source] if isinstance(source, str) else list(source),
    }
    if exp:
        item['explanation'] = exp[:400]
    return item


def load(path, prefix):
    d = json.load(open(path, encoding='utf-8'))
    return d['questions']


def merge_items(existing, new_list):
    # key: (type, norm(stem))
    groups = {}
    order = []
    for it in existing:
        k = (it['type'], norm(it['question']))
        if k not in groups:
            groups[k] = []
            order.append(k)
        groups[k].append(it)
    for it in new_list:
        if it is None:
            continue
        k = (it['type'], norm(it['question']))
        if k not in groups:
            groups[k] = []
            order.append(k)
        groups[k].append(it)

    out = []
    for k in order:
        lst = groups[k]
        # verified 优先，其次来源数量多、选项完整的
        lst.sort(key=lambda x: (-int(x.get('verified', False)), -len(x.get('sources', [])), -(1 if x.get('options') else 0)))
        best = lst[0]
        # 合并 sources
        sources = []
        for e in lst:
            for s in e.get('sources', []):
                if s not in sources:
                    sources.append(s)
        best['sources'] = sources[:10]
        best['verified'] = any(e.get('verified') for e in lst)
        # 若有 options 缺失，用其他条目的 options 补
        if best['type'] not in ('judge', 'fill') and not best['options']:
            for e in lst:
                if e['options']:
                    best['options'] = e['options']
                    break
        # 重新映射 answer 字母为当前 options 的字母
        if best['type'] not in ('judge', 'fill') and best['options']:
            letters = []
            for a in best['answer_texts']:
                f = next((chr(65 + i) for i, o in enumerate(best['options']) if norm(o) == norm(a)), None)
                if f is None:
                    f = next((chr(65 + i) for i, o in enumerate(best['options']) if norm(a) in norm(o) or norm(o) in norm(a)), None)
                letters.append(f or '?')
            best['answer'] = sorted(set(letters))
        out.append(best)
    return out


# ========= 1. 军事理论 =========
mil_path = os.path.join(ROOT, 'data/military-theory.json')
mil = load(mil_path, 'jsll')
mil_new = []

# 1.1 实测74分卷：判对题 verified=True；错题修正中“高置信”的标 verified=False 但标注为错题修正（仅 100分实测卷或 97分判对为 True）
jsll_74 = json.load(open(os.path.join(WS, 'jsll_74_to_100_answers.json'), encoding='utf-8'))
for x in jsll_74:
    typ = {'单选题': 'single', '多选题': 'multiple', '判断题': 'judge'}[x['type']]
    verified = (x['src'] == '上次判对')
    src = 'chaoxing-军理74分实测卷(判对题)' if verified else 'chaoxing-军理74分卷错题修正(结合题库/原文核实)'
    opts = x.get('options') if typ != 'judge' else ['对', '错']
    mil_new.append(convert_entry(typ, x['stem'], opts, x['answer_texts'], src, verified=verified))

# 1.2 B 站同济军理答案笔记（作为参考题库来源，不标实测 verified）
bili = json.load(open(os.path.join(WS, 'bili_jsll_parsed.json'), encoding='utf-8'))
for b in bili:
    ans = [a.replace('|', '').strip() for a in b['ans']]
    opts = [o.replace('|', '').strip() for o in b['opts']]
    mil_new.append(convert_entry(b['type'], b['stem'].replace('|', ''), opts, ans, 'B站-军事理论(同济大学)学习通答案笔记', verified=False))

mil_merged = merge_items(mil, mil_new)
id_prefix = 'jsll'
by_type = Counter(it['type'] for it in mil_merged)
ver_n = sum(1 for it in mil_merged if it['verified'])
mil_out = []
for i, it in enumerate(mil_merged, 1):
    it2 = {'id': f'jsll-{i:04d}'}
    it2.update(it)
    mil_out.append(it2)
json.dump({'course': '军事理论', 'count': len(mil_out), 'verified_count': ver_n, 'questions': mil_out},
          open(mil_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print('军事理论:', len(mil_out), 'verified=', ver_n, dict(by_type))


# ========= 2. 国家安全教育 =========
gja_path = os.path.join(ROOT, 'data/national-security-education.json')
gja = load(gja_path, 'gja')
gja_new = []

# 97 分实测卷中判对的 82 题（本次运行确认判对的 82 题 = 97分，错题只有 6、11、43）
gja_85 = json.load(open(os.path.join(WS, 'gja_final_85_answers.json'), encoding='utf-8'))
gja_wrong_info = json.load(open(os.path.join(WS, 'gja_final_map.json'), encoding='utf-8'))
for k, v in gja_wrong_info.items():
    n = int(k)
    if not v.get('stem'):
        continue
    typ = 'single' if v['t'] == '单选题' else ('multiple' if v['t'] == '多选题' else 'judge')
    opts = v.get('opts') if typ != 'judge' else ['对', '错']
    # 错题只有 6, 11, 43
    if n not in (6, 11, 43):
        ans = gja_85[str(n)]
        gja_new.append(convert_entry(typ, v['stem'], opts, ans, 'chaoxing-国教97分实测卷(判对题)', verified=True))

# 本次 97 分卷错题答案：11=敢于胜利、43=ABCD（已验证逻辑），6=否定我国基本经济制度（未实测先标 verified=False）
gja_new.append(convert_entry('single', gja_wrong_info['11']['stem'], gja_wrong_info['11']['opts'], ['敢于胜利'], '国教97分卷错题检索核实', verified=False))
gja_new.append(convert_entry('multiple', gja_wrong_info['43']['stem'], gja_wrong_info['43']['opts'], ['加强气候变化观测网络建设', '持续深入打好蓝天、碧水、净土保卫战', '加强与经济安全、资源安全等领域协作', '推进海绵城市建设'], '国教97分卷部分分反推(ABC得1分)', verified=True))
gja_new.append(convert_entry('single', gja_wrong_info['6']['stem'], gja_wrong_info['6']['opts'], ['否定我国基本经济制度'], '国教97分卷错题推断(未最终验证)', verified=False))

# 重考已改好交卷的 172426723 结果未知，暂不覆盖。另外 74分->100分 的国教旧修正不再更新

gja_merged = merge_items(gja, gja_new)
by_type_g = Counter(it['type'] for it in gja_merged)
ver_g = sum(1 for it in gja_merged if it['verified'])
gja_out = []
for i, it in enumerate(gja_merged, 1):
    it2 = {'id': f'gja-{i:04d}'}
    it2.update(it)
    gja_out.append(it2)
json.dump({'course': '国家安全教育', 'count': len(gja_out), 'verified_count': ver_g, 'questions': gja_out},
          open(gja_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print('国家安全教育:', len(gja_out), 'verified=', ver_g, dict(by_type_g))


# ========= 3. 大学体育 =========
pe_path = os.path.join(ROOT, 'data/physical-education.json')
pe = load(pe_path, 'ty')
pe_new = []
# 自己考的50题仍保留（来自之前 50 题 JSON 格式）
# 额外题库
pe_extra = json.load(open(os.path.join(WS, 'pe_extra_parsed.json'), encoding='utf-8'))
for q in pe_extra:
    src = q.get('src', 'EulerZhao/QuestionBank(创高体育题库)')
    pe_new.append(convert_entry(q['type'], q['stem'], q['opts'], q['ans'], src, verified=False))

pe_merged = merge_items(pe, pe_new)
by_type_p = Counter(it['type'] for it in pe_merged)
pe_out = []
for i, it in enumerate(pe_merged, 1):
    it2 = {'id': f'ty-{i:05d}'}
    it2.update(it)
    pe_out.append(it2)
json.dump({'course': '大学体育', 'count': len(pe_out), 'verified_count': sum(1 for x in pe_out if x['verified']), 'questions': pe_out},
          open(pe_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print('大学体育:', len(pe_out), dict(by_type_p))

# 更新 index.json
summary = {}
for cname, fn in [('军事理论', 'military-theory.json'), ('国家安全教育', 'national-security-education.json'), ('大学体育', 'physical-education.json')]:
    d = json.load(open(os.path.join(ROOT, 'data', fn), encoding='utf-8'))
    qs = d['questions']
    bt = dict(Counter(q['type'] for q in qs))
    summary[cname] = {'file': fn, 'total': d['count'], 'by_type': bt, 'verified': d['verified_count'], 'has_alternative_answer': sum(1 for q in qs if q.get('alternative_answers'))}
json.dump({'name': 'mooc-question-bank', 'courses': summary}, open(os.path.join(ROOT, 'data', 'index.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print(json.dumps(summary, ensure_ascii=False, indent=2))
