COMPOSE := docker compose -f $(CURDIR)/../docker-compose.yml --env-file $(CURDIR)/.env

.PHONY: up down rebuild logs test migrate

run:
	$(COMPOSE) up -d

stop:
	$(COMPOSE) down

rerun:
	$(COMPOSE) down
	$(COMPOSE) up -d --build

logs:
	$(COMPOSE) logs -f

test:
	$(COMPOSE) exec web pytest -q

migrate:
	$(COMPOSE) exec web python manage.py migrate --noinput
