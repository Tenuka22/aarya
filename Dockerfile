# syntax=docker/dockerfile:1
FROM ubuntu:24.04 AS build
ARG BLOOD_VERSION=0.0.25
RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates curl clang lld git \
 && rm -rf /var/lib/apt/lists/*
RUN curl -fsSL https://blood-lang.org/install.sh -o /tmp/install.sh \
 && sh /tmp/install.sh --version "${BLOOD_VERSION}"
ENV PATH="/root/.blood/bin:${PATH}"
WORKDIR /src
COPY . .
RUN blood pkg fetch \
 && sh scripts/build-web.sh \
 && blood build aarya.server.main -o /out/aarya-server \
 && blood build aarya.web.main -o /out/aarya-web

FROM ubuntu:24.04 AS base
RUN useradd --system --uid 10001 --no-create-home aarya
ENV AARYA_BIND_ALL=1
WORKDIR /srv/aarya
USER aarya

FROM base AS server
COPY --from=build /out/aarya-server /usr/local/bin/aarya-server
EXPOSE 8080
ENTRYPOINT ["/usr/local/bin/aarya-server"]

FROM base AS web
COPY --from=build /out/aarya-web /usr/local/bin/aarya-web
COPY --from=build /src/target/web target/web
EXPOSE 4000
ENTRYPOINT ["/usr/local/bin/aarya-web"]
