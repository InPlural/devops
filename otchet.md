# лаба 1

нулевая лаба уже приводила меня в ужас, с нетерпением жду, какие хтонические кошмары на меня нашлет лаба ~~top scarest jumpscares~~ numero uno


• . ݁₊ ⊹ . ݁꒰ঌ·✦·໒꒱ ݁ . ⊹ ₊ ݁. •

суть лабы в том, чтобы сделать nginx точкой входа и балансировщиком перед сервисом из нулевой лабы, так чтобы сайт был доступен, даже если один из бэкендов отходит отдыхать.

вообще я делала скрипт для того, чтобы автоматизировать настройку nginx, но почему-то он не захотел через консоль скачиваться, и пришлось все делать ручками...

<img width="300" height="200" alt="image" src="https://github.com/user-attachments/assets/79b13d48-4029-451a-a8d9-684d01cb132f" />

для начала я скачала nginx, с помощью ssl (git for windows) создала сертификат и пароль для админа, также добавила в папку hosts `127.0.0.1 lab.local second.local`. 

<details>
<summary>вот так выглядит файл конфига</summary>
  
```bash
worker_processes 1;

events { worker_connections 256; }

http {
    include      mime.types;
    default_type application/octet-stream;
    
    limit_req_zone $binary_remote_addr zone=api:10m rate=5r/s;

    upstream backend {
        server 127.0.0.1:5001 max_fails=1 fail_timeout=5s;
        server 127.0.0.1:5002 max_fails=1 fail_timeout=5s;
    }

    server {
        listen 80;
        server_name lab.local second.local;
        return 301 https://$host$request_uri;
    }

    server {
        listen 80 default_server;
        listen 443 ssl default_server;
        server_name _;
        ssl_certificate     C:/nginx/conf/ssl/lab.crt;
        ssl_certificate_key C:/nginx/conf/ssl/lab.key;
        return 444;
    }

    server {
        listen 443 ssl;
        server_name lab.local;
        ssl_certificate     C:/nginx/conf/ssl/lab.crt;
        ssl_certificate_key C:/nginx/conf/ssl/lab.key;

        root  C:/nginx/www/app;
        index index.html;

        error_page 404 /404.html;
        error_page 500 502 503 504 /50x.html;
        location = /404.html { root C:/nginx/www/errors; internal; }
        location = /50x.html { root C:/nginx/www/errors; internal; }

        location / {
            try_files $uri $uri/ =404;
        }

        location /api/ {
            limit_req        zone=api burst=10 nodelay;
            limit_req_status 429;
            proxy_pass       http://backend;
            proxy_set_header Host              $host;
            proxy_set_header X-Real-IP         $remote_addr;
            proxy_set_header X-Forwarded-For   $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
            proxy_connect_timeout 2s;
            proxy_next_upstream error timeout http_502 http_503;
        }

        location /docs/ {
            alias C:/nginx/www/docs/;
        }

        location = /admin {
            auth_basic           "Admin";
            auth_basic_user_file C:/nginx/conf/.htpasswd;
            return 301 /admin/;
        }
        location /admin/ {
            auth_basic           "Admin";
            auth_basic_user_file C:/nginx/conf/.htpasswd;
            alias C:/nginx/www/admin/;
            index index.html;
        }
    }
    server {
        listen 443 ssl;
        server_name second.local;
        ssl_certificate     C:/nginx/conf/ssl/lab.crt;
        ssl_certificate_key C:/nginx/conf/ssl/lab.key;

        root  C:/nginx/www/second;
        index index.html;

        error_page 404 /404.html;
        location = /404.html { root C:/nginx/www/errors; internal; }

        location / {
            try_files $uri $uri/ =404;
        }
    }
}
```

в upstream backend указаны два бэкенда, это 127.0.0.1:5001 и 127.0.0.1:5002, при падении одного из них proxy_next_upstream уводит запрос на второй. ограничение частоты запросов задано через limit_req_zone (5 в секунду, burst 10), сверх лимита отдается HTTP 429. блок server на порту 80 перенаправляет все на https:// (301). виртуальные хосты реализованы несколькими блоками server с разными server_name: lab.local и second.local, а чужие закрываются через return 444. для HTTPS указан самоподписанный сертификат (ssl_certificate, ssl_certificate_key). в основном хосте прописаны location'ы: / (статика фронтенда), /api/ (прокси на upstream), /docs/ (через alias), /admin/ (закрыт auth_basic), плюс свои страницы 404 и 50x через error_page. второй виртуальный хост second.local отдает тестовую страницу второго проекта

</details>

далее были запущены два бэкенда из первой лабы:

<img width="1115" height="497" alt="image" src="https://github.com/user-attachments/assets/a92856ca-d775-46b9-95ec-d360c580795b" />

а потом и сам nginx:

<img width="659" height="240" alt="image" src="https://github.com/user-attachments/assets/d6c26384-2ed1-4f53-8587-138761975cba" />

можно заметить, что оно даже работает!

<img width="2559" height="348" alt="image" src="https://github.com/user-attachments/assets/1df803d0-74c5-4421-89d6-2cf280109bda" />

когда закрыла первый бэкенд, то ответил второй:

<img width="2559" height="376" alt="image" src="https://github.com/user-attachments/assets/0957cb5a-2199-4c11-8e31-40495446fe50" />

для тестов использовались следующие команды:

```powershell
curl.exe -I http://lab.local/
1..6 | % { curl.exe -sk https://lab.local/api/health }    #тут я закрывала второй бэк и повторяла
curl.exe -ks -o NUL -w "%{http_code}`n" https://lab.local/admin/
curl.exe -ks -o NUL -w "%{http_code}`n" -u admin:admin123 https://lab.local/admin/
curl.exe -ks https://second.local/
curl.exe -ks -o NUL -w "%{http_code}`n" https://second.local/api/health
curl.exe -ks https://lab.local/no-such-page
1..60 | % { curl.exe -ks -o NUL -w "%{http_code}`n" https://lab.local/api/health } | sort | group
```

<details>
<summary>больше скринов богу скринов (тесты)</summary>

<img width="458" height="158" alt="image" src="https://github.com/user-attachments/assets/9ca323a2-d816-4b03-9f84-0ed5d3344349" />

<img width="674" height="302" alt="image" src="https://github.com/user-attachments/assets/00f4f261-acc4-48c8-8538-1771520c7410" />

<img width="972" height="108" alt="image" src="https://github.com/user-attachments/assets/92f47786-1d61-4a0e-a62a-21bbd400e3f5" />

<img width="554" height="202" alt="image" src="https://github.com/user-attachments/assets/21483ee1-5358-48e2-a6c3-13778e2f6217" />

<img width="825" height="44" alt="image" src="https://github.com/user-attachments/assets/cee15a58-9c2e-4d07-8160-9fefa19ef17f" />

<img width="840" height="83" alt="image" src="https://github.com/user-attachments/assets/3c3689a7-1fd7-4d3c-a193-4e7440014ffa" />

<img width="573" height="203" alt="image" src="https://github.com/user-attachments/assets/6f138c7b-fb1a-4b37-9263-27cdbbe0889a" />

<img width="1086" height="131" alt="image" src="https://github.com/user-attachments/assets/c6a4b47d-1c20-4ae8-9b53-4a447a92775b" />

</details>

в целом на этом все, самым сложным было настроить конфиг так, чтобы он проходил проверку, а также настройка сертификата, потому что я не сразу поняла, как сделать так, чтобы он у меня по-человечески сохранился, а потом его можно было использовать для получения пароля для админа, но с openssl в целом получилось разобраться достаточно быстро. было очень интересно наблюдать (и даже понимать?), как сайт продолжает работать даже с отдыхающим бэком. это было даже не так страшно, как я себе изначально представляла

<img width="300" height="300" alt="image" src="https://github.com/user-attachments/assets/8bee94cc-5576-456d-b792-355ec07fb271" />


︶︶⊹︶︶୨୧︶︶⊹︶︶⊹︶︶୨୧︶︶⊹︶︶
