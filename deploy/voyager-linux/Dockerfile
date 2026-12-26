# Ground laboratory only; not flight software.
FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends python3 ca-certificates && rm -rf /var/lib/apt/lists/*
WORKDIR /opt/hyperversal
COPY . /opt/hyperversal
RUN useradd --system --create-home voyager
USER voyager
CMD ["python3", "-m", "unittest", "discover", "-s", "tests"]
