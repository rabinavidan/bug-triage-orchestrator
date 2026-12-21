# Bug Triage Orchestrator - mini POC
RUN_ID ?= $(shell date +%Y%m%d-%H%M%S)

.PHONY: up down test-unit test-e2e fault-pricing reset demo-fail clean

up:            ## start the demo app
	docker compose up -d --build demo-app

down:
	docker compose down

test-unit:     ## unit tests, no Docker needed
	python -m pytest tests/unit -q

test-e2e:      ## Playwright tests in the runner container, HAR + trace saved to artifacts/$(RUN_ID)
	RUN_ID=$(RUN_ID) docker compose run --rm runner

fault-pricing: ## inject a known fault: /api/pricing returns 500
	curl -s -X POST localhost:8080/__faults -H 'content-type: application/json' -d '{"pricing_500": true}'

reset:         ## turn all faults off
	curl -s -X POST localhost:8080/__faults/reset

demo-fail: up  ## green run, then a run with the pricing fault
	$(MAKE) reset
	$(MAKE) test-e2e RUN_ID=green
	$(MAKE) fault-pricing
	-$(MAKE) test-e2e RUN_ID=red
	$(MAKE) reset

clean:
	rm -rf artifacts/*
