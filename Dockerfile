FROM python:3.12-slim
WORKDIR /app
COPY bot.py .
ENV PORT=8080
ENV INTERVAL_SECONDS=60
EXPOSE 8080
CMD ["python", "-u", "bot.py"]
