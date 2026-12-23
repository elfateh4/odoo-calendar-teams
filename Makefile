MODULE := calendar_teams_integration

.PHONY: up down restart logs ps shell db-shell install update

up: ## start Odoo and PostgreSQL in the background
	docker compose up -d

down: ## stop the stack
	docker compose down

restart: ## restart Odoo only
	docker compose restart odoo

logs: ## follow Odoo logs
	docker compose logs -f odoo

ps: ## show running containers
	docker compose ps

shell: ## open an Odoo shell
	docker compose exec odoo odoo shell -d odoo

db-shell: ## open psql
	docker compose exec db psql -U odoo -d odoo

install: ## install the module from the command line
	docker compose exec odoo odoo -d odoo -i $(MODULE) --stop-after-init

update: ## upgrade the module after a code change
	docker compose exec odoo odoo -d odoo -u $(MODULE) --stop-after-init
