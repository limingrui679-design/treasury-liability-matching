PYTHON ?= python
.PHONY: verify reproduce analyze
verify:
	$(PYTHON) -m tools.check
reproduce:
	$(PYTHON) -m tools.reproduce
analyze:
	$(PYTHON) -m tools.run
	$(PYTHON) -m tools.reserve
	$(PYTHON) -m tools.plot
