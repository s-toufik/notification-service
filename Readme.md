# notification-service

Delivers the notifications asked for on the `notifications` Kafka topic and tracks each one. A notification names a channel (today `slack` and `email`) and, optionally, a target in it; channels are declared in configuration, each with its kind, the connector that reaches it and the targets it may post to. Every notification is stored in PostgreSQL with its status, so you can see what was sent and what failed, and send a failed one again.

**[Using notification-service](#using-notification-service)** — run it, connect to it, configure it.
**[Working on notification-service](#working-on-notification-service)** — how it is built and how to extend it.

```text
  any producer ──► Kafka "notifications" ──► intake ──► PostgreSQL notification.notifications
  (tasker-service)                                              │  ▲
                                                                ▼  │
                                           delivery workers ──► channel ──► connector ──► Slack, SMTP
                                                                ▲
  homelab-ui ──► /api/notifications ──► REST /v1/notifications (list, get, retry), Keycloak token
```

---

## Using notification-service

### Run it

```bash
cp .env.example .env    # then fill in the database, Kafka, Slack and SMTP values
make install_dev
make run                # uv run granian … on <host>:8004
```

It needs PostgreSQL with the `notification` schema (`DATABASE_URL=… uv run pycraftcore-migrate migrations` creates it; in the homelab the app chart runs it before each version), a Kafka broker with the `notifications` and `notifications.dlq` topics, a Slack app's bot token with the `chat:write` scope, invited to the channels it posts to, and an SMTP server account for email.

| Endpoint | What it does |
|---|---|
| `GET /v1/notifications?status=&before=&limit=` | Your notifications, newest first, without their body |
| `GET /v1/notifications/{id}` | One of your notifications with its body |
| `POST /v1/notifications/{id}/retry` | Send a `FAILED` notification again (`202`); `409` in any other status |
| `/actuator/health`, `/actuator/health/readiness`, `/actuator/info` | Health and version |

`/v1/*` needs a Keycloak access token for the audience `homelab-api`, with the realm role in `APP_REQUIRED_ROLE` (`app:notifications` in the homelab). "Your" notifications are those whose `owner` is the token's `preferred_username`, or its subject without one. In the homelab the routes sit under `https://homelab.<tailnet>/api/notifications`. Nobody posts a notification over REST: they arrive on Kafka only.

### Ask for a notification

Write a CloudEvents JSON event to `notifications`, keyed by the notification id:

```json
{
  "id": "<event id>",
  "type": "notification.requested",
  "source": "orders-api",
  "subject": "<notification id>",
  "data": {
    "channel": "slack",
    "to": "#alerts",
    "subject": "Nightly report",
    "body": "*3 orders* waiting",
    "format": "markdown",
    "owner": "you",
    "correlation": {"run_id": "<id>"}
  }
}
```

- `subject` is the notification id. The same id twice is one notification: the second event is ignored.
- `to` is optional; without it the channel's default target is used. A `slack` target is `#channel-name` or a conversation id; an `email` target is one address.
- `format` is `markdown` (the default) or `text`. Markdown is Slack's own on Slack, and an HTML alternative in an email. `body` may be empty.
- `correlation` is any flat object; it is stored and shown as it came, so producers can find their notifications again.
- An event that cannot be read goes to `notifications.dlq`.

### Statuses

```text
  PENDING ──► SENDING ──► SENT
     ▲           │
     │           ▼
     └─retry── FAILED
```

| Status | Meaning |
|---|---|
| `PENDING` | Stored, waiting for a delivery worker |
| `SENDING` | A worker holds it; between attempts `last_error` says why the last one failed |
| `SENT` | Delivered; `reference` is the id the channel gave back (a Slack message `ts`, an email `Message-ID`) |
| `FAILED` | Refused (unknown channel, target not allowed, a permanent error), out of attempts, or interrupted; `last_error` says why |

A rate limit, a server error or a network error is retried after 2 s, then 4 s, and so on, up to `DELIVERY_ATTEMPTS`. A delivery whose worker stops (a restart, a crash) is failed rather than sent twice; retry it to send it again.

### Configure it

Configuration is pycraftcore YAML in `config/` with values from the environment (`.env` locally, the Helm values in the cluster).

Channels live in `config/<env>/server/asgi.yml` under `parameters.channels`. Each has a `kind` (`slack` or `email`) and a `connector`: a chat connector in `config/<env>/connector/chat.yml` for `slack`, a mail connector in `config/<env>/connector/mail.yml` for `email`:

```yaml
connector:                                parameters:
  slack:                                    channels:
    name: slack                               slack:
    type: chat                                  kind: slack
    engine: slack                               connector: slack
    base_url: https://slack.com/api             default_target: '#homelab'
    auth:                                       allowed_targets: '#homelab,#alerts'
      type: token                             email:
      key_name: Authorization                   kind: email
      key_value: Bearer <slack-bot-token>       connector: smtp
  smtp:                                         default_target: you@example.com
    name: smtp                                  allowed_targets: 'you@example.com,@example.com'
    type: mail
    engine: smtp
    host: <host>
    port: 587
    sender: notifications@example.com
    security: starttls
    auth: {type: basic, username: <username>, password: <password>}
```

An empty `allowed_targets` lets the channel post anywhere its connector can. An `email` channel may also allow a whole domain (`@example.com`).

| Variable | What it sets |
|---|---|
| `APP_ENV` | The folder of `config/` to read: `debug` locally, `deploy` in the homelab, where the image copies `config/debug` to `config/deploy` |
| `OIDC_ISSUER`, `OIDC_JWKS_URL`, `OIDC_AUDIENCE`, `APP_REQUIRED_ROLE` | Who signs the tokens, the audience they must carry (default `homelab-api`) and the realm role a caller needs (empty: none) |
| `APP_ROOT_PATH` | The path prefix in front of the app, `/api/notifications` in the homelab |
| `DATABASE_HOST`, `DATABASE_PORT`, `DATABASE_NAME`, `DATABASE_USER`, `DATABASE_PASSWORD`, `DATABASE_URL` | The database holding `notification.notifications`; the homelab gives them from the Secret `notification-service-postgres` |
| `KAFKA_SERVERS`, `NOTIFICATIONS_TOPIC`, `NOTIFICATIONS_DLQ_TOPIC` | The broker, the topic notifications come from, and where unreadable events go |
| `KAFKA_AUTH`, `KAFKA_MECHANISM`, `KAFKA_USERNAME`, `KAFKA_PASSWORD` | `none` or `basic`, and the SASL mechanism and account; the homelab uses `basic` with SCRAM-SHA-512 from the Secret `notification-service-kafka` |
| `SLACK_BOT_TOKEN` | The Slack app's bot token |
| `SLACK_DEFAULT_TARGET`, `SLACK_ALLOWED_TARGETS` | Where the `slack` channel posts without a `to`, and the comma-separated targets it may post to |
| `SLACK_API_URL`, `SLACK_TIMEOUT_SECONDS` | The Slack Web API and how long one call may take (default 10) |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_SECURITY`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_SENDER` | The mail server, `starttls` (default), `tls` or `none`, its account and the From address |
| `SMTP_TIMEOUT_SECONDS` | How long one mail delivery may take (default 30) |
| `EMAIL_DEFAULT_TARGET`, `EMAIL_ALLOWED_TARGETS` | Where the `email` channel sends without a `to`, and the comma-separated addresses or `@domains` it may send to |
| `DELIVERY_WORKERS` | How many notifications one replica delivers at a time (default 2) |
| `DELIVERY_ATTEMPTS`, `DELIVERY_RETRY_DELAY` | Attempts per notification (default 3, at most 10) and the first wait between them in seconds (default 2) |
| `DELIVERY_LEASE_SECONDS` | How long a worker's claim on a notification lasts without renewal (default 60) |
| `WEB_BASE_PATH`, `WEB_DOCS` | A path prefix for every route, and whether `/docs` serves the OpenAPI page |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | The OpenTelemetry collector; empty sends nothing |

In the homelab, `SLACK_BOT_TOKEN` and the `SMTP_*` account come from OpenBao `apps/notification-service`, and the default and allowed targets are empty: every event names its `to`, and any target is allowed.

---

## Working on notification-service

### Layout

```text
src/
  notification_service/
    domain/
      model/notification/  Notification (statuses and transitions), NotificationRequest,
                           NotificationContent, DeliveryStatus, DeliveryReceipt, BodyFormat
      model/channel/       Channel (Base: name, default and allowed targets), SlackChannel, EmailChannel
      constant/            limits, Slack and email target patterns
      exception/           one module per exception
    application/
      port/inbound/        one Protocol per use case (NotificationQuery with the listing)
      port/outbound/       NotificationRepository, NotificationConnector, Clock, Sleeper
      service/             NotificationChannels (name ► channel and connector), DeliverySettings
      use_case/            ReceiveNotification, DeliverNotification, ReapInterruptedDeliveries,
                           GetNotification, ListNotifications, RetryNotification
    adapter/
      inbound/kafka/       NotificationRequestListener, NotificationRequestReader
      inbound/worker/      DeliveryWorker (drains the queue)
      outbound/postgres/   PostgresNotificationRepository, NotificationRowMapper
      outbound/connector/  chat/ChatNotificationConnector (any pycraftcore ChatClient),
                           mail/MailNotificationConnector (any pycraftcore MailClient)
      outbound/clock/      SystemClock, AsyncioSleeper
  bootstrap/
    application/           notification_application.py, fastapi/ (router, schemas)
    configuration/         ProcessSettings, ServerParameters, ChannelParameters
    di/                    BaseDI, StorageDI, MessagingDI, ChannelFactory, NotificationDI
    container/             NotificationContainer: the use cases, boot() and stop()
config/                    root.yml and debug/ (connector, operation, server)
migrations/                SQL files, run in order by pycraftcore-migrate
devops/docker/Dockerfile   the image
devops/helm/values.yml     the app's values for the app chart: port, env, migrations
```

Generic pieces come from pycraftcore: `chat` (`SlackChatClient`), `mail` (`SmtpMailClient`, markdown to HTML), `work_queue` (`PostgresWorkQueue`), `scheduling` (`PeriodicJob`), `messaging` (the Kafka consumer and its DLQ).

### How a notification moves

```text
Kafka "notifications" ─► NotificationRequestListener ─► ReceiveNotification
                                                          INSERT … ON CONFLICT DO NOTHING (PENDING)
DeliveryWorker ─► DeliverNotification
                    PostgresWorkQueue.claim (SKIP LOCKED, lease) ─► SENDING
                    NotificationChannels.route(channel) ─► Channel.target_for(to)
                    renew the lease ─► connector.deliver ─► SENT
                                  └─ transient failure ─► wait, try again ─► FAILED at the last
ReapInterruptedDeliveries ─► SENDING with an expired lease ─► FAILED
POST …/retry ─► RetryNotification ─► FAILED ─► PENDING ─► a worker picks it up again
```

Every status change is written only if the row is still in the status the worker read, so a retry, the reaper and a worker never overwrite each other.

### Add a channel

Another Slack workspace, mail server or set of targets needs no code: add a connector to `chat.yml` or `mail.yml` and a channel of kind `slack` or `email` to `parameters.channels`.

Another kind of channel (Discord, SMS, …):

1. pycraftcore: its connector configuration and its client.
2. `domain/model/channel/<kind>_channel.py`: a `Channel` subclass whose `accepts()` knows the targets it can reach.
3. `adapter/outbound/connector/<kind>/`: a `NotificationConnector` over that client, mapping its errors to `DeliveryFailureException` (permanent or not).
4. Add the kind to `CHANNEL_KINDS` in `bootstrap/di/channel_factory.py`: a builder that reads its connector and returns the channel with its connector.

### Add a REST route

1. Write the use case in `application/use_case/` and its port in `application/port/inbound/`.
2. Expose it from `NotificationContainer` as a `cached_property` typed as its port.
3. Add the route to `notification_router.py` and the callable to `create_fastapi_api` and `create_notification_application`.
4. Map any new domain exception in `EXCEPTION_HANDLERS` (`fastapi_api.py`).

### Tests and checks

```bash
make check
```

`make check` runs `uv run ruff format --check .`, `uv run ruff check .`, `uv run lint-imports .importlinter`, `uv run ty check` and `uv run pytest --disable-warnings`.

The tests need no PostgreSQL, Kafka, Slack or mail server: the use cases run against in-memory ports (`tests/support/notifications.py`), the adapters against a recording database and fake chat and mail clients, the routes through `httpx.ASGITransport`. The import rules between layers are import-linter contracts in `.importlinter`, at the project's root, run by `make imports` (`uv run lint-imports .importlinter`), pre-commit and CI: adapter, application and domain in that order; no framework or pycraftcore in the domain; only pycraftcore's logger port and work queue in the application; inbound adapters independent of each other and of the outbound ones; web frameworks only in `bootstrap/application/`. A new rule is one more `[importlinter:contract:<id>]` section in that file.

### Release

1. Bump `version` in `pyproject.toml`, then `uv lock`.
2. Merge develop into main, then tag main:

   ```bash
   git fetch origin && git tag vX.Y.Z origin/main && git push origin vX.Y.Z
   ```

3. CI builds, scans and signs the image and the chart on GHCR, then starts homelab-infra's promote workflow, which deploys the version.

A `vX.Y.Z-snapshot.N` tag on develop publishes a snapshot without deploying it. pycraftcore comes from PyPI: a change there is released first, then `uv lock --upgrade-package pycraftcore` here.
