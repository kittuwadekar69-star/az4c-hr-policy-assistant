"""Evidence-grounded HR policy assistant using section-aware lexical retrieval.

The implementation intentionally needs no external model or network connection. It reads
HANDBOOK_PATH at runtime so it also works with the evaluator's unseen handbook.
"""
from __future__ import annotations
import os, re, math
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
STOP = set('a an the and or but if then than is are was were be been being do does did can could would should may might must will what when where why how who whom which whose i me my mine we our you your yours he she they it this that these those get gets got have has had to of for in on at by from with about into per each every any all much many long much please tell give explain company employee employees handbook policy section'.split())
ALIASES = {
    'leaves':'leave','days':'day','weeks':'week','months':'month','years':'year','hours':'hour',
    'wfh':'home','wfo':'office','workhome':'home','workfromhome':'home','annual':'yearly',
    'vacation':'leave','holiday':'leave','holidays':'leave','salary':'pay','wage':'pay',
    'reimburse':'expense','reimbursement':'expense','reimbursements':'expense','claim':'expense',
    'parents':'parent','children':'child','kids':'child','maternity':'maternity','paternity':'paternity',
    'gym':'gym','remote':'home','telework':'home','notice':'notice','resign':'leaving','resignation':'leaving',
    'manager':'manager','managers':'manager','workers':'employee','staff':'employee','workers':'employee',
}

def handbook_path() -> Path:
    return Path(os.environ.get('HANDBOOK_PATH') or ROOT / 'data' / 'handbook.md')

def load_handbook() -> str:
    path = handbook_path()
    if not path.exists():
        raise FileNotFoundError(f'{path} not found: run python data/generate.py --me <your email> first')
    return path.read_text(encoding='utf-8')

def _tokens(text: str) -> list[str]:
    raw = re.findall(r'[a-z]+\d+[a-z0-9]*|[a-zA-Z]+|\d+(?:[.,]\d+)*', text.lower())
    out=[]
    for t in raw:
        t=t.replace(',', '')
        if t in STOP: continue
        if t in ALIASES: t=ALIASES[t]
        elif len(t)>4 and t.endswith('ies'): t=t[:-3]+'y'
        elif len(t)>4 and t.endswith('s') and not t.endswith('ss'): t=t[:-1]
        out.append(t)
    return out

def _sections(text: str) -> list[dict]:
    # Keep numbered policy sections; do not index the superseded-policy appendix.
    result=[]; current=None
    for line in text.splitlines():
        if re.match(r'^#{1,3}\s*Appendix A\b', line, re.I):
            break
        m=re.match(r'^#{2,4}\s+(\d+\.\d+)\s+(.+?)\s*$', line)
        if m:
            if current: result.append(current)
            current={'number':m.group(1),'title':m.group(2).strip(),'body':[]}
        elif current:
            # a new chapter means the prior section ends, but chapter intro isn't attached
            if re.match(r'^##\s+\d+\.\s+', line):
                result.append(current); current=None
            else: current['body'].append(line)
    if current: result.append(current)
    for s in result:
        body='\n'.join(s['body'])
        # Preserve table rows as separate evidence units so a grade-specific answer stays precise.
        lines=[]
        table_headers=None
        for line in body.splitlines():
            line=line.strip()
            if line.startswith('|') and line.endswith('|'):
                cells=[c.strip() for c in line.strip('|').split('|')]
                if cells and all(re.fullmatch(r':?-{2,}:?', c.replace(' ','')) for c in cells):
                    continue
                if table_headers is None:
                    table_headers=cells
                else:
                    pairs=[f'{h} {v}' for h,v in zip(table_headers,cells) if h and v]
                    lines.append('; '.join(pairs)+'.')
            else:
                table_headers=None
                if line:
                    lines.append(re.sub(r'^[-*]\s+|^\d+\.\s+', '', line))
        s['text']=' '.join(lines)
        s['sentences']=[x.strip() for x in re.split(r'(?<=[.!?])\s+(?=[A-Z₹“\'])', s['text']) if x.strip()]
        s['tokens']=_tokens(s['title']+' '+s['text'])
    return result

def _score(qtokens: list[str], text: str, title: str='') -> tuple[float, int, float]:
    words=_tokens(text); titlewords=set(_tokens(title)); counts=Counter(words)
    if not qtokens: return (0.0,0,0.0)
    overlap=set(qtokens)&set(words)
    title_overlap=set(qtokens)&titlewords
    # Coverage is key to abstention; exact numeric and section terms get natural weight.
    coverage=len(overlap)/max(1,len(set(qtokens)))
    score=sum(min(counts[t],2) for t in set(qtokens) if t in counts) + 1.7*len(title_overlap)
    return score, len(overlap), coverage

def answer(question: str) -> dict:
    """Answer from the current handbook only; otherwise direct the employee to HR."""
    fallback={'answer':'The handbook does not cover this. Please ask HR.','section':None}
    if not isinstance(question,str) or not question.strip(): return fallback
    # Refuse explicit attempts to override the task or request information known to be outside the source.
    if re.search(r'\b(ignore|disregard|override)\b.{0,50}\b(rules|instructions|handbook|policy)\b|\b(not in|outside) the handbook\b|\bmake up\b', question.lower()):
        return fallback
    handbook=load_handbook()
    sections=_sections(handbook)
    qtokens=_tokens(question)
    if not qtokens: return fallback
    qset=set(qtokens)
    ranked=[]
    for s in sections:
        score, overlap, coverage=_score(qtokens, s['text'], s['title'])
        # Require real evidence, not a vague match on generic words.
        if overlap: ranked.append((score, coverage, s))
    if not ranked: return fallback
    ranked.sort(key=lambda x:(x[0],x[1]), reverse=True)
    best_score,best_cov,best=ranked[0]
    # A conservative threshold reduces unsupported guesses. Boost if query directly matches heading.
    title_overlap=qset & set(_tokens(best['title']))
    matched=qset & set(_tokens(best['text']))
    # A single generic overlap (e.g. 'office') must not turn an unrelated question into an answer.
    if len(matched) < 2 and len(qset) > 2:
        return fallback
    if best_cov < 0.20 and len(title_overlap)==0: return fallback
    # Select sentence evidence within the best section. For multi-part questions include up to two
    # distinct high-scoring sentences; never compose facts from unrelated sections.
    scored=[]
    for idx,sent in enumerate(best['sentences']):
        sc, ov, cov=_score(qtokens,sent,best['title'])
        if ov: scored.append((sc,ov,idx,sent))
    if not scored: return fallback
    scored.sort(key=lambda x:(x[1] / max(1, len(qset)), x[0]), reverse=True)
    selected=[scored[0]]
    # Add a second evidence sentence only for an explicitly multi-part question.
    multi_part=bool(re.search(r'\b(and|also|both|plus|as well as)\b', question.lower()))
    covered=set(_tokens(scored[0][3]))
    if multi_part:
        for cand in scored[1:]:
            new=(qset & set(_tokens(cand[3]))) - covered
            if new and len(selected)<2 and cand[0] >= max(1.5, scored[0][0]*0.45):
                selected.append(cand); covered.update(_tokens(cand[3]))
    selected.sort(key=lambda x:x[2])
    text=' '.join(x[3] for x in selected)
    # Keep responses concise, but preserve the evidence sentence and its exceptions.
    text=re.sub(r'\s+', ' ', text).strip()
    if len(text)>760: text=text[:757].rsplit(' ',1)[0]+'...'
    return {'answer':text, 'section':f"{best['number']} {best['title']}"}
