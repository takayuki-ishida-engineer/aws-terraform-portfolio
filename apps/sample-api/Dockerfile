# syntax=docker/dockerfile:1.7
# Pre-implementation sample application image (unverified: never built in this pass).
#
# Base images are passed by digest. The defaults are deliberate placeholders that make
# the build fail until a reviewer pins official digests (Docker Official Image
# "maven" with Eclipse Temurin 21, and Google distroless java21-debian12:nonroot),
# matching the linux/amd64 platform of scripts/supply-chain/m2a-image-contract.json.
ARG BUILD_IMAGE=maven:3.9-eclipse-temurin-21@sha256:REQUIRED_DIGEST_PIN
ARG RUNTIME_IMAGE=gcr.io/distroless/java21-debian12:nonroot@sha256:REQUIRED_DIGEST_PIN
# Amazon RDS CA bundle (official trust store). The checksum is pinned at adoption.
ARG RDS_CA_BUNDLE_SHA256=REQUIRED_CHECKSUM_PIN

FROM ${BUILD_IMAGE} AS build
WORKDIR /src
COPY pom.xml .
RUN mvn --batch-mode --no-transfer-progress dependency:go-offline
COPY src ./src
RUN mvn --batch-mode --no-transfer-progress --offline verify

FROM ${BUILD_IMAGE} AS rds-ca
ARG RDS_CA_BUNDLE_SHA256
ADD --checksum=sha256:${RDS_CA_BUNDLE_SHA256} https://truststore.pki.rds.amazonaws.com/global/global-bundle.pem /rds-ca/global-bundle.pem

FROM ${RUNTIME_IMAGE}
WORKDIR /opt/app
COPY --from=build /src/target/sample-api.jar /opt/app/sample-api.jar
COPY --from=rds-ca /rds-ca/global-bundle.pem /opt/app/rds-ca/global-bundle.pem
# Numeric non-root user so runAsNonRoot can be verified; the root file system is
# read-only at runtime and /tmp is the only writable path (emptyDir).
USER 65532:65532
EXPOSE 8080
ENTRYPOINT ["java", "-XX:MaxRAMPercentage=75", "-XX:+ExitOnOutOfMemoryError", "-Djava.io.tmpdir=/tmp", "-jar", "/opt/app/sample-api.jar"]
