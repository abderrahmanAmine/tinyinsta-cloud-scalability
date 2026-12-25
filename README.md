[Français](README.fr.md) · **English**

# TinyInsta · Scaling a social feed

What makes a feed slow when it only returns 20 posts? In this Google App Engine experiment, following five more accounts took median server time from **28.1 ms to 520.6 ms**. Batching authors brought it back to **52.2 ms** at the same load.

![Median server latency for original and batched queries](figures/batching.png)

**67 Locust runs · 63,306 recorded requests · 65 failures**  
Python • Flask • App Engine • Firestore in Datastore mode • pandas

## Where the time went

The reader is included in the feed. At 30 follows, the original application sends 31 authors to a query designed for at most 30. If the combined query fails, the original fallback queries each author separately. The timing jump is consistent with that path, although the original logs do not trace the branch directly.

I split the distinct authors into groups of 30, requested the latest 20 posts per group and selected the newest 20 overall. With 100 follows this takes four logical post queries instead of the fallback’s 101. The user lookup is separate.

| Accounts followed | Original median | Batched median | Change in server time |
|---:|---:|---:|---:|
| 25 | 28.1 ms | 31.5 ms | +12.1% |
| 30 | 520.6 ms | 52.2 ms | −90.0% |
| 100 | 1,901.1 ms | 95.6 ms | −95.0% |

These are separate 45-second runs with one client, one fixed instance, 120 users and 20 posts per user. At 100 follows the original run completed 23 requests and the batched run completed 378. The smaller workloads show why the 95% result should stay attached to its test conditions.

## Reproduce the analysis locally

Use Python 3.12 in a virtual environment. From the repository root, run

```sh
python -m pip install -r requirements.txt
python -m unittest -v
python analyze.py
```

This rebuilds [the 67-run summary](figures/summary.csv) and all five charts from anonymized request logs. No cloud account is required. [Method, limitations and four additional charts](METHOD.md).

## Try the feed

Run `python app.py` and open [the sample timeline](http://127.0.0.1:8080/api/timeline?user=demo&limit=20). The read-only Flask demo uses synthetic posts and exposes the server timing header. It has no login, write or administration endpoints.

```mermaid
flowchart TD
    A["GET /api/timeline"] --> B["Look up follows and include the reader"]
    B --> C["Group distinct authors in batches of 30"]
    C --> D["Fetch newest posts per batch"]
    D --> E["Merge sorted streams and return top 20"]
```

[The reader](timeline.py) includes an optional Datastore adapter. The measured implementation sorted the combined candidates. This edition uses a heap merge and stops after the requested number of posts. **The measurements describe the original experiment.** The new implementation has been checked against full sorting locally and has no separate cloud benchmark.

## Scope and credit

Abderrahman Amine · Performance experiments, bottleneck analysis and query batching. The starting application and load-testing tools came from [Pascal Molli’s TinyInsta repository at Nantes Université](https://gitlab.univ-nantes.fr/molli-p/tinyinsta-2026) (university access may be required). This edition includes a standalone reader, synthetic demo, analysis and tests. The original course materials and deployment configuration are excluded.
