# Әзірлеу тәртібі

Жобаны қазір бір адам әзірлейді. Төмендегі тәртіп жаңа қатысушы қосылғанда да
өзгеріссіз жұмыс істейді.

## Тармақтар

| Тармақ | Мақсаты |
|---|---|
| `main` | Әрқашан орналастыруға дайын. Тікелей push жасалмайды |
| `feature/<қысқа-атау>` | Жаңа мүмкіндік, мысалы `feature/fire-risk-signs` |
| `fix/<қысқа-атау>` | Қатені түзету |
| `devops/<қысқа-атау>` | Инфрақұрылым, CI/CD, мониторинг |

## Өзгеріс енгізу

```bash
git switch main && git pull
git switch -c feature/my-change
# ... код ...
docker compose exec django python manage.py test
git commit -m "Add ..."
git push -u origin feature/my-change
```

Содан кейін GitHub-та `main`-ге pull request ашылады. PR сипаттамасы үлгіден
([.github/pull_request_template.md](.github/pull_request_template.md)) толтырылады.

## Біріктіру шарттары

- CI/CD pipeline-ның `validate`, `test`, `build` кезеңдері жасыл.
- Жаңа логика тестпен жабылған.
- Модель өзгерсе, миграция бірге қосылған (`makemigrations --check` тексереді).
- `.env`, кілттер, токендер коммитке түспеген.

Біріктіру тәсілі: **Merge commit** (тармақ тарихы сақталады).

## Branch protection (GitHub баптауы)

Settings → Branches → `main` үшін ереже:

- Require a pull request before merging
- Require status checks to pass: `Конфигурацияларды тексеру`, `Тесттер (Django + PostgreSQL)`, `Docker образы және smoke-тест`
- Do not allow bypassing the above settings

## Коммит хабарламалары

Ағылшынша, бұйрық райында, 72 таңбадан аспайды, не өзгергенін емес, не үшін
өзгергенін айтады: `Detect fire risk signs in containers and alert the dispatcher`.

## Шығарылымдар

Маңызды нұсқалар annotated тегпен белгіленеді: `git tag -a v1.1 -m "..."`.
Әр орналастырылған образ коммит хэшімен тегтеледі, сондықтан кез келген нұсқаға
`ansible-playbook playbooks/deploy.yml -e qaldyk_version=<sha>` арқылы қайтуға болады.
