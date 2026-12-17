# How much does one repository count?

**Rama Sasank Gudipati** · [Rama542](https://github.com/Rama542) · OpenSSF BEAR mentorship application · Winter 2027

One repository had a code review score of 9 out of 10. In the published sample, 108 distinct package and version pairs pointed to it. I wanted to know how much a result like that could change what we tell maintainers.

Counting each measured package version once, **65.1%** scored below 5 for code review. Counting each repository once, **77.8%** did. Both figures use the same checks. The first describes the package versions in the inventories. The second describes review practices across the repositories that publish them.

[Read the audit](Audit.pdf) · [Open the offline dashboard](Dashboard.html) · [See all 27 pull requests](#proof-of-contribution) · [Review the method](docs/METHODS.md)

This is an independent application project for [Measuring Inherited Supply Chain Risk Across Open Source Ecosystems](https://mentorship.linuxfoundation.org/programs/bear-mentorship-project-measuring-inherited-supply-chain-risk-across-open-source-ecosystems). It builds on the question in [BEAR issue 65](https://github.com/ossf/wg-bear/issues/65). The measurement date is 16 December 2026.

## What this project does

A maintainer can review every change to an application and still have little say over the libraries it installs. The BEAR mentorship asks how often a project with strong practices relies on dependencies with weaker scores or public advisories. I approached that question through a smaller one. If eight packages come from one repository, how many observations do we really have?

My proof of concept has two parts. The first compares the dependency inventories of two applications I worked on. It tests whether a choice as ordinary as the target operating system changes a reported average. The second uses published data from npm, PyPI and Go to check whether the choice of counting unit also changes the answer across many projects. I keep the two samples separate throughout.

### How to read a dependency graph

Imagine an application that uses a chart library. The chart library uses a date parser. In this example the application is the **root**, the chart library is a **direct dependency** and the parser is an **indirect dependency**. If a second chart library uses the same parser release, there are two paths to it. I count that release once for this root. Another application using the same release counts as a second root when measuring sharing.

| Evidence | What it tells me | How I used it |
|:---|:---|:---|
| [Syft](https://github.com/anchore/syft) | A software bill of materials (SBOM) lists the packages and versions found in an input. | Generated two CycloneDX inventories and checked their contents against the npm lockfiles. |
| [OpenSSF Scorecard](https://scorecard.dev/) | A set of automated checks describes practices at a particular repository revision. | Looked up the source repositories behind common packages and retained score dates, missing results and revision IDs. |
| [GUAC](https://guac.sh/) | The Graph for Understanding Artifact Composition connects software components and their dependencies. | Reconstructed paths from the published graph in BEAR issue 94, keeping each inventory separate. |
| [OSV](https://osv.dev/) | Open Source Vulnerabilities records public advisories against package versions. | Counted existing match flags in the published data once per affected root. |

The wider study reuses a published GUAC export and public OSV matches. Running a fresh collection with both services is part of my proposed mentorship work. The [source notes](docs/METHODS.md) identify the exact revisions and explain how I checked the two new inventories.

### A quick way to check the argument

1. In [the package table](results/shared_packages.csv), find the rows labelled `Exclude dev`. Ten rows refer to `vercel/next.js`. In the macOS arm64 rows, three do. Its published score stays at 6.1 in every row.
2. In the [dashboard](Dashboard.html), select **All** ecosystems, a root minimum of **7** and a dependency cutoff of **5**. Move from **Direct** to **Two levels** to **All levels**. The number of projects showing either signal goes from 12 to 15 to 16. The denominator remains 37.
3. Check [coverage](results/coverage.csv) before comparing ecosystems. Only 17 of 49 Go roots have recorded dependencies. The corresponding npm count is 38 of 50. A difference in collection coverage could look like a difference in security.

## What changed when I counted packages differently?

**[MarketMind AI](https://github.com/Rama542/Ai-demand-forecasting)** is my equity forecasting project. I connected a FastAPI service to a Next.js dashboard with Docker Compose. I evaluated XGBoost on unseen market data against a simple baseline that always predicts a price increase. The comparison below uses the dashboard’s npm lockfile. Its 149 dependency entries produced 115 distinct versions in Syft.

**[BikeSense](https://github.com/Ram04102007/Bike-Sense)** was a team project. My part was demand forecasting and the React interface. I worked on hourly, daily and monthly forecasts with SARIMAX. The views help operators compare demand by zone and riders choose when to rent a bike. The frontend lockfile has 493 dependency entries. Syft reported 149 distinct versions.

I used two pinned npm lockfiles, Syft 1.57.2 and published OpenSSF Scorecard results. The counts above exclude the applications themselves. Both sets agree with the distinct names and versions left after removing the entries marked for development.

**Neither application had a published Scorecard result at the time of collection.** The API returned 404 for each. The averages below describe common dependencies with available repository scores. They cannot be used as ratings for the applications.

| Scope | Common names | Names with a version in common | Names scored | Repositories scored | Mean per name | Mean per repository |
|:---|---:|---:|---:|---:|---:|---:|
| All lockfile entries | 39 | 19 | 38 | 24 | 5.45 | 4.91 |
| Exclude development entries | 24 | 10 | 23 | 12 | 5.90 | 5.51 |
| Same filter plus macOS arm64 | 17 | 10 | 16 | 12 | 5.81 | 5.51 |
| Exclude development and optional entries | 16 | 10 | 15 | 12 | 5.79 | 5.51 |

All scores are out of ten. The two filters in the last two rows each start from the second row. The platform filter keeps one compatible compiler build. Excluding everything optional drops even that build. Neither filter proves what was installed.

All eight shared compiler builds list the same source repository in npm. The published Next.js score of 6.1 contributed ten observations in the second row, including Next.js and its environment package. In the third row it contributed three. The twelve scored repositories stayed the same. One common package, `client-only`, had no usable GitHub mapping.

**My recommendation for BEAR** is to show the platform, the version count and the distinct repository count alongside each chart. A package version is useful for matching an advisory. A repository is the natural unit for a question about how maintainers review code.

[Two Syft inventories](data/sbom) · [Version matches and dates](results/shared_packages.csv) · [Per scope results](results/project_scopes.csv)

## What did the wider study show?

I used the public [GUAC and OSV data collected by Anuragkumar-687](https://github.com/Anuragkumar-687/guac-inherited-risk/tree/b55ecac21090a35d4db5ae0b63edd624b47439cc/results-top50) from [BEAR issue 94](https://github.com/ossf/wg-bear/issues/94#issuecomment-7658389751). The original author ran the cross ecosystem collection. My analysis uses the published dependency edges, direct Scorecard snapshot and public advisory flags to compare counting methods, depth limits and thresholds. The two application inventories above belong to a separate experiment.

### 1. Which checks most often scored below 5?

Each dependency repository counts once per ecosystem. A check needs at least ten measured observations to appear here. Each fraction shows the number below 5 divided by the number with a usable check result.

| Ecosystem | First | Second | Third |
|:---|:---|:---|:---|
| npm | Best Practices badge 524/527 | Fuzzing 519/526 | Branch protection 396/410 |
| PyPI | Best Practices badge 87/95 | Branch protection 54/63 | SAST 66/91 |
| Go | Best Practices badge 31/31 | Branch protection 18/18 | SAST 27/30 |

SAST means static application security testing. The badge check measures participation in the OpenSSF badge program. A low result alone gives no evidence of a specific vulnerability. Missing values and inconclusive checks stay outside the measured denominator. A zero remains a measured score.

### Why the code review result changed

Of 653 repositories with a measured code review check, 104 appeared under several package versions. The largest group accounted for 108 of 977 measured pairs. It received a score of 9, so its repeated appearances increased the denominator without adding a result below 5.

| Question | Count each measured version once | Count each repository once |
|:---|---:|---:|
| How many scored below 5? | 636 of 977 (65.1%) | 508 of 653 (77.8%) |
| What if the most represented repository is omitted? | 636 of 869 (73.2%) | 508 of 652 (77.9%) |
| What if only a score of zero counts, using all records? | 244 of 977 (25.0%) | 212 of 653 (32.5%) |

Omitting one repository narrows the gap from **12.7 to 4.7 percentage points**. I kept it in the primary analysis. This check shows why it helps to publish the number of versions per source. It also shows that the direction of the difference persists with a stricter definition.

The [SQLite check](tools/check_sql.py) calculates these counts directly from the saved graph. The threshold of 5 is a choice for this comparison. A low check score does not demonstrate a vulnerability.

[All check results and denominators](results/check_rates.csv) · [Data coverage](results/coverage.csv)

### 2. How often did a project with a score of at least 7 inherit either signal?

I kept two signals separate. One is a dependency repository with an overall score below 5. The other is an exact dependency version with at least one public OSV advisory. A project that meets both conditions counts once in the final column. I used 7 and 5 as starting points for comparison. Neither value is an official OpenSSF pass mark.

| Ecosystem | Sample | Score at least 7 | With recorded dependencies | Low score | Public advisory | Both | Either |
|:---|---:|---:|---:|---:|---:|---:|---:|
| npm | 50 | 9 | 6 | 5 | 0 | 0 | 5 |
| PyPI | 48 | 18 | 13 | 8 | 0 | 0 | 8 |
| Go | 49 | 10 | 5 | 2 | 3 | 2 | 3 |
| Total | 147 | 37 | 24 | 15 | 3 | 2 | 16 |

**16 of 37 eligible projects, or 43.2%, had at least one signal.** The calculation is 15 plus 3, minus the two counted in both groups. Only three had a public advisory match. A match alone cannot establish that an application can reach the affected code.

* Looking only at immediate dependencies identified 12 projects. Two levels identified 15. Following all available edges identified 16.
* Thirteen eligible roots had no recorded dependency edges. Restricting the denominator to the other 24 raises the observed proportion to 66.7%. The main table keeps all 37 eligible roots.
* Of the original 147 roots, 26 lacked an overall score. Among the 37 eligible roots, three additional projects had an unscored dependency and no positive signal. If every such dependency scored below 5, the count would reach 19 of 37. This bound assumes the recorded graph stays fixed.
* The original sample favors popular packages. It covers 147 of 150 candidates. The figures describe these records and do not estimate ecosystem prevalence.

[Default results](results/study.csv) · [108 combinations of scope, threshold and depth](results/sensitivity.csv)

### 3. How many projects share the same dependency version?

Across all 147 roots, 569 distinct dependency versions met either criterion. Of those, **193 occurred in at least two projects**. The most widely shared one appeared in 13 projects. Among the 37 projects scoring at least 7, nine of 87 such versions were shared and the maximum was four projects.

I counted each project once per exact dependency version even if several paths reached it. I report counts without publishing a list of maintainers to single out. Any previously unreported security concern should go privately to maintainers.

[Shared dependency counts by ecosystem](results/sharing.csv)

## Reproduce the results offline

Extract the archive. Open Dashboard.html in a browser to change thresholds and depth, or run these commands in the repository directory. Python 3.10 or newer is enough. No credentials or additional Python packages are required.

```sh
python3 study.py --out replay
python3 -m unittest -v
python3 tools/check_sql.py
```

The first command regenerates the CSV and JSON results. The second runs 12 tests, including a byte comparison with the saved tables. The third uses a separate recursive SQL query to check the graph results and recalculates the 5.51 average from the package table. [Methods and sources](docs/METHODS.md) explains how to refresh the two project scores, verify the Syft inventories and recreate the deidentified research data. The dashboard and PDF preserve the original snapshot.

## What I would bring to the mentorship

**I look for duplicate measurements.** In [OpenTelemetry #185](https://github.com/open-telemetry/opentelemetry-go-compile-contrib/pull/185), a single ClickHouse operation could reach both Select and Query. Recording a duration at both points would change the numbers a user sees. I applied the same question here by checking how many times the Next.js score entered each average.

**I make matching rules easy to inspect.** My [registry tool](https://github.com/open-telemetry/opentelemetry-ecosystem-explorer/pull/467) used Go module paths and let maintainers preview changes in JSON or YAML. In [#498](https://github.com/open-telemetry/opentelemetry-ecosystem-explorer/pull/498) two extensions could share a name, so the comparison needed the subtype as well. For BEAR I would keep the original package identifier, resolved version, source link and reason for any uncertain match together. A reviewer can then challenge a match without rebuilding the entire study.

**I use review to decide what belongs in a change.** In [BEAR #81](https://github.com/ossf/wg-bear/pull/81), a question about the charter led me to remove that edit. Charter amendments have their own approval process. Both BEAR pull requests carry a Developer Certificate of Origin sign off on every commit. I would follow the working group’s [contribution guidance](https://github.com/ossf/wg-bear/blob/main/CONTRIBUTING.md), keep changes small and check the terms for reusing each dataset before publication.

### What I want to learn and how I would check my work

I have worked with exported GUAC data. My next step is to load two small inventories into GUAC, draw the expected edges on paper and compare them with a GraphQL query. I would include a dependency reached by two paths and a package with no known source. I would want both cases to survive a second import without changing the counts.

I also want to learn how to choose a fair sample. I would compare the current popular package sample with one drawn within each ecosystem across a range of project sizes. I would ask the mentors whether Criticality Score adds useful information beyond the number of dependents. I would record the sampling date, random seed, selection rules and unresolved candidates so another contributor could repeat the draw.

### A plan for the 12 weeks

| Checkpoint | What I would share with Ejiro Oghenekome and Sal Kimmich |
|:---|:---|
| Weeks 1 to 4 | A review of prior npm and PyPI work, a proposed sample and a hand checked graph. Agree on thresholds, missing data rules and reporting before comparing results. |
| 26 February | Dated Scorecard responses and Syft inventories for the sample and its dependencies, with a coverage table for each ecosystem. |
| 12 March | GUAC links, checks against public OSV records and a first answer to each of the three research questions. |
| Weeks 9 to 11 | Compare depth limits and counting methods. Review surprising results with maintainers and publish the dataset with its field definitions and licenses. |
| 9 April | Deliver the pipeline, report and user guide. In the final presentation, reproduce one chart from the published files without a network connection. |

BEAR stands for Belonging, Empowerment, Allyship and Representation. The part I can act on immediately is making the work easy to join. My first task for a new contributor would be to reproduce the 5.51 average, then try a different platform and explain the change. That is why the repository includes the small example, the data behind each table and an offline test run. I would also like to help with [BEAR’s inclusive contribution guidelines](https://github.com/ossf/wg-bear/issues/8).

## Proof of contribution

I contributed to the projects below through GitHub as [Rama542](https://github.com/Rama542). The two OpenTelemetry repositories are part of the Cloud Native Computing Foundation (CNCF) community and account for 17 merges. Three more are in Panurus at LF Decentralized Trust (LFDT). KiviDB and Avanti Fellows bring the total here to **22 merged pull requests**. The five OpenSSF pull requests were open when checked on 16 December 2026. Dates are in UTC. For open work the date is when I submitted the pull request.

[Full record with links, original titles, opening dates and merge timestamps](data/contributions.csv)

### OpenTelemetry Go Compile Contrib  ·  CNCF  ·  5 merged

| Pull request | Merge date | What I changed |
|:---|:---|:---|
| [#190](https://github.com/open-telemetry/opentelemetry-go-compile-contrib/pull/190) | 15 Dec 2026 | Made the pgx integration test wait for PostgreSQL to accept connections before running queries. |
| [#185](https://github.com/open-telemetry/opentelemetry-go-compile-contrib/pull/185) | 14 Dec 2026 | Recorded ClickHouse query duration once when Select calls Query internally. |
| [#183](https://github.com/open-telemetry/opentelemetry-go-compile-contrib/pull/183) | 14 Dec 2026 | Kept invalid TCP ports out of Redis and Go database/sql traces. |
| [#166](https://github.com/open-telemetry/opentelemetry-go-compile-contrib/pull/166) | 9 Dec 2026 | Checked TCP port ranges in five hooks across Stripe, OpenSearch, Kafka and ClickHouse. |
| [#154](https://github.com/open-telemetry/opentelemetry-go-compile-contrib/pull/154) | 9 Dec 2026 | Separated hostnames and ports in Fiber traces and handled IPv6 addresses. |

### OpenTelemetry Ecosystem Explorer  ·  CNCF  ·  12 merged

| Pull request | Merge date | What I changed |
|:---|:---|:---|
| [#573](https://github.com/open-telemetry/opentelemetry-ecosystem-explorer/pull/573) | 3 Jun 2026 | Warned users when a duplicate key would replace an earlier configuration value. |
| [#539](https://github.com/open-telemetry/opentelemetry-ecosystem-explorer/pull/539) | 21 May 2026 | Kept the loading indicator visible while the latest instrumentation URL resolves. |
| [#514](https://github.com/open-telemetry/opentelemetry-ecosystem-explorer/pull/514) | 20 May 2026 | Explained when the configuration builder could not load the schema version list. |
| [#498](https://github.com/open-telemetry/opentelemetry-ecosystem-explorer/pull/498) | 20 May 2026 | Matched extensions by name and subtype so removing one no longer goes unnoticed. Added two tests. |
| [#471](https://github.com/open-telemetry/opentelemetry-ecosystem-explorer/pull/471) | 18 May 2026 | Checked which licenses and tags the registry could generate across five Collector component types. |
| [#467](https://github.com/open-telemetry/opentelemetry-ecosystem-explorer/pull/467) | 18 May 2026 | Built a Python CLI that matches Go module paths and previews registry changes in JSON or YAML. |
| [#464](https://github.com/open-telemetry/opentelemetry-ecosystem-explorer/pull/464) | 13 May 2026 | Showed a clear message when a requested instrumentation version does not exist. |
| [#446](https://github.com/open-telemetry/opentelemetry-ecosystem-explorer/pull/446) | 12 May 2026 | Compared 274 Collector entries in the first registry with the newer metadata model and documented gaps. |
| [#428](https://github.com/open-telemetry/opentelemetry-ecosystem-explorer/pull/428) | 21 May 2026 | Saved instrumentation filters in the URL so shared links preserve the selected view. |
| [#414](https://github.com/open-telemetry/opentelemetry-ecosystem-explorer/pull/414) | 9 May 2026 | Handled a failed version lookup and stopped stale browser data from hiding newer instrumentation. |
| [#413](https://github.com/open-telemetry/opentelemetry-ecosystem-explorer/pull/413) | 9 May 2026 | Parsed key and value pairs in configuration defaults that previously became empty maps. |
| [#401](https://github.com/open-telemetry/opentelemetry-ecosystem-explorer/pull/401) | 9 May 2026 | Stopped the configuration screen from loading indefinitely when no version was selected. |

### Panurus, the Fabric Token SDK  ·  LF Decentralized Trust  ·  3 merged

| Pull request | Merge date | What I changed |
|:---|:---|:---|
| [#1689](https://github.com/LFDT-Panurus/panurus/pull/1689) | 10 May 2026 | Passed Go contexts through token listings and iterators so callers can cancel queries or set deadlines. |
| [#1662](https://github.com/LFDT-Panurus/panurus/pull/1662) | 6 May 2026 | Replaced a separate lookup and insert with one atomic SQL operation for concurrent wallet writes. |
| [#1587](https://github.com/LFDT-Panurus/panurus/pull/1587) | 28 Apr 2026 | Made retry delays cancellable and exposed error reporting through the retry interface. |

### BEAR Working Group  ·  OpenSSF  ·  2 open

| Pull request | Opened | What I changed |
|:---|:---|:---|
| [#80](https://github.com/ossf/wg-bear/pull/80) | 11 Dec 2026 | Replaced a restricted Office Hours link with the public calendar and recordings. Confirmed the series ended in May 2026. |
| [#81](https://github.com/ossf/wg-bear/pull/81) | 11 Dec 2026 | Explained three license terms and added SPDX notices to six Markdown files. Left the charter unchanged after review. |

### OSS-CRS  ·  OpenSSF  ·  3 open

| Pull request | Opened | What I changed |
|:---|:---|:---|
| [#605](https://github.com/ossf/oss-crs/pull/605) | 7 Dec 2026 | Recorded run duration, outcome and time to the first artifact. Adjusted timing after review to exclude Docker shutdown. |
| [#589](https://github.com/ossf/oss-crs/pull/589) | 6 Dec 2026 | Added a clear validation error and eight tests for Compose files whose YAML root is not a mapping. |
| [#655](https://github.com/ossf/oss-crs/pull/655) | 11 Dec 2026 | Traced about 700 lines of output to a single build failure and made the CLI display the error once. |

### KiviDB and Avanti Fellows  ·  Other projects  ·  2 merged

| Pull request | Merge date | What I changed |
|:---|:---|:---|
| [KiviDB #994](https://github.com/kividbio/kividb/pull/994) | 23 Nov 2026 | Added Centrifuge history benchmarks covering one or many channels with 16 clients. |
| [Avanti Fellows #290](https://github.com/avantifellows/college-predictor/pull/290) | 24 May 2026 | Kept expanded college details attached to the right result after sorting. |

## Attribution

The cross ecosystem study uses an adapted, deidentified copy of the published research cited above. [NOTICE](NOTICE) records the source revision, modifications and assistance used to prepare this applicant project. The [original Apache license](docs/UPSTREAM-LICENSE.txt) accompanies the dataset. The personal project inventories, registry records and contribution evidence remain separate from that reference sample.
