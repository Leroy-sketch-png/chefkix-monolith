# M-C local runner prerequisite receipt — 2026-12-06

## Scope

- Monolith checkout: `996ae2b`.
- Checked the first prerequisite for the M-C authenticated product-service validation on this host.
- No test command was started, no service was launched, no credentials were used, and no GPD configuration was changed.

## Observed prerequisite

- `JAVA_HOME` is unset.
- `Get-Command java` returned no executable and `java -version` failed because `java` is not recognized on `PATH`.
- Common JDK install locations checked (`C:\Program Files\Java`, `C:\Program Files\Eclipse Adoptium`, `C:\Program Files\Microsoft`, `C:\Program Files\Amazon Corretto`, and `C:\hostedtoolcache\windows\Java_Temurin-Hotspot_jdk`) were absent; `where.exe java` found no executable.
- The repository wrapper `mvnw.cmd` exists, but Maven cannot start until a compatible JDK is available.

## Exact next command

On a Lead-selected runner with the repository and JDK available, run the bounded command from the action board:

```powershell
.\mvnw.cmd -pl culinary -Dchefkix.productGraph.realArtifactTest=true -Dtest=FoodbProductGraphServiceTest test
```

This command is the service-level test gate only. A passing result would not by itself prove authenticated HTTP/API behavior, browser-to-runtime binding, the separate study graph, T-09, or full C5 acceptance. The local authenticated API and missing/wrong-pin refusal receipt remains a separate check.

## Disposition

The run is **not executed**; this is an environment prerequisite failure, not a product test failure. Per the active M-C board, Lead must select an accessible runner if the local Java/Maven/auth prerequisites cannot be supplied. No test results or acceptance are claimed.
