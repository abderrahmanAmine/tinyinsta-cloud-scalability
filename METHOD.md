# Experimental design

The November 2026 campaign ran from Cloud Shell against fixed App Engine instances in europe-west2. A closed-loop Locust client sent its next timeline request after each response. Each run targeted 45 seconds. The feed limit was 20.

## Data volume • 26 runs

With one instance and one client, changing population from 100 to 10,000 users at 20 posts per user moved median server time from 23.1 to 24.4 ms. Varying posts per user from 10 to 1,000 at 100 users moved it from 24.9 to 29.85 ms. Both sweeps held follows at 20.

![Population and post volume](figures/volume.png)

The other 20 runs increased follows from 5 to 100 in steps of five at 120 users and 20 posts each. Client timing includes serialization, queueing and transport. The gap between client and server timings cannot isolate network latency.

![Client and server time](figures/latency.png)

## Capacity • 21 runs

At 1,000 users, 20 posts each and 20 follows, concurrency doubled from 1 to 64 for each fixed instance count. Per-run distinct serving IDs matched the configured counts. Peak successful throughput was 27.87, 43.02 and 99.79 requests/s for one, two and four instances. Four instances delivered 3.58 times the single-instance peak. A synchronous worker can queue requests while waiting on storage. These logs cannot isolate the cause of the remaining scaling gap.

![Successful throughput](figures/capacity.png)

Little’s law relates **mean** time to concurrency divided by throughput. Dashed lines use all recorded attempts. Solid lines average successful requests. Failures, ramp-up and incomplete requests at shutdown limit this approximation. At two instances and 64 clients, the median was 632 ms while the mean was 1,398 ms.

![Mean client time and model](figures/little.png)

## Batching • 20 runs

The [before/after chart](figures/batching.png) compares the same follow-count sweep. Each batch needs at most K results because every later post has at least K posts ahead of it within that batch. Ties on creation time can yield different valid selections. Separate reads can also observe different database states during writes. At 100 follows and K = 20 the batch queries return up to 80 candidates, compared with up to 2,020 for per-author fallback. These are candidate counts, not billing figures.

## Audit trail

- The gzip CSV holds relative start seconds per run, client and server milliseconds, HTTP status, per-run instance aliases and an error flag. Cloud identifiers, absolute timestamps and raw error details were removed.
- A success means HTTP 200 without a recorded client error. No response-content assertion was recorded. Status 0 indicates no HTTP status was captured.
- Throughput divides successes by elapsed seconds from earliest start to latest completion. Percentiles use successful requests. The summary includes the 95th percentile of client latency.
- Each configuration was measured once. Cache warming, run order and the limited sample at high latency constrain generalization. A follow-up should randomize order and repeat each configuration.
- To use the optional adapter in an isolated test environment, install `google-cloud-datastore>=2.20,<3`, supply a read-only client to `DatastoreFeed` and inject it into `create_app`. See [the composite index](index.yaml). The demo has no access controls. Use only synthetic data locally.
