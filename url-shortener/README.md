# URL Shortener

Сокращение ссылок на FastAPI и Redis с подсчётом переходов.

## Запуск

Нужен сервер Redis (или Valkey) на localhost:6379. Другой адрес задаётся через REDIS_URL.

```bash
pip install -r requirements.txt
uvicorn app:app --reload
python -m pytest
```

Тесты используют fakeredis и не требуют сервера.
