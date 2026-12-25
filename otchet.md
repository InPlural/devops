# лаба 2...

𓆝 𓆟 𓆞 𓆝 𓆟 𓆝 𓆟 𓆞 𓆝 𓆟 𓆝 𓆟 𓆞 𓆝 𓆟 𓆝 𓆟 𓆞 𓆝 𓆟

сначала я установила докер, увидела что engine running и что в docker version есть и client, и server. структура будет выглядеть следующим образом:
```
fintiflushka/
├── backend/
│   ├── app.py
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── .dockerignore
│   ├── Dockerfile.bad
│   └── Dockerfile.bad.dockerignore
├── frontend/
├── nginx/
│   └── default.conf
├── docker-compose.yml
├── .env
├── .env.example
└── .gitignore
```
плохой.докеригнор нужен для того, чтобы сравнить две сборки, потому что так плохая сборка использовала бы общий `.dockerignore`

##

бэкенд почти готов! надо изменить `app.py`, чтобы `init_db()` был перед блоком мейн, так как он не будет выполняться, и добавить `gunicorn` в зависимости.

##

теперь приступим к созданию плохого докерфайла:
<details>
<summary>а что это</summary>
  
```
FROM python:latest
WORKDIR /app
COPY . .
RUN apt-get update && apt-get install -y vim curl build-essential
RUN pip install -r requirements.txt
ENV DB_PASSWORD=labpass
EXPOSE 5000
CMD python app.py
```

</details>

| чем плох | как вредит | как исправить |
| --- | --- | --- |
| `python:latest` | версия меняется сама, сборка невоспроизводима | `python:3.13-slim` |
| полный базовый образ | большой размер и много лишних пакктов | `slim` |
| `COPY . .` до установки зависимостей | любая правка кода сбрасывает кеш следующих слоев | сначала `requirements.txt` потом код |
| нет исключений из контекста | в образ попадают `.venv`, `.env` с паролем, кеши | `.dockerignore` |
| установка `vim`, `curl`, компилятора | размер и лишние уязвимости | ничего лишнего не ставится |
| пароль в `ENV` | виден через `docker history` и `docker inspect` | передается при запуске из `.env` |
| запуск от root | при взломе у атакующего права root в контейнере | `appuser` |
| dev-сервер flask | не предназначен для продакшена | gunicorn |
| `CMD` в shell-форме | сигналы остановки могут не дойти до приложения | exec-форма в квадратных скобках |
| нет `HEALTHCHECK` | докер не знает, отвечает приложение или нет | `/api/health` |
| одна стадия | инструменты и следы сборки остаются в образе | multi-stage build |

<details>
<summary>а как же тогда будет выглядеть хороший докерфайл?</summary>
  
```
#зависимости!
FROM python:3.13-slim AS builder
RUN python -m venv /venv
COPY requirements.txt .
RUN /venv/bin/pip install --no-cache-dir -r requirements.txt

#только самое необходимое дадада
FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATH=/venv/bin:$PATH
WORKDIR /app
RUN useradd --system --uid 10001 --no-create-home appuser
COPY --from=builder /venv /venv
COPY . .
USER appuser
EXPOSE 5000
HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=3 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/api/health', timeout=3)"]
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "1", "--access-logfile", "-", "app:app"]
```

</details>

##

хороший докерфайл выигрывает за счет кеширования слоев, из-за того, что requirements копируется раньше кода, правка app.py не запускает повторный pip install. slim-образ и multi-stage с переносом только /venv уменьшают размер, .dockerignore не дает copy . . захватить .env и кеши, а пароль передается при запуске (не через env!!). user appuser не дает атакующему получить root, python:3.13-slim защищает от неожиданного перехода на новую минорную версию, exec-форма cmd доставляет сигнал остановки в gunicorn (которыйрассчитан на постоянную работу и перезапускает упавшие воркеры, не то что фласк), а healthcheck по /api/health отличает работающее приложение от просто запущенного процесса и compose запускает фронтенд только после готовности бэкенда

когда я начала все собирать, то плохой докерфайл не мог собраться из-за того, что latest python это 3.15 (по логам), а в requirements psycopg-binary использует функцию, которой нет в версии 3.15, поэтому пришлось заменить FROM python:latest на FROM python:3.13, так что тут в итоге не трушный плохой файл((

<img width="1123" height="954" alt="image" src="https://github.com/user-attachments/assets/94483608-0a30-44ac-a61d-82a14835a757" />

##

итоги по времени сборки и весу ((и по ошибкам) кто бы могу подумать что так будет):

<img width="1113" height="653" alt="image" src="https://github.com/user-attachments/assets/ff8dad2f-89dd-404b-9418-dd53dd019ef6" />

<img width="1112" height="693" alt="image" src="https://github.com/user-attachments/assets/9829df72-d063-4530-9827-64a0e0e6b5a6" />

<img width="565" height="103" alt="image" src="https://github.com/user-attachments/assets/8862a890-4dbb-4846-81a4-37a38126693b" />

##

надо же!! вот это новости! 

<img width="657" height="83" alt="image" src="https://github.com/user-attachments/assets/d0727d6c-3bde-4bbb-b04d-9dab4d4b014d" />

##

в app.py была добавлена строка для того, чтобы замерить время сборки повторно, так как кэш они уже прогрели

<img width="1110" height="822" alt="image" src="https://github.com/user-attachments/assets/4e2b9184-682a-4306-91ae-12700970d32e" />

<img width="1114" height="804" alt="image" src="https://github.com/user-attachments/assets/7050800d-c8c0-4d34-8d26-0d738ab4c8a3" />

*в плохом образе изменился слой `COPY . .`, поэтому заново выполняются все следующие шаги, включая `apt-get` и `pip install`. в хорошем зависимости установлены раньше копирования кода и берутся из кеша, пересобирается только слой с кодом

##

вот таким образом запускается весь стек:

<img width="1535" height="1266" alt="image" src="https://github.com/user-attachments/assets/f687b191-c60c-45db-954b-e97f99ae2b29" />

<img width="979" height="790" alt="image" src="https://github.com/user-attachments/assets/c6067313-228e-44d4-b515-1cfb5c80956e" />

<img width="2558" height="343" alt="image" src="https://github.com/user-attachments/assets/bd1dab6b-e45b-4e96-9ca6-a955cf27344a" />

<img width="959" height="186" alt="image" src="https://github.com/user-attachments/assets/140b6f66-4a4e-48d0-96fc-ad2e7cc2d1a0" />

𓆟 контейнеры в одной сети находят друг друга по имени сервиса

𓆟 frontend есть только в frontnet, db только в backnet, а backend в обеих, поэтому связь с базой идет только через бэкенд

𓆟 internal: true закрывает сети базы выход наружу, а отсутствие ports не открывает базу на компьютере

𓆟 том pgdata живет отдельно от контейнера

𓆟 healthcheck базы и depends_on не дают бэкенду стартовать раньше, чем postgresql готов

##

теперь удаляем контейнер базы и запускаем стек заново. айди контейнера поменяется, а запись останется:

<img width="1279" height="366" alt="image" src="https://github.com/user-attachments/assets/e2c3b581-4c0d-4bc0-9dfe-409065a7f286" />

##

с фронтенда база недоступна даже по имени:

<img width="1272" height="310" alt="image" src="https://github.com/user-attachments/assets/945745a0-8147-4a3c-9375-ab089f8d03d5" />

даже по айпи недоступна! а вот бэкенд подключается 

##

𓆝 𓆟 𓆞 𓆝 𓆟 𓆝 𓆟 𓆞 𓆝 𓆟 𓆝 𓆟 𓆞 𓆝 𓆟 𓆝 𓆟 𓆞 𓆝 𓆟

в целом очень интересная лаба была (даже если на фастиках в последний момент делалась), было интересно разбираться, как все работает и по какому принципу, даже понятно и не так сложно, как изначально предполагалось. самым сложным было разобраться в интерфейсе docker desktop и в том почему у меня плохая сборка не хотела собираться. еще нужно было учесть, что в контейнере localhost не указывает на базу, а gunicorn не выполняет блок мейна, поэтому там тоже были непонятки. а еще я забыла во фронтенде адрес на /api поменять сначала. но в остальном все вроде бы даже работает, на удивление. вот такие пироги :3

<img width="300" height="300" alt="image" src="https://github.com/user-attachments/assets/feabec9c-994f-4c13-ba99-e7eaa749f9e3" />

