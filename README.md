# Triangulação de Delaunay - Algoritmo Incremental

Este projeto implementa o algoritmo incremental de triangulação de Delaunay com busca linear para localização de triângulos.

## Características

- Implementação do algoritmo incremental de Delaunay
- Busca linear para localização de triângulos
- Análise de performance com diferentes tamanhos de nuvens de pontos
- Geração de gráficos de triangulação e análise de complexidade
- Testes estatísticos com múltiplas execuções

## Estrutura do Projeto

- `delaunay.py` - Implementação principal do algoritmo
- `dados.csv` - Dados de performance coletados
- `relatorio.txt` - Relatório estatístico dos resultados
- `performance_triangulacao.png` - Gráfico de análise de complexidade
- `triangulacao_delaunay_*.png` - Gráficos individuais de triangulação

## Como Executar

```bash
python delaunay.py
```

## Resultados

O algoritmo apresenta complexidade aproximada deO(n^1.4) devido à busca linear utilizada na localização de triângulos, conforme demonstrado na análise experimental.

## Autor

Laércio Lucchesi - INF2604 Geometria Computacional