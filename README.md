# Basic Performance Testing with Apache JMeter

![JMeter Load Test](https://github.com/Lipu7790/jmeter-performance-testing/actions/workflows/load-test.yml/badge.svg)

A basic load test for the public [Restful Booker](https://restful-booker.herokuapp.com) API, built with **Apache JMeter** and run in non-GUI mode on **GitHub Actions**. Each run produces the JMeter HTML dashboard and a summary table with response time, throughput and error rate.

Author: **Md. Motiur Rahman Lipu**, SQA Engineer · [LinkedIn](https://linkedin.com/in/md-motiur-rahman-a0a454193)

## Test scenario

Each virtual user repeats this flow with a 1-second think time:

| Step | Request | Assertions |
|------|---------|-----------|
| 1 | `GET /booking`: list bookings | Status 200, response time SLA |
| 2 | `POST /booking`: create booking with dynamic data | Status 200, SLA, `bookingid` extracted with JSON Extractor |
| 3 | `GET /booking/{id}`: read the booking just created | Status 200, body contains `firstname`, SLA |

**Default load:** 5 users, 10 s ramp-up, 5 iterations each (75 requests). The load is kept light on purpose because the target is a shared public demo API.

## JMeter elements used
- Test Plan with User Defined Variables driven by properties (`-Jthreads`, `-Jrampup`, `-Jloops`, `-JmaxResponseMs`)
- Thread Group, HTTP Request Defaults, HTTP Header Manager
- HTTP Request samplers with a JSON body using `__threadNum` and `__Random` for dynamic test data
- JSON Extractor for correlation (passing `bookingid` to the next request)
- Response Assertions (status code and body) and a Duration Assertion as the response-time SLA (3000 ms)
- Constant Timer for think time

## Metrics reviewed
For each request and in total: **samples, average, median, 90th/95th percentile, min/max response time, error % and throughput (requests/second)**. The CI job fails if the overall error rate goes above **5%**.

### How to read the results
- **Average vs 90th percentile:** a large gap means a few slow requests (outliers) that the average hides.
- **Throughput:** requests completed per second. It should rise with users until the server saturates.
- **Error %:** failed assertions or HTTP errors. Check which request fails first under load to find the likely bottleneck.
- **Write vs read:** compare `POST /booking` with the `GET` requests. Slower writes usually point at the database layer.

## Project structure
```
├── test-plans/restful-booker-load-test.jmx   # open in JMeter GUI to view or edit
├── scripts/summarize_results.py             # JTL → Markdown summary + error-rate gate
└── .github/workflows/load-test.yml          # CI: install JMeter, run, publish report
```

## Run it locally
Requires Java 17+ and [Apache JMeter 5.6+](https://jmeter.apache.org/download_jmeter.cgi).

```bash
# Non-GUI mode (recommended for load tests)
jmeter -n -t test-plans/restful-booker-load-test.jmx \
  -Jthreads=5 -Jrampup=10 -Jloops=5 \
  -l results/results.jtl -e -o results/html-report

# Summary table
python3 scripts/summarize_results.py results/results.jtl
```
Then open `results/html-report/index.html` for the full dashboard (response-time graphs, APDEX, throughput over time).

## Run in GitHub Actions
Every push runs the test. To try a different load, go to **Actions → JMeter Load Test → Run workflow** and enter the users, ramp-up and loops. The summary table appears on the run page, and the full HTML dashboard can be downloaded from **Artifacts**.
