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
	$(PYTHON) -m zipfile -c dist/Retak-0.8.0-akademi.zip build/learn

.PHONY: play test-game
GODOT ?= $(or $(wildcard $(CURDIR)/build/godot/Godot_v4.4.1-stable_linux.x86_64),$(shell command -v godot4 || command -v godot))

play:
	GODOT="$(GODOT)" $(PYTHON) retak game run examples/iki_ufuk

test-game:
	@test -n "$(GODOT)" || { echo "Godot 4.4.1 gerekli"; exit 1; }
	GODOT="$(GODOT)" $(PYTHON) -m unittest discover -s tests -p test_game.py -v
	GODOT="$(GODOT)" $(PYTHON) -m unittest discover -s tests -p test_studio.py -v

.PHONY: studio
studio:
	@test -f build/studio/main.rtk || $(PYTHON) retak game init build/studio
	GODOT="$(GODOT)" $(PYTHON) retak game edit build/studio
