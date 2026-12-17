# How to reproduce the audit

## Project data

The two projects were chosen because Rama contributed to them. Both use npm. The experiment concerns packages listed in both lockfiles. It does not measure the security of either application.

The source snapshots are [MarketMind AI](https://github.com/Rama542/Ai-demand-forecasting/blob/fc3660ac7de8ce177248bd3df272323a5a71f5c2/package-lock.json) and the [BikeSense frontend](https://github.com/Ram04102007/Bike-Sense/blob/a693bfcbf9658ec52a716e269a7c7383a006c0b2/frontend/package-lock.json). Each npm v3 record retains its package name, version and relevant platform or development flags. Lockfile hashes and commits are in [projects.json](../data/projects.json). No npm scripts ran.

1. Exclude the empty path that represents the application. Group all other paths by package name. For each name, retain the set of exact versions in each project. A version match requires a nonempty intersection.
2. Look up each of the 62 distinct name and version pairs for the 39 common names in the npm registry. A common name is mapped only when its observed versions agree on one GitHub repository. Registry metadata alone cannot prove provenance. The registry supplied no usable GitHub mapping for client-only. That name stays in coverage counts.
3. Read the [public OpenSSF Scorecard API](https://api.securityscorecards.dev/) using the repository spelling from npm. Save the date, tool version and commit. A 404 is missing data. An inconclusive check has a value of minus one. Zero is a measured score. The score describes practices at the recorded repository commit. A package can have been built at a different commit.
4. For each filter, average the available repository scores once for every common package name. Then keep one observation per unique repository and repeat. In the first calculation a repository that supplies ten common packages has ten times the weight of a repository supplying one. Both calculations concern the intersection of the two inventories. Neither is an official score for an application.
5. Compare all entries, entries without the dev flag, the same selection filtered for darwin and arm64, and entries without dev or optional flags. These two files use positive OS and CPU lists. Entries without a restriction match the simulated target. The experiment has no installed environment and makes no claim about what an installer executes.
6. Anchore Syft 1.57.2 read each pinned lockfile in an isolated directory. It produced CycloneDX 1.6. Removing the root application and file records left exactly the same npm name and version sets as the lockfiles with dev entries excluded. This establishes inventory agreement for these inputs. Syft alone cannot establish runtime reachability.

## Reference data

The [upstream team](https://github.com/Anuragkumar-687/guac-inherited-risk/tree/b55ecac21090a35d4db5ae0b63edd624b47439cc/results-top50) behind [BEAR issue 94](https://github.com/ossf/wg-bear/issues/94) selected 50 popular packages per ecosystem by number of dependents. Of 150 candidates, 147 resolved. The public export included Syft inventories, edges from GUAC 1.1.0, Scorecard responses and public OSV results. Its authors supplemented Go edges with go mod graph. Go module requirements can exceed runtime imports.

This project reuses that export. It did not operate a live GUAC server or query OSV independently. Its two original Syft inventories are kept separate. The published GUAC Scorecards were dated 24 August 2026. This study uses the upstream direct API snapshot for all scores in the reference cohort. It avoids mixing those dates with the new December 16 project queries. The primary results differ from the original report because the score source, dependency population and eligibility rules are specified here.

1. Read the three hash pinned files in [reference.py](../tools/reference.py). The upstream direct snapshot defines the universe of 1,473 versions. Match source repositories using the package identifier without its version. Keep the exact version for the public advisory flag. 1,335 versions have a source mapping. The other 138 have an unknown repository score. Both published OSV views agree on all 1,473 presence flags.
2. Replace identifiers with numbers. Keep explicit DIRECT edges inside each SBOM origin and the published version universe. Ignore synthetic collection roots, UNKNOWN relationships and redundant INDIRECT shortcuts. Starting at the root, follow each direct edge recursively. Record the shortest distance to each version. Exclude the root from its own dependency set. This stops cycles and prevents multiple paths from inflating counts.
3. For the first question, count each reachable dependency repository once per ecosystem. An individual check below 5 counts toward the numerator. Only observed scores from 0 through 10 enter the denominator. Display the three highest rates with at least ten observed checks. A tie favors the larger denominator, then alphabetical order. [All rates](../results/check_rates.csv) include both weighting rules, even when fewer than ten observations exist. Unknown covers mapped units with no usable check. Unmapped versions are shown separately through [coverage](../results/coverage.csv).
4. For the second question, use an overall root score of at least 7. A low practice score is below 5. A public advisory match is a separate signal. Their union counts each eligible root once. A root can have both signals on different dependencies. A public advisory is evidence of a recorded match. Actual exploitability and reachability remain untested. The thresholds are design choices. Vary them in [sensitivity.csv](../results/sensitivity.csv).
5. A root with no recorded outgoing edge stays in the main denominator. For a second view, limit it to eligible roots with at least one observed dependency. Among reachable dependencies, missing scores can only increase the count for roots without an existing signal. Treating all such unknowns as low gives an upper bound conditional on the recorded graph. Missing graph edges and roots with unknown scores are outside that bound.
6. For the third question, count distinct roots per exact package version with either signal. Report how many versions occur in two or more roots and the largest count for one version. See [all roots](../results/sharing.csv) and [eligible roots](../results/study.csv). Identities are omitted to keep attention on the measurements.

The sample favors popular software. Its rates cannot be extrapolated to all npm, PyPI or Go projects. The Best Practices check measures badge participation. [Scorecard check definitions](https://github.com/ossf/scorecard/blob/main/docs/checks.md) explain the distinction between an automated practice check and a security assessment. Only previously public advisory information is used. New security issues should go privately to the relevant maintainers.

## Running the study

Python 3.12.14 was used. Replay needs Python 3.10 or later and its standard library. It makes no network requests. Run from the extracted directory.

```sh
python3 study.py --out replay
python3 -m unittest -v
python3 tools/check_sql.py
```

The [SQLite check](../tools/check_sql.py) uses a recursive query on the saved graph to verify the headline counts independently of the Python graph traversal. It also checks the repository average from the detailed CSV. Both implementations rely on the same source data and cannot detect omissions in the original collection.

Optional network checks use only the two pinned inputs, the public registries or the published reference files. Choose new output paths. Scores can change after the snapshot. The Syft check expects Syft 1.57.2 on the executable path.

```sh
python3 tools/reference.py reference-copy.json
python3 tools/sbom.py
python3 tools/refresh.py updated-projects.json
python3 study.py --snapshot updated-projects.json --out updated-results
```

The dashboard and audit PDF describe the original dated snapshot. A refresh creates separate numerical tables. The scripts never publish results or send messages.

## Dataset guide

* The projects file contains 642 lockfile records, 62 npm metadata records and 26 repository lookups. The two SBOMs are under data/sbom.
* In reference.json each project contains an ecosystem, a root index and pairs of parent and child indices. Each version holds a repository index or null and a boolean for a public OSV match. Each repository holds a score, a date and checks, or null. The source identifiers are intentionally omitted.
* In study.csv the column with_both means the same root met both conditions. transitive_only counts roots whose nearest signal is more than one edge away. unresolved_only counts additional roots that have an unknown dependency score and no observed signal.
* sensitivity.csv has 108 combinations across four ecosystem selections, three root thresholds, three dependency thresholds and three depth limits. Thresholds are inclusive for the root and strict for the dependency.
* contributions.csv is a separate record of GitHub activity. Each entry has a PR number, URL, author, opening date and merge timestamp when available. Repository totals only describe the projects listed.
