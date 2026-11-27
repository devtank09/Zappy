FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN groupadd --system --gid 10001 zappy \
    && useradd --system --uid 10001 --gid zappy --home-dir /nonexistent zappy \
    && mkdir -p /var/lib/zappy \
    && chown zappy:zappy /var/lib/zappy

COPY --chown=zappy:zappy zappy/ ./zappy/
COPY --chown=zappy:zappy static/ ./static/

USER zappy

EXPOSE 8000 8101 8102 8103 8104 8105

CMD ["python", "-m", "zappy.gateway"]
