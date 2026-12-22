ARG BASE_IMAGE
FROM ${BASE_IMAGE}
RUN --mount=type=bind,source=debs,target=/tmp/v3-debs,ro \
    set -eu; \
    if [ -n "$(find /tmp/v3-debs -name '*.deb' -print -quit)" ]; then \
      if command -v lpkg >/dev/null 2>&1; then lpkg --unlock; fi; \
      dpkg -i /tmp/v3-debs/*.deb; \
      apt-get check; \
      if command -v lpkg >/dev/null 2>&1; then lpkg --lock; fi; \
    fi
