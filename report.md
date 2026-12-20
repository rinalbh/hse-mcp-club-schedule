# Отчет по ДЗ 5

**Басыров Риналь · БПМИ 2615**

Я нарешал на **10 баллов**.

## 4. Готовый инструмент на localhost

На Kali Linux я использовал Python 3.14.7. Порт `8000` уже занимал другой контейнер, поэтому сервер запустил на `8001`.

Для повторного запуска из корня проекта в чистом окружении нужны следующие команды.

```bash
cd starter
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python server.py --host 127.0.0.1 --port 8001
```

Первую проверку я провёл до добавления поиска. В приложенной версии сервера уже есть оба инструмента.

Запросы отправил из второго терминала. Ниже привожу HTTP-статусы и тела ответов с отступами. В [локальном журнале](logs/local.txt) оставил полные ответы с заголовками.

### 1. Согласование версии протокола

```bash
curl -sS -i http://127.0.0.1:8001/mcp \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  --data '{
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
      "protocolVersion": "2025-11-25",
      "capabilities": {},
      "clientInfo": {"name": "basyrov-client", "version": "1.0"}
    }
  }'
```

```http
HTTP/1.1 200 OK

{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "capabilities": {
      "prompts": {"listChanged": false},
      "resources": {"listChanged": false, "subscribe": false},
      "tools": {"listChanged": false}
    },
    "protocolVersion": "2025-11-25",
    "serverInfo": {"name": "Клубное расписание", "version": "0.1.0"}
  }
}
```

Сервер подтвердил версию `2025-11-25`. Дальше я указывал её в заголовке `MCP-Protocol-Version`.

### 2. Уведомление о готовности

```bash
curl -sS -i http://127.0.0.1:8001/mcp \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -H 'MCP-Protocol-Version: 2025-11-25' \
  --data '{"jsonrpc": "2.0", "method": "notifications/initialized"}'
```

```http
HTTP/1.1 202 Accepted
date: Sun, 20 Dec 2026 17:43:37 GMT
server: uvicorn
content-type: application/json
content-length: 0
```

В уведомлении нет `id`. Сервер подтвердил приём статусом `202 Accepted`. Тело ответа пустое, что видно по `content-length: 0`.

### 3. Список инструментов

```bash
curl -sS -i http://127.0.0.1:8001/mcp \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -H 'MCP-Protocol-Version: 2025-11-25' \
  --data '{"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}'
```

```http
HTTP/1.1 200 OK

{
  "jsonrpc": "2.0",
  "id": 2,
  "result": {
    "tools": [
      {
        "description": "Проверить связь с сервером",
        "inputSchema": {"properties": {}, "type": "object", "title": "pingArguments"},
        "name": "ping",
        "outputSchema": {
          "properties": {"result": {"title": "Result", "type": "string"}},
          "required": ["result"],
          "type": "object",
          "title": "pingOutput"
        }
      }
    ]
  }
}
```

В `inputSchema` инструмента `ping` указан тип `object`. В `properties` нет полей, а список `required` отсутствует. Поэтому в `arguments` я передал пустой объект `{}`.

### 4. Вызов ping

```bash
curl -sS -i http://127.0.0.1:8001/mcp \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -H 'MCP-Protocol-Version: 2025-11-25' \
  --data '{
    "jsonrpc": "2.0",
    "id": 3,
    "method": "tools/call",
    "params": {"name": "ping", "arguments": {}}
  }'
```

```http
HTTP/1.1 200 OK

{
  "jsonrpc": "2.0",
  "id": 3,
  "result": {
    "content": [{"text": "pong", "type": "text"}],
    "isError": false,
    "structuredContent": {"result": "pong"}
  }
}
```

## 6. Поиск аудитории на localhost

В [tools.py](starter/tools.py) я сравниваю переданный `club_id` с идентификатором каждой записи из [расписания](starter/schedule.json). При точном совпадении возвращаю `room`. Если совпадений нет, возвращаю строку `Клуб не найден`. В [server.py](starter/server.py) зарегистрировал `lookup_club_room` рядом с `ping`.

### Проверка функций

Из каталога `starter` запустил тесты.

```bash
.venv/bin/python -m unittest discover -s tests -v
```

```text
test_all_clubs (test_lookup.LookupTests.test_all_clubs) ... ok
test_lookup_is_case_sensitive (test_lookup.LookupTests.test_lookup_is_case_sensitive) ... ok
test_unknown_club (test_lookup.LookupTests.test_unknown_club) ... ok
test_ping (test_ping.PingTests.test_ping) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.000s

OK
```

### Проверка регистрации в MCP

Тесты вызывают функции напрямую. Чтобы проверить, что поиск доступен клиенту, я перезапустил сервер, повторил `initialize` и `notifications/initialized`, затем вызвал `tools/list`.

```bash
curl -sS -i http://127.0.0.1:8001/mcp \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -H 'MCP-Protocol-Version: 2025-11-25' \
  --data '{"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}'
```

```http
HTTP/1.1 200 OK

{
  "jsonrpc": "2.0",
  "id": 2,
  "result": {
    "tools": [
      {
        "description": "Проверить связь с сервером",
        "inputSchema": {"properties": {}, "type": "object", "title": "pingArguments"},
        "name": "ping",
        "outputSchema": {
          "properties": {"result": {"title": "Result", "type": "string"}},
          "required": ["result"],
          "type": "object",
          "title": "pingOutput"
        }
      },
      {
        "description": "Найти аудиторию клуба по точному идентификатору",
        "inputSchema": {
          "properties": {"club_id": {"title": "Club Id", "type": "string"}},
          "required": ["club_id"],
          "type": "object",
          "title": "lookup_club_roomArguments"
        },
        "name": "lookup_club_room",
        "outputSchema": {
          "properties": {"result": {"title": "Result", "type": "string"}},
          "required": ["result"],
          "type": "object",
          "title": "lookup_club_roomOutput"
        }
      }
    ]
  }
}
```

Поле `club_id` входит в `required` и имеет тип `string`. Я проверил два варианта написания одного идентификатора.

### Вызов для `orbit`

```bash
curl -sS -i http://127.0.0.1:8001/mcp \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -H 'MCP-Protocol-Version: 2025-11-25' \
  --data '{
    "jsonrpc": "2.0",
    "id": 3,
    "method": "tools/call",
    "params": {"name": "lookup_club_room", "arguments": {"club_id": "orbit"}}
  }'
```

```http
HTTP/1.1 200 OK

{
  "jsonrpc": "2.0",
  "id": 3,
  "result": {
    "content": [{"text": "Б-204", "type": "text"}],
    "isError": false,
    "structuredContent": {"result": "Б-204"}
  }
}
```

### Вызов для `ORBIT`

```bash
curl -sS -i http://127.0.0.1:8001/mcp \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -H 'MCP-Protocol-Version: 2025-11-25' \
  --data '{
    "jsonrpc": "2.0",
    "id": 4,
    "method": "tools/call",
    "params": {"name": "lookup_club_room", "arguments": {"club_id": "ORBIT"}}
  }'
```

```http
HTTP/1.1 200 OK

{
  "jsonrpc": "2.0",
  "id": 4,
  "result": {
    "content": [{"text": "Клуб не найден", "type": "text"}],
    "isError": false,
    "structuredContent": {"result": "Клуб не найден"}
  }
}
```

В расписании идентификатор записан как `orbit`. Поиск чувствителен к регистру, поэтому для `ORBIT` совпадения нет. В обоих случаях `isError` равен `false`. Отсутствие клуба обработано как обычный результат поиска.

## 8. Контейнер на ВМ

Я создал ВМ `basyrov-hw5` в Yandex Cloud и перенёс на неё код сервера, расписание, зависимости и [Dockerfile](starter/Dockerfile).

| Параметр | Значение |
|---|---|
| Зона | `ru-central1-a` |
| Система | Ubuntu 24.04 LTS |
| Идентификатор ВМ из `yc compute instance list` | `fhmi78k85mt2300iqqne` |
| Базовый образ | `python:3.14-slim` |

### Сборка и запуск на ВМ

```bash
cd ~/hw5/starter && sudo docker build -t basyrov-hw5:1 .
```

```text
Successfully built 72d1e42b87a1
Successfully tagged basyrov-hw5:1
```

```bash
sudo docker run -d \
  --name basyrov-hw5 \
  -p 127.0.0.1:8000:8000 \
  basyrov-hw5:1
```

```text
89408d24242da029975c80a65f551f998a81a8cae73dd3843da574f476fc49ce
```

В контейнере сервер слушает `0.0.0.0:8000`. На ВМ я привязал порт к `127.0.0.1`, поэтому для подключения с ноутбука использовал SSH-туннель.

### Проверка в одном SSH-сеансе

Из корня проекта на Kali я запустил [скрипт проверки](logs/vm_check.sh) на ВМ по SSH. Для повторения команд в переменную `VM_IP` нужно записать текущий внешний IPv4-адрес ВМ.

```bash
ssh -i ~/.ssh/basyrov_hw5 yc-user@"$VM_IP" 'bash -s' < logs/vm_check.sh
```

Первые строки [полного вывода сеанса](logs/vm.txt) содержат результаты `hostname`, `sudo docker ps` и `sudo docker inspect`.

```text
fhmi78k85mt2300iqqne
CONTAINER ID   IMAGE           COMMAND                  CREATED         STATUS         PORTS                      NAMES
89408d24242d   basyrov-hw5:1   "python server.py --…"   2 minutes ago   Up 2 minutes   127.0.0.1:8000->8000/tcp   basyrov-hw5
89408d24242da029975c80a65f551f998a81a8cae73dd3843da574f476fc49ce running 2026-12-20T18:18:58.61124115Z
```

Имя хоста совпало с идентификатором ВМ. Контейнер `89408d24242d` работал с привязкой `127.0.0.1:8000->8000/tcp`. В том же сеансе я проверил `/healthz`, выполнил инициализацию MCP и повторил запросы на `http://127.0.0.1:8000/mcp`.

| Запрос на ВМ | HTTP | Результат | `isError` |
|---|---|---|---|
| `tools/list` | 200 | `ping`, `lookup_club_room` | Не применяется |
| `tools/call` с `{"club_id":"orbit"}` | 200 | Б-204 | `false` |
| `tools/call` с `{"club_id":"ORBIT"}` | 200 | Клуб не найден | `false` |

Ниже приведены ответы на оба вызова `lookup_club_room` из того же сеанса. Полные схемы инструментов сохранены в разделе `TOOLS LIST` журнала.

```text
SEARCH orbit
HTTP/1.1 200 OK
{
  "jsonrpc": "2.0",
  "id": 3,
  "result": {
    "content": [{"text": "Б-204", "type": "text"}],
    "isError": false,
    "structuredContent": {"result": "Б-204"}
  }
}

SEARCH ORBIT
HTTP/1.1 200 OK
{
  "jsonrpc": "2.0",
  "id": 4,
  "result": {
    "content": [{"text": "Клуб не найден", "type": "text"}],
    "isError": false,
    "structuredContent": {"result": "Клуб не найден"}
  }
}
```

## 10. Вопрос ассистенту

### Подключение

Я использовал локальный клиент [alice_mcp.py](alice_mcp.py) на Python MCP SDK 2.3.0 и модель Alice AI Flash (`aliceai-llm-flash`) в Yandex AI Studio. На Kali открыл туннель с порта `18000` на порт `8000` виртуальной машины.

```bash
ssh -N -o ExitOnForwardFailure=yes \
  -i ~/.ssh/basyrov_hw5 \
  -L 127.0.0.1:18000:127.0.0.1:8000 yc-user@"$VM_IP"
```

Во втором терминале проверил доступность сервера через туннель.

```bash
curl -i http://127.0.0.1:18000/healthz
```

```http
HTTP/1.1 200 OK
date: Sun, 20 Dec 2026 18:34:21 GMT
server: uvicorn
content-length: 15
content-type: application/json

{"status":"ok"}
```

Запустил клиент из корня проекта. Для доступа к модели клиент получает временный IAM-токен из настроенного профиля `yc`.

```bash
starter/.venv/bin/python -u alice_mcp.py
```

Клиент подключился к `http://127.0.0.1:18000/mcp` по Streamable HTTP и передал Алисе схему `lookup_club_room` из ответа `tools/list`. Модель выбрала вызов инструмента в режиме `tool_choice: auto`. Клиент выполнил его на ВМ и отправил результат обратно модели.

### Диалог с Алисой

**Вопрос**

> Где встречается клуб с идентификатором orbit?

**Вызов инструмента из [журнала клиента](logs/alice.txt)**

```text
Вызванный инструмент: lookup_club_room
Аргументы: {"club_id": "orbit"}
Результат MCP: {
  "_meta": null,
  "content": [
    {
      "type": "text",
      "text": "Б-204",
      "annotations": null,
      "_meta": null
    }
  ],
  "structuredContent": {
    "result": "Б-204"
  },
  "isError": false,
  "resultType": "complete"
}
```

**Ответ Алисы**

> Клуб с идентификатором orbit встречается в аудитории Б-204.
