# 2. Keyword search instead of a vector database

**Decision.** Find runbooks with BM25, a classic keyword-ranking formula, written in about 100 lines of Python.

**Why.** Alerts and runbooks share exact words such as `OOMKilled`, `CrashLoopBackOff` and `x509`. Keyword search is strong at that. It also needs no other service, answers in well under a millisecond, costs nothing, and can explain its choice by listing the words that matched. That matters when it has to work during an outage.

**What it costs.** It can't match meaning without shared words. "The site feels sluggish" won't find a runbook that only says "latency".

**When to change it.** When there are hundreds of runbooks, or when evals on real alerts show misses caused by wording. The likely next step is to use both kinds of search and combine the results. The evals are already there to show whether that helps.
