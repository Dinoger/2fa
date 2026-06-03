.PHONY: up down build logs ps test lint clean

# Запустить все сервисы
up:
	docker compose up -d

# Остановить все сервисы
down:
	docker compose down

# Пересобрать и запустить
build:
	docker compose up -d --build

# Логи всех сервисов
logs:
	docker compose logs -f

# Статус контейнеров
ps:
	docker compose ps

# Запустить тесты
test:
	docker compose exec otp-service python -m pytest

# Проверить синтаксис Python-файлов
lint:
	@echo "=== Проверка синтаксиса ==="
	@for f in $$(find . -name "*.py" -not -path "./.idea/*"); do \
		python -c "import py_compile; py_compile.compile('$$f', doraise=True)" || exit 1; \
	done
	@echo "OK"

# Очистить volumes
clean:
	docker compose down -v

# Запустить один модуль мессенджера (пример: make run-module MODULE=telegram)
run-module:
	docker compose up -d messenger-$(MODULE)

# Перезапустить модуль
restart-module:
	docker compose restart messenger-$(MODULE)
