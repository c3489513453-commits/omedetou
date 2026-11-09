FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml ./
COPY schemas ./schemas
COPY src ./src
RUN pip install --no-cache-dir .
ENV OMEDETOU_WORKFLOW_RESULT_ROOT=/data/results
EXPOSE 8765
CMD ["python", "-m", "uvicorn", "omedetou_cards.api:app", "--host", "0.0.0.0", "--port", "8765"]
