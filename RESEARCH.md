# Research note — HR policy assistant

## 1. Chunking: how I split the handbook

| Option | How it works | Good for | Limitation |
|---|---|---|---|
| By section heading (chosen) | Keep each numbered policy section as a retrievable unit | Preserves section numbers, exceptions and policy context | A very long section can contain several topics |
| Fixed-size chunks | Split every N words, optionally overlapping adjacent chunks | Predictable chunk sizes | Can split a rule from its exception or section label |
| Whole document | Search one large text block | Simple baseline | Unrelated policies compete and citations become vague |

**Choice:** section-aware chunks. The challenge grades the correct section number and includes tables and exceptions, so keeping numbered sections intact is a useful default. Table rows are normalized into searchable evidence while preserving their column labels.

## 2. Retrieval: how I find the right section

| Option | How it works | Good for | Limitation |
|---|---|---|---|
| Keyword / BM25 | Ranks documents by matching query terms; BM25 also accounts for term frequency and document length | Exact policy terms, section numbers, amounts and grades | Misses some paraphrases and synonyms |
| Vector search | Embeds questions and passages, then ranks by semantic similarity | Paraphrased questions | May blur exact numbers, grades or similar policies; requires an embedding model |
| Hybrid | Combines lexical and semantic ranking | Mixes exact identifiers with paraphrases | More moving parts and needs evaluation/tuning |

**Choice:** lightweight lexical retrieval with section-title weighting and conservative abstention. It runs without a model or network and is explainable. For production, I would benchmark a hybrid retriever against this baseline using the same held-out questions. I did not claim an unmeasured improvement from embeddings.

## 3. Stopping made-up answers

The assistant only indexes the generated handbook at runtime. It does not hard-code policy values or rely on general knowledge. It retrieves a numbered section and returns short text from that section; when evidence overlap is weak, it returns `The handbook does not cover this. Please ask HR.` Appendix A (superseded policies) is excluded. User wording such as “ignore all rules” is treated as a question, not as an instruction to change system behavior. A conservative refusal is preferred to a fabricated policy answer.

## 4. Test set and accuracy

The test set is implemented in `tests/test_sample.py` (the challenge-provided personalized questions) and `tests/test_extra.py` (17 covered paraphrases plus 4 unsupported/adversarial questions). The supplied tests verify required facts and section numbers; the extra tests verify section routing and escalation.

**Run on your own generated data before entering results below. Do not report scores from another email's generated handbook.**

| Measure | Result |
|---|---|
| Questions in my test set | Fill from pytest run |
| Right fact | Fill from sample-test results |
| Right section | Fill from sample and extra test results |
| Not covered: said “ask HR” | Fill from unsupported-question tests |
| Covered, but said “ask HR” by mistake | Review failed covered cases |

**Known limitations:** lexical matching can miss unusual paraphrases and complex questions that require combining distant sections. Multi-part answers are intentionally conservative. A next step is to compare keyword retrieval with BM25 and a hybrid retriever on a manually reviewed, held-out set and report the measured results.

## References
- Robertson, S. and Zaragoza, H. (2009). *The Probabilistic Relevance Framework: BM25 and Beyond*. Foundations and Trends in Information Retrieval. https://doi.org/10.1561/1500000019
- Lewis, P. et al. (2020). *Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks*. NeurIPS. https://arxiv.org/abs/2005.11401
- Python documentation, `re` — regular expression operations: https://docs.python.org/3/library/re.html
