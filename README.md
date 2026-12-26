# Otimização de entregas com caminhões e drones

Pesquisa e implementação em **C** de algoritmos para roteamento e escalonamento de entregas. O trabalho evolui de protótipos do caixeiro viajante para problemas em que caminhão e drones atendem clientes em paralelo. O projeto mais completo é o [PDSTSP-C com Simulated Annealing](simulateAneelingPDSTSPC-C/README.md): ele combina construção de soluções, busca local, perturbações e refinamento por Branch and Bound, com experimentos reproduzíveis. A [versão em artigo](simulateAneelingPDSTSPC-C/artigo_sbpo/artigo_inicial.pdf) apresenta o método e a ablação fatorial.

> **Para quem avalia o portfólio:** este repositório demonstra modelagem combinatória, programação em C11, avaliação de algoritmos sob orçamento de tempo, testes de viabilidade e comunicação cuidadosa de resultados. Comece pelo [resumo técnico](simulateAneelingPDSTSPC-C/docs/PORTFOLIO.md) e pelo [guia do código](simulateAneelingPDSTSPC-C/docs/GUIA_CODIGO.md).

## O problema e a dificuldade técnica

No PDSTSP-C, cada cliente deve ser atendido uma vez, pelo caminhão ou por uma missão de drones. Uma missão pode ocupar vários drones ao mesmo tempo. O objetivo é minimizar o **makespan**: o maior tempo de conclusão entre a rota do caminhão e o cronograma das missões.

Uma rota menor não garante uma solução melhor: transferir clientes para os drones pode criar conflitos de capacidade ou atrasar a última missão. O algoritmo precisa decidir, em conjunto, **atribuição de clientes, ordem da rota, ordem das missões e quantidade de drones por missão**. Essa dependência entre decisões tornou a avaliação de cada candidato e a preservação de soluções viáveis partes centrais da implementação.

## Competências demonstradas, com evidências

| Competência | Aplicação no projeto |
|---|---|
| **C11 e engenharia de dados** | Leitura das instâncias, matrizes de tempos, estruturas de solução, alocação e liberação de memória em [`lerInstancias.c`](simulateAneelingPDSTSPC-C/lerInstancias.c) e [`main.h`](simulateAneelingPDSTSPC-C/main.h). |
| **Otimização combinatória** | Construção, vizinhanças, avaliação do makespan e escalonamento de drones em [`cv.c`](simulateAneelingPDSTSPC-C/cv.c); Simulated Annealing com calibração, aceitação probabilística, pesos adaptativos e diversidade em [`SA.c`](simulateAneelingPDSTSPC-C/SA.c). |
| **Decisões sob restrição de tempo** | Remoção parcial com reparo regret-2, acionada após estagnação, e refinamento limitado por nós e prazo. O histórico de [experimentos](simulateAneelingPDSTSPC-C/docs/EXPERIMENTOS.md) registra alternativas que custaram mais do que ajudaram. |
| **Validação e reprodutibilidade** | Sementes, certificados de solução, verificação independente em Python, testes em C e executor retomável em [`experiments/`](simulateAneelingPDSTSPC-C/experiments/README.md). |
| **Análise crítica** | Comparações pareadas, separação entre gap para referência e prova de otimalidade, além de [limitações documentadas](simulateAneelingPDSTSPC-C/docs/PORTFOLIO.md). |

## Uma decisão de projeto: sair de mínimos locais

Quando a busca estagna, uma pequena alteração na rota pode ser insuficiente para mudar a distribuição de trabalho entre caminhão e drones. Foi implementada uma perturbação que remove de 5% a 15% dos clientes e os reinsere. O reparo **regret-2** prioriza clientes que perderiam mais ao deixar passar sua melhor classe de recurso. Isso exige recalcular alternativas a cada inserção e dar atenção especial a clientes que só têm uma opção viável.

O ganho teve de ser medido junto com seu custo. O [artigo](simulateAneelingPDSTSPC-C/artigo_sbpo/artigo_inicial.tex) apresenta uma ablação com **60 instâncias, cinco sementes pareadas e quatro tratamentos (1.200 buscas)**, cruzando regret-2 e B&B periódico. Com regret-2 ligado, acrescentar B&B reduziu o gap médio para a referência de 2025 de **2,057%** para **1,893%**, enquanto o tempo médio passou de **2,073 s** para **2,238 s**. O B&B venceu em 44 pares, empatou em 219 e perdeu em 37. Os 1.200 certificados foram validados independentemente. [Protocolo e análise reproduzível](simulateAneelingPDSTSPC-C/docs/RESULTADOS_FATORIAL_ATUAL.md).

Esses números descrevem **essa amostra e esse protocolo**. As referências são limites superiores arquivados, não necessariamente ótimos comprovados. O intervalo de sensibilidade por instância para o efeito do B&B com regret-2 inclui zero; não há base para afirmar ganho geral. O B&B altera apenas as quantidades de drones sob atribuição e ordem de missões fixas, sem resolver exatamente o problema completo. Sem regret-2, ligar B&B elevou o gap médio de 2,215% para 2,299%. O [catálogo de decisões](simulateAneelingPDSTSPC-C/docs/EXPERIMENTOS.md) inclui resultados favoráveis e desfavoráveis.

## Como explorar o repositório

| Pasta | Papel |
|---|---|
| [`simulateAneelingPDSTSPC-C/`](simulateAneelingPDSTSPC-C/README.md) | Solver principal, testes, dados e infraestrutura experimental do PDSTSP-C. |
| [`simulateAneelingPDSVRP-C/`](simulateAneelingPDSVRP-C/README.md) | Extensão de pesquisa para múltiplos caminhões e drones; documentação e execução próprias. |
| [`PDSTSP-C/`](PDSTSP-C/README.md) e `PDSTSP-C_Oficial/` | Leitura, pré-processamento e exploração anterior do problema e de suas instâncias. |
| `cv_1/`, `cv_2(meta_heuristicas)/`, `TSP-D/` | Etapas anteriores de estudo de roteamento, busca e heurísticas. |

Para reproduzir o caminho principal, entre em `simulateAneelingPDSTSPC-C/`. Com GCC no `PATH`:

```powershell
gcc -O2 -std=c11 -Wall -Wextra -pedantic main.c cv.c lerInstancias.c SA.c -lm -o benchmark.exe
.\benchmark.exe
python tests/executar.py
```

O executável percorre as 60 instâncias; Python é necessário para os testes e experimentos, não para o solver. Para uma visão do protocolo automatizado, consulte o [README dos experimentos](simulateAneelingPDSTSPC-C/experiments/README.md) antes de iniciar o perfil completo, que é computacionalmente longo.

## Contexto para recrutadores

Este README destaca **problema, contribuição técnica, decisões difíceis, evidência mensurável e limites** porque orientações de portfólio para tecnologia recomendam mostrar trabalho real e como a pessoa resolveu problemas, além de identificar claramente o papel e os resultados do projeto ([UCA Career Services](https://uca.edu/career/files/2026/07/UCA-Portfolio-Guide.pdf); [relato de um gestor de contratação em engenharia](https://blog.alishahnovin.com/2022/07/faqs-of-software-engineering-hiring.html)). O código e os relatórios vinculados permitem examinar cada afirmação em detalhe.
