# -*- coding: utf-8 -*-
"""采集上海海洋大学 lab.shou.edu.cn 考试页题库。

用法:
  py shou_exam_collect.py --html exam.html
  py shou_exam_collect.py --url "https://.../web/exam.do?examid=..." --cookie "JSESSIONID=..."
输出: shou_exam_bank.json / .csv / .md
"""
import argparse
import csv
import json
import re
import ssl
import urllib.request

from lxml import html as LH

TYPE_NAMES = {'1': '单选题', '2': '多选题', '3': '判断题'}
ANS_TEXT = {'T': '对', 'F': '错', '对': '对', '错': '错'}


def fetch(url, cookie):
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    headers = {'User-Agent': 'Mozilla/5.0'}
    if cookie:
        headers['Cookie'] = cookie
    req = urllib.request.Request(url, headers=headers)
    return urllib.request.urlopen(req, context=ctx, timeout=30).read().decode('utf-8', 'replace')


def clean(s):
    return re.sub(r'\s+', ' ', s or '').strip()


def parse_exam(html_text, source_url=''):
    doc = LH.fromstring(html_text)
    exam_el = doc.xpath('//input[@id="examId"]')
    exam_id = exam_el[0].get('value') if exam_el else ''

    questions = []
    for li in doc.xpath('//*[@id="exam_content"]//li[@qid]'):
        qid = li.get('qid')
        qtype = li.get('qtype') or ''
        qanswer = (li.get('qanswer') or '').strip()

        p = li.xpath('./p')
        qtext = clean(p[0].text_content()) if p else ''
        m = re.match(r'^(\d+)\s*[:：]\s*(.*)$', qtext)
        if m:
            no = int(m.group(1))
            stem = m.group(2).strip()
        else:
            no = len(questions) + 1
            stem = qtext

        options = []
        for opt in li.xpath('.//div[contains(@class,"itemoption")]'):
            inp = opt.xpath('.//input')
            if not inp:
                continue
            span = opt.xpath('.//span')
            options.append({
                'value': inp[0].get('value') or '',
                'text': clean(span[0].text_content()) if span else '',
            })

        answer_text = ''
        explanation = ''
        for i in li.xpath('.//i'):
            t = clean(i.text_content())
            if '正确答案' not in t:
                continue
            mm = re.search(r'正确答案[：:]\s*(.*?)。?\s*解析[：:]?\s*(.*)$', t)
            if mm:
                answer_text = mm.group(1).strip()
                explanation = mm.group(2).strip()
            break

        if not qanswer:
            qanswer = answer_text

        questions.append({
            'no': no,
            'id': qid,
            'type': qtype,
            'type_name': TYPE_NAMES.get(qtype, qtype),
            'question': stem,
            'options': options,
            'answer': qanswer,
            'answer_text': ANS_TEXT.get(qanswer, answer_text or qanswer),
            'explanation': explanation if explanation and explanation not in ('null', '.', '。') else '',
            'exam_id': exam_id,
            'source_url': source_url,
        })

    questions.sort(key=lambda q: (q['type'], q['no']))
    return exam_id, questions


def option_line(q):
    return ' | '.join(f"{o['value']}. {o['text']}" for o in q['options'])


def export(questions, exam_id, out_prefix):
    with open(out_prefix + '.json', 'w', encoding='utf-8') as f:
        json.dump({'exam_id': exam_id, 'count': len(questions), 'questions': questions},
                  f, ensure_ascii=False, indent=2)

    with open(out_prefix + '.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['题号', '题型', '题干', '选项', '正确答案', '解析', '题目ID', '考试ID'])
        for q in questions:
            w.writerow([q['no'], q['type_name'], q['question'], option_line(q),
                        q['answer_text'], q['explanation'], q['id'], q['exam_id']])

    with open(out_prefix + '.md', 'w', encoding='utf-8') as f:
        f.write(f'# 考试题库（{exam_id}）\n\n')
        f.write(f'共 {len(questions)} 题。\n\n')
        current = None
        for q in questions:
            if q['type_name'] != current:
                current = q['type_name']
                f.write(f'## {current}\n\n')
            f.write(f"### {q['no']}. {q['question']}\n\n")
            for o in q['options']:
                f.write(f"- {o['text']}\n")
            f.write(f"\n**答案：{q['answer_text']}**（{q['answer']}）\n\n")
            if q['explanation']:
                f.write(f"**解析：** {q['explanation']}\n\n")
            f.write('---\n\n')
    print('wrote', out_prefix + '.json/.csv/.md')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--html', default='', help='本地保存的考试页 HTML')
    ap.add_argument('--url', default='', help='考试页 URL')
    ap.add_argument('--cookie', default='', help='Cookie 头，例如 JSESSIONID=...')
    ap.add_argument('--out', default='shou_exam_bank', help='输出文件前缀')
    args = ap.parse_args()

    if args.html:
        html_text = open(args.html, encoding='utf-8').read()
        source_url = ''
    elif args.url:
        html_text = fetch(args.url, args.cookie)
        source_url = args.url
    else:
        raise SystemExit('需要 --html 或 --url')

    exam_id, questions = parse_exam(html_text, source_url)
    by_type = {}
    for q in questions:
        by_type[q['type_name']] = by_type.get(q['type_name'], 0) + 1
    print('exam_id:', exam_id)
    print('total:', len(questions), by_type)
    export(questions, exam_id, args.out)


if __name__ == '__main__':
    main()
