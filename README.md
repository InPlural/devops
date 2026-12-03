# Запуск лабораторной работы №0

Для начала необходимо склонировать репозиторий.

### 1. База данных

Необходимо установить PostgreSQL и создать базу данных с названием ```labdb```. В папке ```backend``` необходимо создать файл ```env``` (есть файл с примером, так как сам файл содержит пароль от базы данных):

```powershell
$psql = "C:\Program Files\PostgreSQL\16\bin\psql.exe"
& $psql -U postgres -c "CREATE USER юзер WITH PASSWORD 'пароль_юзера';"
& $psql -U postgres -c "CREATE DATABASE датабаза OWNER юзер;"
```

### 2. Бэкенд

```powershell
cd backend
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
.venv\Scripts\python.exe app.py
```

Здесь создается виртуальное окружение, активируется в Windows, а потом устанавливаются необходимые библиотеки, указанные в ```requirements.txt```.

```python app.py``` запускает приложение, бэкенд после запуска бюудет доступен по http://127.0.0.1:5000.

### 3. Фронтенд (в другом терминале)

```bat
cd frontend
python3 -m http.server 8080
```

Открытый локальный сервер доступен по http://localhost:8080.


## Проверка

1. Открыть страницу, добавить запись через форму
2. Перезагрузить страницу (F5)
3. Убедиться, что запись лежит в БД:

   ```bat
   $env:PGPASSWORD = "labpass"
   & $psql -h localhost -U labuser -d labdb -c "SELECT * FROM notes;"

   ```
