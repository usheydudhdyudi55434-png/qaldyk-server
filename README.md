# Qaldyq: қоқыс шығарудың ақылды жүйесі

[![CI/CD](https://github.com/usheydudhdyudi55434-png/qaldyk-server/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/usheydudhdyudi55434-png/qaldyk-server/actions/workflows/ci-cd.yml)

Qaldyq — Алматы қаласындағы қоқыс контейнерлерін IoT датчиктер арқылы бақылайтын
және тұрғындардың өтініштерін өңдейтін веб-жүйе. Диспетчер картадан контейнерлердің
толу деңгейі мен өрт қаупін көреді, тұрғындар сайт немесе Telegram бот арқылы
өтініш қалдырады, жұмысшылар тапсырманы телефоннан орындайды.

Жоба DevOps тәсілімен әзірленген: Git тармақтары және pull request, Docker
контейнерлері, GitHub Actions CI/CD, Ansible мен Vagrant арқылы инфрақұрылым,
Prometheus, Grafana және Loki арқылы мониторинг пен журналдау.

## Мазмұны

- [Мүмкіндіктер](#мүмкіндіктер)
- [Архитектура](#архитектура)
- [Технологиялар](#технологиялар)
- [Жылдам іске қосу](#жылдам-іске-қосу)
- [Қоршаған орта айнымалылары](#қоршаған-орта-айнымалылары)
- [Сервистер мен порттар](#сервистер-мен-порттар)
- [CI/CD](#cicd)
- [Инфрақұрылым коды (Ansible, Vagrant)](#инфрақұрылым-коды-ansible-vagrant)
- [Мониторинг және журналдау](#мониторинг-және-журналдау)
- [Тестілеу](#тестілеу)
- [Жұмыс ағыны (Git)](#жұмыс-ағыны-git)
- [Жоба құрылымы](#жоба-құрылымы)
- [Құжаттар](#құжаттар)

## Мүмкіндіктер

| Кім | Не істей алады |
|---|---|
| Датчик (ESP32) | `POST /api/sensor/<id>/` арқылы толу деңгейін, температура мен газды жібереді ([docs/sensor-api.md](docs/sensor-api.md)) |
| Диспетчер | Картадағы контейнерлер, өрт қаупі туралы ескерту, аудандар, өтініштерді жұмысшыға тағайындау |
| Тұрғын | Фотосы бар өтініш, өтініш күйін бақылау, эко-ұпай әмияны, QR сканер, тазалық күндері |
| Жұмысшы | Тапсырмалар тізімі, орындалғанын фотомен растау, GPS орны |
| AI | Тұрғын фотосын Gemini немесе Claude арқылы талдап, қайталанған өтініштерді біріктіреді |
| Telegram бот | Өтініш қабылдау және күйі өзгергенде хабарлау |

Интерфейс үш тілде: қазақша (негізгі), орысша, ағылшынша.

## Архитектура

```mermaid
flowchart LR
    subgraph clients[Пайдаланушылар]
        S[ESP32 датчиктері]
        B[Браузер / PWA]
        T[Telegram]
    end

    subgraph host[Docker Compose: qaldyk-server]
        D[django<br/>Django 6.1 :8000]
        BOT[telegram-bot]
        PG[(postgres 18)]
        CF[cloudflared<br/>tunnel профилі]

        subgraph mon[Мониторинг және логтар]
            CA[cAdvisor :8080]
            BB[blackbox-exporter]
            P[Prometheus :9090]
            L[Loki]
            A[Alloy]
            G[Grafana :3000]
        end
    end

    S -- HTTP JSON --> D
    B -- HTTPS --> CF --> D
    T <--> BOT
    D --> PG
    BOT --> PG
    P -- /metrics --> D
    P --> CA
    P --> BB -- /healthz/ --> D
    A -- docker логтары --> L
    G --> P
    G --> L

    subgraph cicd[GitHub]
        GH[Репозиторий] --> GA[GitHub Actions]
        GA --> GHCR[(GHCR образдар)]
    end
    GA -- self-hosted runner + Ansible --> host
```

Толық схема мен компоненттердің сипаттамасы: [docs/architecture.md](docs/architecture.md).

## Технологиялар

| Қабат | Құрал |
|---|---|
| Backend | Python 3.13, Django 6.1, Django REST Framework |
| Frontend | Django шаблондары, ванилла JavaScript, Leaflet картасы, PWA |
| Дерекқор | PostgreSQL 18 |
| Контейнерлер | Docker, Docker Compose |
| CI/CD | GitHub Actions, GitHub Container Registry |
| IaC | Ansible (рөлдер: `common`, `docker`, `qaldyk`), Vagrant |
| Метрикалар | Prometheus, cAdvisor, blackbox-exporter, `prometheus-client` |
| Логтар | Grafana Loki, Grafana Alloy |
| Визуализация және ескерту | Grafana |

## Жылдам іске қосу

Қажет: Docker және Docker Compose v2.

```bash
git clone https://github.com/usheydudhdyudi55434-png/qaldyk-server.git
cd qaldyk-server
cp .env.example .env
# .env ішінде кем дегенде DJANGO_SECRET_KEY мен POSTGRES_PASSWORD толтырыңыз
docker compose up -d --build
docker compose exec django python manage.py migrate
docker compose exec django python manage.py createsuperuser
```

Тексеру:

```bash
curl http://localhost:8000/healthz/
# {"status": "ok", "database": "ok", "version": "dev"}
```

Сайт: http://localhost:8000, Grafana: http://localhost:3000 (алғашқы кіру `admin` / `admin`).

Тест контейнерлерін картаға қосу (Алматы бойынша 10 контейнер):

```bash
docker compose exec django python manage.py add_city_containers
```

Сайтты интернетке Cloudflare Tunnel арқылы шығару: `.env` ішіне
`CLOUDFLARE_TUNNEL_TOKEN` жазып, `docker compose --profile tunnel up -d`.

## Қоршаған орта айнымалылары

Барлығы `.env` файлында (git-ке түспейді). Үлгісі: [.env.example](.env.example).

| Айнымалы | Міндетті | Мағынасы |
|---|---|---|
| `DJANGO_SECRET_KEY` | иә | Django құпия кілті |
| `POSTGRES_PASSWORD` | иә | PostgreSQL құпия сөзі (postgres және django контейнерлері) |
| `DJANGO_DEBUG` | жоқ | `1` болса, runserver статика мен фотоларды өзі береді |
| `TUNNEL_HOST` | жоқ | Сайттың сыртқы домені (ALLOWED_HOSTS, CSRF) |
| `GEMINI_API_KEY`, `ANTHROPIC_API_KEY` | жоқ | Фотоны AI арқылы талдау |
| `TELEGRAM_BOT_TOKEN`, `TELEGRAM_BOT_USERNAME` | жоқ | Telegram бот |
| `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`, `VAPID_SUBJECT` | жоқ | PWA push-хабарламалары |
| `CLOUDFLARE_TUNNEL_TOKEN` | жоқ | Тұрақты Cloudflare Tunnel |
| `APP_VERSION` | жоқ | Образ құрастырылған коммит; оны Ansible орналастыру кезінде жазады |
| `POSTGRES_HOST`, `POSTGRES_PORT` | жоқ | Әдепкі `postgres:5432`; CI өз мәнін береді |

## Сервистер мен порттар

| Сервис | Контейнер | Порт | Рөлі |
|---|---|---|---|
| django | `qaldyk-django` | 8000 | Веб-қосымша, API, `/healthz/`, `/metrics` |
| telegram-bot | `qaldyk-telegram-bot` | — | Telegram Bot API-ді long polling арқылы тыңдайды |
| postgres | `qaldyk-postgres` | 127.0.0.1:5433 | Дерекқор |
| cloudflared | `qaldyk-cloudflared` | — | Тұрақты туннель (`tunnel` профилі) |
| cadvisor | `qaldyk-cadvisor` | 8080 | Контейнерлердің CPU, жад, желі, диск метрикалары |
| blackbox | `qaldyk-blackbox` | — | Беттердің қолжетімділігі мен жауап уақытын тексереді |
| prometheus | `qaldyk-prometheus` | 9090 | Метрикаларды 15 күн сақтайды |
| loki | `qaldyk-loki` | — | Логтарды 7 күн сақтайды |
| alloy | `qaldyk-alloy` | 127.0.0.1:12345 | Контейнер логтарын Loki-ге жібереді |
| grafana | `qaldyk-grafana` | 3000 | Дашбордтар мен ескертулер |

## CI/CD

Pipeline: [.github/workflows/ci-cd.yml](.github/workflows/ci-cd.yml).

```mermaid
flowchart LR
    PR[push / pull request] --> V[validate<br/>конфигтер]
    PR --> T[test<br/>Django + PostgreSQL]
    V --> BLD[build<br/>образ + smoke-тест]
    T --> BLD
    BLD -- тек main --> PUB[GHCR-ге жариялау]
    PUB -- DEPLOY_ENABLED=true --> DEP[deploy<br/>VM, Ansible]
```

| Кезең (job) | Не істейді |
|---|---|
| **validate** | `docker compose config`, `promtool check config`, Loki `-verify-config`, `alloy fmt`, blackbox `--config.check`, дашборд JSON, Ansible `--syntax-check` |
| **test** | Python 3.13 және тәуелділіктерді орнатады, аудармаларды құрастырады, `manage.py check`, `makemigrations --check`, PostgreSQL 18 сервисімен барлық тесттер, coverage есебі (артефакт) |
| **build** | Docker образын Buildx арқылы құрастырады (GitHub Actions кэші), postgres + django контейнерлерін көтеріп smoke-тест жасайды (`/healthz/`, `/`, `/login/`, `/admin/login/`) |
| публикация | `main`-ге push болғанда образ `ghcr.io/usheydudhdyudi55434-png/qaldyk-server:<sha>` және `:latest` тегтерімен жарияланады |
| **deploy** | Тестілік VM-дегі self-hosted runner `ansible/playbooks/deploy.yml` іске қосады; `/healthz/` жаңа коммитті көрсетпесе, алдыңғы нұсқа автоматты қайтарылады |

### Тестілік ортаға орналастыруды қосу

Тестілік VM NAT артында тұр, сондықтан GitHub оған тікелей қосыла алмайды. Оның орнына
VM-нің өзінде runner жұмыс істейді:

1. GitHub → Settings → Actions → Runners → **New self-hosted runner** (Linux x64) — бір реттік токенді көшіріңіз.
2. VM-де: `scripts/install-runner.sh <токен>` (runner `qaldyk-vm` белгісімен systemd қызметі ретінде орнатылады).
3. GitHub → Settings → Secrets and variables → Actions → **Variables**: `DEPLOY_ENABLED` = `true`.

Осыдан кейін `main`-ге әр біріктіру VM-ге автоматты түрде орналастырылады.

## Инфрақұрылым коды (Ansible, Vagrant)

```
ansible/
├── ansible.cfg
├── inventory/
│   ├── hosts.yml        # тестілік VM (SSH, 127.0.0.1:2222)
│   └── ci.yml           # CI deploy: runner VM-нің өзінде, local байланыс
├── playbooks/
│   ├── site.yml         # таза серверді дайындау + орналастыру
│   └── deploy.yml       # бір коммитті орналастыру, қате болса rollback
└── roles/
    ├── common/          # пакеттер, уақыт белдеуі, chrony (makestep)
    ├── docker/          # Docker Engine, Compose v2, Buildx, docker тобы
    └── qaldyk/          # git checkout, .env (кездейсоқ құпиялармен), compose, migrate, healthz
```

Ansible Linux-та (немесе WSL-де) іске қосылады:

```bash
cd ansible
ansible-playbook playbooks/site.yml                              # серверді толық баптау
ansible-playbook playbooks/deploy.yml -e qaldyk_version=main     # тек жаңа нұсқа
ansible-playbook playbooks/deploy.yml -e qaldyk_version=<sha>    # нақты коммитке қайту
```

Playbook-тар идемпотентті: қайта іске қосқанда тек өзгергені ғана өзгереді.
Бар `.env` ешқашан қайта жазылмайды.

**Vagrant** бүкіл стекті таза Ubuntu 24.04 виртуалды машинасында нөлден көтереді
(Ansible VM ішінде `ansible_local` арқылы жұмыс істейді, сондықтан Windows-та да жүреді):

```bash
vagrant up            # VM жасап, ansible/playbooks/site.yml орындайды
vagrant provision     # өзгерістен кейін playbook-ты қайта іске қосу
vagrant destroy -f    # VM-ді жою
```

Vagrant VM-і: сайт http://localhost:18000, Grafana http://localhost:13000, Prometheus http://localhost:19090.

## Мониторинг және журналдау

| Не бақыланады | Қайдан | Grafana |
|---|---|---|
| Сайттың қолжетімділігі, 24 сағаттық SLA | blackbox → `probe_success` | «Qaldyq қосымшасы» |
| Беттердің жауап уақыты | blackbox → `probe_duration_seconds` | «Qaldyq қосымшасы» |
| Сұраныстар саны, маршрут және жауап коды бойынша | Django → `qaldyk_http_requests_total` | «Qaldyq қосымшасы» |
| Сұраныс өңдеу уақыты p50/p95/p99 | Django → `qaldyk_http_request_duration_seconds` | «Qaldyq қосымшасы» |
| Қателер (5xx, ерекше жағдайлар) | Django → `qaldyk_http_exceptions_total` | «Qaldyq қосымшасы» |
| Контейнерлер мен өтініштер саны | Django → `qaldyk_containers`, `qaldyk_resident_requests` | «Qaldyq қосымшасы» |
| Әр контейнердің CPU, жады, желісі, дискі | cAdvisor | «Docker контейнерлерінің ресурстары» |
| Барлық контейнерлердің логтары | Alloy → Loki | «Qaldyq қосымшасы» → Логтар, Explore |

`/metrics` тек Docker желісінің ішінен ашылады: Cloudflare немесе прокси арқылы келген
сұранысқа 404 қайтады.

Ескерту ережелері ([grafana/provisioning/alerting](grafana/provisioning/alerting)):

| Ереже | Шарт |
|---|---|
| Сайт қолжетімсіз | кез келген blackbox тексерісі 1 минут бойы сәтсіз |
| Сервер қателері көп | 5 минут бойы сұраныстардың 5%-дан астамы 5xx |
| Жауап уақыты ұзақ | 5 минут бойы p95 > 2 с |
| Контейнер тоқтады | жұмыс істеп тұрған контейнерлер 5-тен аз |
| CPU / жад жоғары | контейнер шектен асқанда |

Логтарды іздеу мысалдары (Grafana → Explore → Loki):

```logql
{service="django", level="ERROR"}
{service="django"} |= "Traceback"
sum by (service) (count_over_time({service=~".+"}[5m]))
```

Толығырақ: [docs/monitoring.md](docs/monitoring.md).

## Тестілеу

```bash
docker compose exec django python manage.py test           # барлық тесттер
docker compose exec django python manage.py test sensor.test_monitoring
```

CI-да тесттер coverage-пен іске қосылады, есеп `coverage` артефактында сақталады.
Тестілеу нәтижелерінің кестесі: [docs/testing.md](docs/testing.md).

## Жұмыс ағыны (Git)

Жобаны бір адам әзірлейді, бірақ команда жұмысына дайын тәртіп сақталады:

- `main` әрқашан орналастыруға дайын; оған тікелей push жасалмайды.
- Әр өзгеріс жеке тармақта (`feature/...`, `fix/...`) әзірленіп, pull request арқылы біріктіріледі.
- PR CI/CD-ден өтпейінше біріктірілмейді (branch protection).
- Коммит хабарламалары ағылшынша, бұйрық райында: `Add ...`, `Fix ...`.
- Шығарылымдар тегпен белгіленеді (`v1-konkurs`).

Толығырақ: [CONTRIBUTING.md](CONTRIBUTING.md).

## Жоба құрылымы

```
qaldyk-server/
├── .github/                 # CI/CD workflow, PR үлгісі
├── alloy/                   # логтарды жинау конфигі
├── ansible/                 # серверді баптау және орналастыру
├── blackbox/                # қолжетімділік тексерісінің модульдері
├── docs/                    # архитектура, мониторинг, тестілеу, есеп
├── grafana/                 # дерек көздері, дашбордтар, ескертулер (provisioning)
├── locale/                  # орыс және ағылшын аудармалары
├── loki/                    # логтар қоймасының конфигі
├── prometheus/              # метрика жинау конфигі
├── qaldyk/                  # Django жобасы: settings, urls, monitoring
├── scripts/                 # CI және runner скрипттері
├── sensor/                  # негізгі Django қосымшасы: модельдер, view, шаблондар, тесттер
├── Dockerfile
├── docker-compose.yml
├── Vagrantfile
├── requirements.txt         # іске қосуға қажет тәуелділіктер
└── requirements-dev.txt     # тест және CI құралдары
```

## Құжаттар

| Құжат | Мазмұны |
|---|---|
| [docs/architecture.md](docs/architecture.md) | Мақсат, талаптар, архитектура, компоненттер |
| [docs/monitoring.md](docs/monitoring.md) | Мониторинг, логтар, ескертулер |
| [docs/testing.md](docs/testing.md) | Тестілеу нәтижелері және қорытынды |
| [docs/sensor-api.md](docs/sensor-api.md) | Датчик API және өрт қаупінің белгілері |
| [docs/Qaldyq_esep_Zharden.docx](docs/Qaldyq_esep_Zharden.docx) | Жоба есебі |
| `docs/*.drawio` | Дерекқор және өтініштер схемалары |
