PYTHON ?= python3

.PHONY: test examples bench sanitize

test:
	$(PYTHON) -m unittest discover -s tests -v

examples:
	@set -e; for example in examples/*.rtk examples/moduller/main.rtk; do $(PYTHON) retak build "$$example"; done

bench:
	$(PYTHON) benchmarks/run.py

sanitize:
	CC="$(CC) -DRK_CHECK_LEAKS -fsanitize=address,undefined -fno-sanitize-recover=all" $(MAKE) test

.PHONY: package
package:
	$(PYTHON) tools/package.py

.PHONY: desktop test-desktop
desktop:
	$(PYTHON) tools/desktop_package.py

test-desktop: desktop
	xvfb-run -a $(PYTHON) tests/desktop_smoke.py

.PHONY: web test-web
web:
	$(PYTHON) tools/web_package.py

test-web:
	$(PYTHON) tests/web_smoke.py

.PHONY: learn
learn: package
	$(PYTHON) retak web build learn/index.rtk -o build/learn
	cat learn/browser.js >> build/learn/index.js
	cat learn/academy.js learn/studio.js >> build/learn/index.js
	$(PYTHON) tools/playground.py
	$(PYTHON) tools/reference.py

.PHONY: learn-package
learn-package: learn
	mkdir -p dist
	$(PYTHON) -m zipfile -c dist/Retak-0.6.2-akademi.zip build/learn
