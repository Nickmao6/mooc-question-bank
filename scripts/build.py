# -*- coding: utf-8 -*-
"""合并多个来源的题库，统一格式、按题干+题型去重、选项乱序归一化。
输出到 data/ 目录。
"""
import json, re, os
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)


def norm(s):
    return re.sub(r'[\s，。、（）()“”"‘’《》〈〉【】·．\.\,\:\;；？！\?\!—\-_/↗→\[\]]', '', s or '')


def clean_stem(s):
    return re.sub(r'\s+', ' ', s or '').strip()


pool = defaultdict(list)
JSLL = '军事理论'
GJA = '国家安全教育'


def add(course, typ, stem, opts, ans_texts, src, verified=False, explanation=''):
    stem = clean_stem(stem)
    stem = re.sub(r'^【(单选题|多选题|判断题|填空题)】', '', stem).strip()
    stem = stem.replace('( )', '（）').replace('(  )', '（）')
    if not stem:
        return
    ans_texts = [clean_stem(str(a)) for a in ans_texts if a is not None and clean_stem(str(a)) != '']
    if not ans_texts:
        return
    if typ == 'judge':
        conv = []
        for a in ans_texts:
            if a in ('对', '正确', 'A', 'true', 'True', '√', '是'):
                conv.append('对')
            elif a in ('错', '错误', 'B', 'false', 'False', '×', '否'):
                conv.append('错')
            else:
                return
        ans_texts = list(dict.fromkeys(conv))
        opts = ['对', '错']
    pool[(course, typ, norm(stem))].append({
        'stem': stem, 'options': opts or [], 'answer_texts': ans_texts,
        'source': src, 'verified': verified, 'explanation': explanation or ''
    })


# 1. 实测满分 / 高分卷中的已验证题目
mil100 = json.load(open(os.path.join(WS, '军事理论题库查询/military_100_verified.json'), encoding='utf-8'))
for x in mil100:
    typ = 'single' if '单选' in x['type'] else ('multiple' if '多选' in x['type'] else 'judge')
    opts = [x['options'][k] for k in sorted(x['options'].keys())]
    add(JSLL, typ, x['stem'], opts, x['answer_texts'], 'chaoxing-100分实测卷', True)

er = json.load(open(os.path.join(WS, '军事理论题库查询/exam_result_clean.json'), encoding='utf-8'))
for x in er:
    full = 2.0 if '多选' in x['type'] else 1.0
    if float(x['score']) == full:
        typ = 'single' if '单选' in x['type'] else ('multiple' if '多选' in x['type'] else 'judge')
        om = {}
        for o in x['opts']:
            m = re.match(r'^([A-D])\.\s*(.*)$', o.strip())
            if m:
                om[m.group(1)] = m.group(2).strip()
        ans_t = [x['myAns']] if x['myAns'] in ('对', '错') else [om[c] for c in x['myAns'] if c in om]
        opts = [om[k] for k in sorted(om.keys())]
        add(JSLL, typ, x['stem'], opts, ans_t, 'chaoxing-93分卷中答对题', True)

gja_ans = json.load(open(os.path.join(WS, '国家安全教育题库查询/exam_answers.json'), encoding='utf-8'))
wrong_first = {5, 55, 63}
for x in gja_ans:
    if x['num'] in wrong_first:
        continue
    typ = 'single' if x['type'] == '单选题' else ('multiple' if x['type'] == '多选题' else 'judge')
    add(GJA, typ, x['stem'], None, x['answer_texts'], 'chaoxing-96分实测卷中答对题', True)
add(GJA, 'judge', next(x['stem'] for x in gja_ans if x['num'] == 63), None, ['对'], 'chaoxing-96分卷反推(选错判错)', True)
add(GJA, 'multiple', next(x['stem'] for x in gja_ans if x['num'] == 55), None,
    ['跨境生态环境治理问题', '应对全球气候变暖'], '教材定义推断(未实测)', False)

# 2. 军事理论 GitHub 题库
ucas = json.load(open(os.path.join(WS, '军事理论题库查询/军事理论同济题库.json'), encoding='utf-8'))
tmap_c = {'单选题': 'single', '多选题': 'multiple', '判断题': 'judge'}
for k, v in ucas.items():
    q = v['question']
    m = re.match(r'^【(单选题|多选题|判断题)】(.*)$', q, re.S)
    if not m:
        continue
    typ = tmap_c[m.group(1)]
    a = v['answer']
    ans = a if isinstance(a, list) else [a]
    add(JSLL, typ, m.group(2), v.get('options') or [], ans, 'Littlefish12138/UCAS_Mooc_Helper(425题)', False)

mega = json.load(open(os.path.join(WS, '军事理论题库查询/other-repos/mega-questions.json'), encoding='utf-8'))['questions']
for q in mega:
    typ = tmap_c.get(q['type'])
    if not typ:
        continue
    if typ == 'judge':
        ans = [q['answer']]
    else:
        opts = q.get('options') or []
        ans = [opts[ord(c) - 65] for c in q['answer'] if isinstance(c, str) and 0 <= ord(c) - 65 < len(opts)]
    add(JSLL, typ, q['prompt'], q.get('options'), ans, 'megumikato0928(685题)', False)

xtext = open(os.path.join(WS, '军事理论题库查询/other-repos/xiaoyu-questions.js'), encoding='utf-8').read()
m = re.search(r'window\.QUESTION_BANK\s*=\s*(\{.*\})', xtext, re.S)
xd = json.loads(m.group(1))['items']
tmap = {'single': 'single', 'multi': 'multiple', 'judge': 'judge'}
for q in xd:
    typ = tmap.get(q['t'])
    if not typ:
        continue
    omap = {k: v for k, v in q.get('o', [])}
    ans = q['a'] if typ == 'judge' else [omap.get(c, c) for c in q['a']]
    add(JSLL, typ, q['q'], [v for k, v in q.get('o', [])], ans, 'xiaoyuiiii/junshi-quiz(270题)', False)

nt = open(os.path.join(WS, '军事理论题库查询/other-repos/namdz-data.ts'), encoding='utf-8', errors='ignore').read()
pat = r"\{\s*id:\s*'[^']+',\s*type:\s*QuestionType\.(Single|Multi),\s*content:\s*'((?:[^'\\]|\\.)*)',\s*options:\s*opts\((.*?)\),\s*answer:\s*(\[[^\]]*\]|'[A-Z]'),(?:\s*explanation:\s*'((?:[^'\\]|\\.)*)')?"
for typ_s, content_s, opt_s, ans_s, exp_s in re.findall(pat, nt, re.S):
    content = content_s.replace("\\'", "'")
    opts = [o.replace("\\'", "'") for o in re.findall(r"'((?:[^'\\]|\\.)*)'", opt_s)]
    letters = re.findall(r"'([A-Z])'", ans_s)
    ans = [opts[ord(c) - 65] for c in letters if 0 <= ord(c) - 65 < len(opts)]
    add(JSLL, 'single' if typ_s == 'Single' else 'multiple', content, opts, ans,
        'namdz3882-svg/czk-', False, (exp_s or '').replace("\\'", "'"))

# 3. 国家安全教育 GitHub 题库
dec = json.JSONDecoder()
tx = open(os.path.join(WS, '国家安全教育题库查询/xigai-768-index.html'), encoding='utf-8', errors='ignore').read()
bx, _ = dec.raw_decode(tx[tx.find('const bank='):].split('=', 1)[1].strip())
for q in bx:
    qt = q['type']
    typ = 'single' if '单选' in qt else ('multiple' if '多选' in qt else 'judge')
    if typ == 'judge':
        a = q['answer']
        ans = ['对'] if a in ('对', '正确', 'A') else ['错']
    else:
        ans = [q['options'].get(c, '') for c in q['answer']]
    add(GJA, typ, q['question'], list((q.get('options') or {}).values()), ans, 'steveyang137/xigai-768(768题)', False, q.get('explanation', ''))

tm = open(os.path.join(WS, '国家安全教育题库查询/markgame-index.html'), encoding='utf-8', errors='ignore').read()
bm, _ = dec.raw_decode(tm[tm.find('window.__QUESTIONS__ = '):].split('=', 1)[1].strip())
for q in bm:
    if q['type'] == 'tf':
        add(GJA, 'judge', q['stem'], None, ['对'] if q['answer'][0] else ['错'],
            '3255887827-cmd/markgame(412题)', False, q.get('explanation') or '')
    else:
        opts = q.get('options') or []
        ans = [opts[ord(c) - 65] for c in q['answer'] if isinstance(c, str) and 0 <= ord(c) - 65 < len(opts)]
        add(GJA, 'single' if q['type'] == 'single' else 'multiple', q['stem'], opts, ans,
            '3255887827-cmd/markgame(412题)', False, q.get('explanation') or '')

msd = json.load(open(os.path.join(WS, '国家安全教育题库查询/msd-data/gjaq-ALL.json'), encoding='utf-8'))
for q in msd:
    typ = {'单选': 'single', '多选': 'multiple', '判断': 'judge'}.get(q['type'])
    if not typ:
        continue
    opts = q.get('opts') or []
    if typ == 'judge':
        a = q['ans']
        if a == 'A' and opts and opts[0] in ('正确', '对'):
            ans = ['对']
        elif a == 'B' and len(opts) > 1 and opts[1] in ('错误', '错'):
            ans = ['错']
        elif a in ('正确', '对', '错误', '错'):
            ans = [a]
        else:
            continue
    else:
        ans = [opts[ord(c) - 65] for c in q['ans'] if 0 <= ord(c) - 65 < len(opts)]
    add(GJA, typ, q['stem'], opts, ans, 'MSD-lang/national-security-quiz(300题)', False, q.get('exp', ''))

qp = json.load(open(os.path.join(WS, '国家安全教育题库查询/quizplatform-course.json'), encoding='utf-8'))['courses'][0]['questions']
for q in qp:
    opts_obj = q.get('options') or []
    opts = [o['text'] for o in opts_obj] if (opts_obj and isinstance(opts_obj[0], dict)) else opts_obj
    ans = q['answer'] if isinstance(q['answer'], list) else [q['answer']]
    typ = 'multiple' if len(ans) > 1 else 'single'
    if set(opts) <= {'对', '错'} or set(opts) <= {'正确', '错误'}:
        typ = 'judge'
    add(GJA, typ, q['stem'], opts, ans, '73mtq/quiz-platform(290题)', False, q.get('explanation', '')[:300])

faa = json.load(open(os.path.join(WS, '国家安全教育题库查询/candidate2/faa-question_bank.json'), encoding='utf-8'))['questions']
for q in faa:
    qt = q['question_type']
    opts_map = q.get('options') or {}
    if qt == '填空题':
        add(GJA, 'fill', q['question_text'], None, [q['answer']], 'LiemRenyD/faa(457题)', False, q.get('analysis', ''))
    elif qt == '判断题':
        ans_txt = opts_map.get(q['answer'], q['answer'])
        add(GJA, 'judge', q['question_text'], None, [ans_txt], 'LiemRenyD/faa(457题)', False, q.get('analysis', ''))
    elif qt == '多选题':
        ans = [opts_map.get(c, '') for c in q['answer']]
        add(GJA, 'multiple', q['question_text'], [opts_map[k] for k in sorted(opts_map)], ans,
            'LiemRenyD/faa(457题)', False, q.get('analysis', ''))

hwj = open(os.path.join(WS, '国家安全教育题库查询/hwj-README.md'), encoding='utf-8').read()
cur_stem = cur_ans = section_type = None
cur_opts = {}


def flush_hwj():
    global cur_stem, cur_ans, cur_opts
    if cur_stem and cur_ans:
        if section_type == 'judge':
            add(GJA, 'judge', cur_stem, None, ['对' if cur_ans.strip() == 'A' else '错'], 'hwj12345hwj/-', False)
        else:
            opts = [cur_opts[k] for k in sorted(cur_opts.keys())]
            ans = [cur_opts.get(c, '') for c in cur_ans.strip()]
            add(GJA, section_type, cur_stem, opts, ans, 'hwj12345hwj/-', False)
    cur_stem = cur_ans = None
    cur_opts = {}


for line in hwj.split('\n'):
    s = line.strip()
    if '单选题部分' in s:
        flush_hwj(); section_type = 'single'; continue
    if '多选题部分' in s:
        flush_hwj(); section_type = 'multiple'; continue
    if '判断题部分' in s:
        flush_hwj(); section_type = 'judge'; continue
    m = re.match(r'^(\d+)\.(.+?)([A-D]{1,4})$', s)
    if m and section_type:
        flush_hwj()
        cur_stem, cur_ans = m.group(2), m.group(3)
        continue
    m2 = re.match(r'^•\s*([A-D])\.(.*)$', s)
    if m2 and cur_stem:
        cur_opts[m2.group(1)] = m2.group(2).strip()
flush_hwj()


def answer_key(ans_texts):
    return tuple(sorted(norm(a) for a in ans_texts))


merged_by_course = {JSLL: [], GJA: []}
stats = {JSLL: Counter(), GJA: Counter()}

for (course, typ, nstem), entries in pool.items():
    groups = defaultdict(list)
    for e in entries:
        groups[answer_key(e['answer_texts'])].append(e)
    best_key = None
    best_score = (-1, -1)
    for k, lst in groups.items():
        vcnt = sum(1 for e in lst if e['verified'])
        score = (1 if vcnt > 0 else 0, len(lst))
        if score > best_score:
            best_score = score
            best_key = k
    best_list = groups[best_key]
    ver = [e for e in entries if e['verified']]
    rep_pool = ver if ver else best_list
    stem = max((e['stem'] for e in rep_pool), key=len)
    opts = []
    if typ != 'judge':
        with_opts = [e for e in rep_pool if e['options']] or [e for e in entries if e['options']]
        if with_opts:
            opts = with_opts[0]['options']
    ans_texts = best_list[0]['answer_texts']
    letters = []
    for a in ans_texts:
        if typ == 'judge':
            letters.append('A' if a == '对' else 'B')
        else:
            found = next((chr(65 + i) for i, o in enumerate(opts) if norm(o) == norm(a)), None)
            if found is None:
                found = next((chr(65 + i) for i, o in enumerate(opts) if norm(a) in norm(o) or norm(o) in norm(a)), None)
            letters.append(found or '?')
    conflict = []
    for k, lst in groups.items():
        if k != best_key:
            conflict.append({'answer_texts': lst[0]['answer_texts'], 'count': len(lst),
                             'sources': list(dict.fromkeys(e['source'] for e in lst))[:3]})
    sources = []
    for e in entries:
        if e['source'] not in sources:
            sources.append(e['source'])
    exp = next((e['explanation'] for e in entries if e['explanation']), '')
    item = {
        'type': typ, 'question': stem, 'options': opts,
        'answer': sorted(letters, key=lambda x: x),
        'answer_texts': sorted(ans_texts, key=lambda a: a),
        'verified': any(e['verified'] for e in best_list),
        'sources': sources,
    }
    if exp:
        item['explanation'] = exp[:500]
    if conflict:
        item['alternative_answers'] = conflict
    merged_by_course[course].append(item)
    stats[course][typ] += 1

files = {JSLL: 'military-theory.json', GJA: 'national-security-education.json'}
summary = {}
for course, items in merged_by_course.items():
    items.sort(key=lambda x: ({'single': 0, 'multiple': 1, 'judge': 2, 'fill': 3}[x['type']], norm(x['question'])))
    for idx, it in enumerate(items):
        it2 = {'id': ('jsll-' if course == JSLL else 'gja-') + f'{idx + 1:04d}'}
        it2.update(it)
        items[idx] = it2
    ver_n = sum(1 for x in items if x['verified'])
    conf_n = sum(1 for x in items if x.get('alternative_answers'))
    summary[course] = {'file': files[course], 'total': len(items), 'by_type': dict(stats[course]),
                       'verified': ver_n, 'has_alternative_answer': conf_n}
    with open(os.path.join(ROOT, 'data', files[course]), 'w', encoding='utf-8') as f:
        json.dump({'course': course, 'count': len(items), 'verified_count': ver_n, 'questions': items},
                  f, ensure_ascii=False, indent=2)

with open(os.path.join(ROOT, 'data', 'index.json'), 'w', encoding='utf-8') as f:
    json.dump({'name': 'mooc-question-bank', 'courses': summary}, f, ensure_ascii=False, indent=2)

print(json.dumps(summary, ensure_ascii=False, indent=2))
