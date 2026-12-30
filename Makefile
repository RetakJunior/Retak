PYTHON ?= python3

.PHONY: test examples bench sanitize

test:
	$(PYTHON) -m unittest discover -s tests -v

examples:
	@set -e; for example in examples/*.rtk; do $(PYTHON) retak build "$$example"; done

bench:
	$(PYTHON) benchmarks/run.py

sanitize:
	CC="$(CC) -fsanitize=address,undefined -fno-sanitize-recover=all" $(MAKE) test
