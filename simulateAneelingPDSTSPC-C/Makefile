# Atalhos da infraestrutura experimental (o build original do projeto continua
# sendo o comando gcc documentado no README principal).
# No Windows sem make, use: python experiments/scripts/compilar.py
PYTHON ?= python3

.PHONY: benchmark experiments experiments-test experiments-quick experiments-standard experiments-full

CC ?= gcc
CFLAGS ?= -O2 -std=c11 -Wall -Wextra -pedantic

benchmark: main.c main.h SA.c SA.h cv.c cv.h lerInstancias.c lerInstancias.h
	$(CC) $(CFLAGS) main.c cv.c lerInstancias.c SA.c -lm -o benchmark.exe

experiments:
	$(PYTHON) experiments/scripts/compilar.py

experiments-test: experiments
	$(PYTHON) experiments/tests/teste_estatistica.py
	$(PYTHON) experiments/tests/teste_regressao_original.py --rapido
	$(PYTHON) experiments/tests/teste_motor.py

experiments-quick: experiments
	$(PYTHON) experiments/scripts/executar_experimentos.py --profile quick

experiments-standard: experiments
	$(PYTHON) experiments/scripts/executar_experimentos.py --profile standard --resume

experiments-full: experiments
	$(PYTHON) experiments/scripts/executar_experimentos.py --profile full --resume
