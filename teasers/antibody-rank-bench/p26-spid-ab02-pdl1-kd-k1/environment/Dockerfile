FROM python:3.12-slim
RUN useradd -m -u 1000 solver && mkdir -p /workspace/public /logs/artifacts && chown -R solver:solver /workspace /logs
WORKDIR /workspace
COPY public /workspace/public
RUN chmod -R a+rX /workspace/public
