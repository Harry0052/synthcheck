.PHONY: demo demo-test
demo:
	python3 -m http.server 8000 --bind 127.0.0.1 --directory demo
demo-test:
	node --test demo/tests/*.test.mjs
