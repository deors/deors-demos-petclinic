# deors-demos-petclinic

The 'classic' Spring Pet Clinic application, updated to work with Tomcat 7+ and Spring 3,
with exemplar lifecycle automation configuration.

This fork includes:

- Packaging as a Docker image.
- Pipeline as code with Jenkins.
- Maven profiles and configuration to provision local test environments with Cargo and
multiple target containers: Tomcat, WildFly and Jetty.
- Maven profiles and configuration for deployment to OpenShift and Heroku.
- Docker image lifecycle with Spotify Maven plug-in.
- Surefire configured to gather test coverage per test with SonarQube and JaCoCo.
- Mutation tests with Pitest.
- Integration tests with Selenium, which can be executed either manually or via Failsafe.
A Maven profile is also provided to show how these tests can be binded into the Maven
lifecycle during verify.
- Integration test coverage with JaCoCo.
- Load tests with JMeter. A Maven profile is also provided to show how these tests can be
binded into the Maven lifecycle during verify. JMeter test parameters (host, port, root,
ownerId, and threads) can be configured via Maven properties (e.g., `-Djmeter.target.threads=50`).
- Dependency vulnerability scan with OWASP Dependency Check.
- Quality analysis with SonarQube, including gathering results from the other tools.

## GitHub Actions Maven cache

CI caches the Maven repository and wrapper distribution separately for each server profile.
The first run for a profile can be cold; concurrent runs for the same profile and key can
still race to save an immutable cache. A successful verify saves the normal cache. A failed
verify can save a separate partial cache, which a later run can restore and complete; failed
download markers and partial files are removed before saving. If the wrapper cannot
initialize, no partial cache is saved.
Changes to a POM or wrapper properties use a new key and can restore an older cache as a
starting point. Cache entries can also expire or be evicted.

GitHub scopes caches by ref: pull requests can restore eligible base-branch caches, but
their merge-ref caches cannot warm `master` or other pull requests. After a successful
`master` run, check a subsequent eligible run's **Restore Maven cache** logs for
`Cache restored from key` and the matching server key. A fallback cache is not an exact hit,
and Maven may still download missing or updated artifacts (including container distributions).
The cache does not include Docker images or build outputs.

For each of the four deployment models, CI runs the HtmlUnit Selenium tests through an
OWASP ZAP container and uploads HTML and XML passive-scan reports as `zap-reports-*`
artifacts, even if verification fails. Findings do not change the build result. The proxy
is limited to the runner's loopback interface and is removed after testing. To use a proxy
for these tests locally, pass `-Dtest.proxy.host=127.0.0.1 -Dtest.proxy.port=8090` to Maven;
without a proxy host, the tests connect directly.

CI also builds `Dockerfile.jetty` and runs the Selenium and JMeter tests against the
Jetty container in parallel with the three Cargo server jobs. It scans that image with
Trivy and uploads the JSON report as `trivy-report`. ZAP alert-type counts and Trivy
vulnerability counts by severity appear in their respective job summaries. Findings do
not fail the job, but scan failures do. To run it locally:

```sh
./mvnw package -DskipTests
docker build -f Dockerfile.jetty -t petclinic-jetty .
docker run --rm -p 58080:8080 petclinic-jetty
# In another terminal, once the application is ready:
./mvnw verify -P selenium-tests,jmeter-tests
```

## GitHub Actions dependency vulnerability scan

The OWASP Dependency-Check workflow scans Maven dependencies, including transitive and
test-scope dependencies, and uploads its reports as a workflow artifact. Add the NVD API
key as the repository secret `NVD_API_KEY`. Secrets are not available to pull requests
from forks, so those scans run without a key and NVD updates can be much slower.
The job summary shows vulnerability counts by severity per dependency; reports are
uploaded when available, including after a failed scan.
The workflow disables the Sonatype OSS Index analyzer to avoid requiring its credentials;
NVD analysis remains enabled, but OSS Index-specific findings are not included.

The workflow restores and saves the Maven dependencies and wrapper distribution, using
the same success and partial-cache strategy as CI. It also restores the latest eligible
Dependency-Check data cache and saves it after a scan, including a failed scan unless
the job is cancelled. GitHub cache ref restrictions, expiration, and eviction apply;
the first scan may need a full NVD download. The scan uses the POM's existing
configuration, which does not fail the build based on the CVSS scores found.

## Set up in Jenkins

The continuous integration pipeline requires that a credential with id `deors-docker-hub`
is configured in Jenkins. The `deors` prefix in the credential id refers to the `deors`
org namespace which is targeted to push Docker images to Docker Hub.

## Useful scripts

The folder `src/scripts` contains several useful scripts to build and test the application
locally:

- `jacocodump-test-container`: Connects to an already running application and dumps code
coverage information being gathered by JaCoCo.
- `mvn-package`: Compiles, run unit tests and package the application.
- `mvn-verify-cargo`: Runs the application using Cargo and and embedded Tomcat runtime,
and runs Selenium integration tests and JMeter performance tests.
- `mvn-verify-heroku`: Runs Selenium integration tests and JMeter performance tests on the
application deployed to Heroku.
- `mvn-verify-heroku`: Runs Selenium integration tests and JMeter performance tests on the
application deployed to Heroku.
- `mvn-verify-local`: Runs Selenium integration tests and JMeter performance tests on the
application running locally (e.g. from IDE, from CLI with Cargo, as a Docker container,
manually by any other means)
- `mvn-verify-openshift`: Runs Selenium integration tests and JMeter performance tests on the
application deployed to OpenShift Online.
- `run-test-container`: Runs the application as a Docker container.
- `ssh-test-container`: Connects to an already running application container via SSH.
- `stop-test-container`: Stops (and removes) an already running application container.

## Configuring JMeter tests

JMeter performance tests can be configured via Maven properties. The following properties are available:

- `jmeter.target.host`: Target application hostname (default: `localhost`)
- `jmeter.target.port`: Target application port (default: `58080`)
- `jmeter.target.root`: Application context root (default: `petclinic`)
- `jmeter.target.ownerId`: Owner ID for test data (default: `9`)
- `jmeter.target.threads`: Number of parallel threads for load testing (default: `100`)

Example usage with custom thread count:

```bash
./mvnw clean verify -P cargo-tomcat,jmeter-tests -Djmeter.target.threads=50
```

Example usage with multiple custom parameters:

```bash
./mvnw clean verify -P cargo-tomcat,jmeter-tests -Djmeter.target.host=testserver -Djmeter.target.port=8080 -Djmeter.target.threads=200
```
