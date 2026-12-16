.PHONY: test e2e

# Fast tests with a stand-in agent. No model is called. About a minute and a half.
test:
	python3 -m unittest discover -s tests -p "test_miki.py" -v

# One end-to-end run with Claude Code on Haiku, on the same two tiny projects. About a minute.
e2e:
	MIKI_E2E=1 python3 -m unittest discover -s tests -p "test_e2e.py" -v
