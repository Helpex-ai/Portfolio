# Tasks API

REST API задач: регистрация, токены, scrypt, доступ только к своим задачам. SQLite по умолчанию, PostgreSQL через DATABASE_URL=postgresql+psycopg://...

## Запуск

```bash
pip install -r requirements.txt
uvicorn app:app --reload
python -m pytest
```
