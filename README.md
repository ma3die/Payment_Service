## Payment Service  
Сервис для работы с платежами по заказам. Поддерживает несколько типов платежей (наличные, эквайринг), частичную оплату, возвраты и синхронизацию с внешним API банка.

### Технологии
Python 3.11+  
FastAPI  
SQLAlchemy 2.0  
PostgreSQL  
Alembic  
Pydantic  
httpx  
pytest  

### Модели данных (схема БД)
![bd.png](bd.png)

Для фоновой синхронизации с банком используется функция sync_bank_payments из tasks.bank_sync. Её можно запускать периодически через Celery, APScheduler или просто в отдельной задаче event loop.