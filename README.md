# 超星题库融合：军事理论 · 国家安全教育 · 大学体育

把 GitHub 上多个公开题库 **合并、去重、统一格式**，并混入 **超星实测考试已判对的题目答案**（含 100 分满分卷）。
特别处理了一个超星的坑：**同一道题每次组卷选项顺序会随机打乱**，所以本仓库给每道题同时存了 `answer`（标准字母）和 `answer_texts`（选项文字），查询时按选项文字映射回当前页面的字母。

## 收录情况

| 课程 | 文件 | 总题数 | 单选 | 多选 | 判断 | 填空 | 实测验证题数 |
|---|---|---|---|---|---|---|---|
| 军事理论（同济版等） | `data/military-theory.json` | **1802** | 675 | 535 | 592 | 0 | **128** |
| 国家安全教育 | `data/national-security-education.json` | **2350** | 990 | 654 | 501 | 205 | **138** |
| 大学体育 | `data/physical-education.json` | **8746** | 765 | 23 | 7948 | 10 | 0 |

## 数据来源与版权致谢

融合了以下来源的公开仓库数据，感谢原作者整理：

- **军事理论**
  - [Littlefish12138/UCAS_Mooc_Helper](https://github.com/Littlefish12138/UCAS_Mooc_Helper)（425 题）
  - [megumikato0928/megumikato0928.github.io](https://github.com/megumikato0928/megumikato0928.github.io)（685 题带解析）
  - [xiaoyuiiii/junshi-quiz](https://github.com/xiaoyuiiii/junshi-quiz)（270 题）
  - [namdz3882-svg/czk-](https://github.com/namdz3882-svg/czk-)（单选/多选）
  - 超星军事理论（同济大学版）实测卷：93 分卷（判对题）+ **100 分满分卷** + 另一套 74 分实测卷（61 道判对题 + 24 道错题修正核实答案）
  - B 站公开专栏《军事理论（同济大学）学习通》章节答案笔记（11.1—20.10 与 4.1—10.2 部分，约 200 道同济题库原题解析合并）
- **国家安全教育**
  - [steveyang137/xigai-768](https://github.com/steveyang137/xigai-768)（768 题带解析）
  - [3255887827-cmd/markgame](https://github.com/3255887827-cmd/markgame)（412 题）
  - [MSD-lang/national-security-quiz](https://github.com/MSD-lang/national-security-quiz)（300 题）
  - [73mtq/quiz-platform](https://github.com/73mtq/quiz-platform)（290 题带解析）
  - [LiemRenyD/faa](https://github.com/LiemRenyD/faa)（457 题，含填空与解析）
  - [hwj12345hwj/-](https://github.com/hwj12345hwj/-)（国家安全教育答案 50 题）
  - 超星国家安全教育实测卷：96 分卷中判对的 82 题 + 错题得分反推 1 题（标记 `verified: true`）
- **大学体育**
  - [EulerZhao/QuestionBank](https://github.com/EulerZhao/QuestionBank)（创高体育理论考试总题库，优先采用"标准答案"字段，去重后合并 8000+ 道体育基础/运动知识题）
  - [KevinWang15/fdty](https://github.com/KevinWang15/fdty)（复旦体育理论考试题库，5700+ 道判断题去重合并）
  - 超星《大学体育1》网课考试（2026-2027 第一学期）50 题作答存档（20 单选 + 10 多选 + 10 填空 + 10 判断，含太极拳动作要领、运动健康基础理论题；选择题答案已从服务器回查确认保存）

## 数据格式

每道题统一为：

```json
{
  "id": "jsll-0001",
  "type": "single | multiple | judge | fill",
  "question": "题干",
  "options": ["选项A文字", "选项B文字", "..."],
  "answer": ["B"],
  "answer_texts": ["正确选项的文字"],
  "verified": true,
  "sources": ["来源1", "来源2"],
  "explanation": "部分题目有解析",
  "alternative_answers": [
    { "answer_texts": ["其他来源给出的不同答案"], "count": 1, "sources": ["..."] }
  ]
}
```

- `verified: true`：这道题的答案在超星真实考试里判对了（或有 100 分满分卷背书）。
- `answer`：当 `options` 为完整选项列表时的字母；**超星选项会乱序，答题时请优先用 `answer_texts` 或 `query.py --opts` 匹配当前页面的选项**。
- `alternative_answers`：不同题库答案冲突时保留分歧，方便复核（本次合并中军事理论 10 题、国家安全教育 16 题存在分歧）。

## 查询工具

### 1. 命令行（Python 3，零依赖）

```bash
# 关键字搜索
python query.py 显露了信息化战争

# 带当前页面的乱序选项查询（强烈推荐，直接告诉你页面上该点哪个字母）
python query.py "显露了信息化战争的雏形" --opts "海湾战争,阿富汗战争,伊拉克战争,科索沃战争"

# 批量查询（JSON 数组，每项 {"stem": "...", "options": ["A. ...", ...]}）
python query.py --batch exam.json
```

### 2. 网页版（离线可用）

- 直接双击 `index.html`，点「离线导入题库 JSON」选 `data/` 下的两个 `.json` 文件即可用；
- 或在仓库根目录运行 `python -m http.server 8000`，浏览器打开 `http://localhost:8000` 自动加载题库。
- 支持「选项乱序自动换算」：把当前屏幕上的选项按顺序粘贴进去，自动算出应该点的字母。

## 合并脚本

`scripts/build.py` 为合并脚本（依赖合并者本地工作目录中的原始下载文件，仅作合并流程留档）。

## 声明

仅供学习复习与交流使用，请遵守所在学校的考试纪律。题库答案不保证 100% 正确，实测验证标记仅代表在特定考卷中被判对。
