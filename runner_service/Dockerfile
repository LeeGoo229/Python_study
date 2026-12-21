# 빌드: 저장소 루트에서  docker build -f runner_service/Dockerfile -t codestudy-python-runner:latest .
# 빌드 컨텍스트는 runner_service/Dockerfile.dockerignore 가 3개 파일로만 제한합니다(secrets 유입 방지).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 MPLBACKEND=Agg

# LightGBM 및 OpenMP 기반 학습 라이브러리의 Linux 실행 의존성
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /tmp/requirements.txt
# streamlit·streamlit-folium 은 앱 전용이라 제외(학습자 코드가 import 하는 실습 라이브러리는 모두 설치)
RUN grep -viE '^streamlit' /tmp/requirements.txt > /tmp/req.txt \
    && pip install --no-cache-dir -r /tmp/req.txt && rm /tmp/req*.txt

COPY modules/python_runner.py /app/python_runner.py
COPY runner_service/worker.py /app/worker.py

WORKDIR /work
USER 65534:65534
ENTRYPOINT ["python", "/app/worker.py"]
