import math
import random
import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Set, Tuple

Ponto = Tuple[float, float]
TrianguloIndices = Tuple[int, int, int]

# ============================================================================
# CONFIGURAÇÕES DO PROGRAMA
# ============================================================================
# 
# - NUM_EXECUCOES_POR_TESTE: Número de execuções para cada teste 
# - VALORES_N_PARA_TESTE: Lista com valores de n (número de pontos) para testar
# - LIMITE_QUADRADO: Tamanho do quadrado [-LIMITE_QUADRADO, +LIMITE_QUADRADO] onde os pontos são gerados
# - ESCALA_TRIANGULO_ENVOLVENTE: Escala M do triângulo envolvente
# - BATCH_INSERCAO: Tamanho do bloco embaralhado para ordem de inserção (para evitar degenerações) 
#
# ============================================================================


# Configurações de teste de performance
NUM_EXECUCOES_POR_TESTE = 100  # Número de execuções para cada valor de n
#VALORES_N_PARA_TESTE = [8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096, 8192, 16384, 32768, 65536, 131072, 262144, 524288, 1048576]
VALORES_N_PARA_TESTE = [8, 16, 32, 64, 128, 256, 512, 1024]
LIMITE_QUADRADO = 100.0  # Limite do quadrado [-LIMITE_QUADRADO, +LIMITE_QUADRADO] onde os pontos são gerados

# Configuração do triângulo envolvente
ESCALA_TRIANGULO_ENVOLVENTE = 3.0  # Escala M do triângulo envolvente

def gerar_pontos_aleatorios(n: int, limite: float = 1.0) -> List[Ponto]:
    """Gera n pontos aleatórios no quadrado [-limite, +limite]."""
    random.seed()
    return [(random.uniform(-limite, limite), random.uniform(-limite, limite)) for _ in range(n)]


def orientacao(a: Ponto, b: Ponto, c: Ponto) -> float:
    """Calcula a orientação (determinante) dos pontos a, b, c."""
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def teste_circulo_vazio(a: Ponto, b: Ponto, c: Ponto, d: Ponto) -> float:
    """Testa se o ponto d está dentro do circuncírculo dos pontos a, b, c."""
    ax, ay = a[0] - d[0], a[1] - d[1]
    bx, by = b[0] - d[0], b[1] - d[1]
    cx, cy = c[0] - d[0], c[1] - d[1]

    det = (
        (ax * ax + ay * ay) * (bx * cy - by * cx)
        - (bx * bx + by * by) * (ax * cy - ay * cx)
        + (cx * cx + cy * cy) * (ax * by - ay * bx)
    )
    if orientacao(a, b, c) < 0.0:
        det = -det
    return det


@dataclass
class Triangulo:
    """Representa um triângulo na triangulação de Delaunay."""

    vertices: TrianguloIndices
    vizinhos: List[Optional[int]] = field(default_factory=lambda: [None, None, None])
    ativo: bool = True

    def indice_do_vizinho(self, vizinho_id: int) -> Optional[int]:
        for i, vid in enumerate(self.vizinhos):
            if vid == vizinho_id:
                return i
        return None


def localizar_triangulo(ponto: Ponto, triangulos: Dict[int, Triangulo], triangulos_ativos: Set[int], pontos: List[Ponto]) -> int:
    """Localiza o triângulo ativo que contém o ponto."""
    for tri_id in triangulos_ativos:
        tri = triangulos.get(tri_id)
        if tri is None or not tri.ativo:
            continue
        if ponto_em_triangulo(ponto, tri, pontos):
            return tri_id



def ponto_em_triangulo(p: Ponto, tri: Triangulo, pontos: Sequence[Ponto]) -> bool:
    """Verifica se o ponto está no interior (ou borda) do triângulo."""
    a, b, c = (pontos[idx] for idx in tri.vertices)
    o1 = orientacao(a, b, p)
    o2 = orientacao(b, c, p)
    o3 = orientacao(c, a, p)
    tem_pos = o1 > 0.0 or o2 > 0.0 or o3 > 0.0
    tem_neg = o1 < 0.0 or o2 < 0.0 or o3 < 0.0
    return not (tem_pos and tem_neg)




def ponto_em_circuncirculo(p: Ponto, tri: Triangulo, pontos: Sequence[Ponto]) -> bool:
    a, b, c = (pontos[idx] for idx in tri.vertices)
    return teste_circulo_vazio(a, b, c, p) > 0.0


def encontrar_triangulos_violadores(
    ponto: Ponto,
    tri_inicial: int,
    triangulos: Dict[int, Triangulo],
    pontos: Sequence[Ponto],
) -> Tuple[List[Dict[str, Optional[int]]], Set[int]]:
    """Determina os triângulos cujo circuncírculo contém o ponto e as arestas da fronteira correspondente."""
    if tri_inicial not in triangulos:
        return [], set()
    triangulos_violadores: Set[int] = set()
    pilha = [tri_inicial]
    visitados: Set[int] = set()
    while pilha:
        tri_id = pilha.pop()
        if tri_id in visitados:
            continue
        visitados.add(tri_id)
        tri = triangulos.get(tri_id)
        if tri is None or not tri.ativo:
            continue
        if not ponto_em_circuncirculo(ponto, tri, pontos):
            continue
        triangulos_violadores.add(tri_id)
        for viz in tri.vizinhos:
            if viz is not None:
                pilha.append(viz)
    arestas_fronteira: List[Dict[str, Optional[int]]] = []
    for tri_id in triangulos_violadores:
        tri = triangulos[tri_id]
        for indice in range(3):
            viz = tri.vizinhos[indice]
            if viz is None or viz not in triangulos_violadores:
                a = tri.vertices[(indice + 1) % 3]
                b = tri.vertices[(indice + 2) % 3]
                arestas_fronteira.append(
                    {
                        "a": a,
                        "b": b,
                        "triangulo": tri_id,
                        "indice": indice,
                        "vizinho": viz,
                    }
                )
    return arestas_fronteira, triangulos_violadores


def ordenar_vertices_fronteira(adjacencia: Dict[int, List[int]], pontos: Sequence[Ponto]) -> List[int]:
    """Reconstrói a ordem anti-horária dos vértices da fronteira da região de reconstrução."""
    if not adjacencia:
        return []
    inicio = next(iter(adjacencia))
    ordem: List[int] = []
    atual = inicio
    anterior: Optional[int] = None
    while True:
        ordem.append(atual)
        vizinhos = adjacencia[atual]
        proximo: Optional[int] = None
        for vizinho in vizinhos:
            if vizinho != anterior:
                proximo = vizinho
                break
        if proximo is None or proximo == inicio:
            break
        anterior, atual = atual, proximo
    if len(ordem) != len(adjacencia):
        restantes = [v for v in adjacencia if v not in ordem]
        ordem.extend(restantes)
    area = 0.0
    for i, vid in enumerate(ordem):
        p1 = pontos[vid]
        p2 = pontos[ordem[(i + 1) % len(ordem)]]
        area += p1[0] * p2[1] - p2[0] * p1[1]
    if area < 0.0:
        ordem.reverse()
    return ordem


def mapa_vizinhos_por_aresta(tri: Triangulo) -> Dict[Tuple[int, int], Optional[int]]:
    """Retorna mapa da aresta (ordenada) para o vizinho oposto."""
    return {
        tuple(sorted((tri.vertices[(i + 1) % 3], tri.vertices[(i + 2) % 3]))): tri.vizinhos[i]
        for i in range(3)
    }


def atualizar_vizinho(
    triangulos: Dict[int, Triangulo],
    tri_id: Optional[int],
    antigo: int,
    novo: int,
) -> None:
    """Atualiza referência de vizinhança caso o triângulo exista."""
    if tri_id is None:
        return
    tri = triangulos.get(tri_id)
    if tri is None:
        return
    indice = tri.indice_do_vizinho(antigo)
    if indice is not None:
        tri.vizinhos[indice] = novo


def realizar_flip(
    tri_a_id: int,
    indice_aresta: int,
    triangulos: Dict[int, Triangulo],
    pontos: Sequence[Ponto],
) -> List[Tuple[int, int]]:
    """Executa um flip 2-2 entre triângulos adjacentes e devolve novas verificações."""
    tri_a = triangulos[tri_a_id]
    tri_b_id = tri_a.vizinhos[indice_aresta]
    if tri_b_id is None:
        return []
    tri_b = triangulos.get(tri_b_id)
    if tri_b is None or not tri_b.ativo:
        return []
    indice_b = tri_b.indice_do_vizinho(tri_a_id)
    if indice_b is None:
        return []

    p = tri_a.vertices[indice_aresta]
    a = tri_a.vertices[(indice_aresta + 1) % 3]
    b = tri_a.vertices[(indice_aresta + 2) % 3]
    q = tri_b.vertices[indice_b]

    edges_a = mapa_vizinhos_por_aresta(tri_a)
    edges_b = mapa_vizinhos_por_aresta(tri_b)

    viz_p_a = edges_a.get(tuple(sorted((p, a))))
    viz_p_b = edges_a.get(tuple(sorted((p, b))))
    viz_q_a = edges_b.get(tuple(sorted((q, a))))
    viz_q_b = edges_b.get(tuple(sorted((q, b))))

    mapa_viz_a = {
        tuple(sorted((p, a))): viz_p_a,
        tuple(sorted((a, q))): viz_q_a,
        tuple(sorted((p, q))): tri_b_id,
    }
    novo_vertices_a = (p, a, q)
    if orientacao(pontos[novo_vertices_a[0]], pontos[novo_vertices_a[1]], pontos[novo_vertices_a[2]]) <= 0.0:
        novo_vertices_a = (p, q, a)
    tri_a.vertices = novo_vertices_a
    tri_a.vizinhos = [
        mapa_viz_a.get(tuple(sorted((novo_vertices_a[(i + 1) % 3], novo_vertices_a[(i + 2) % 3]))))
        for i in range(3)
    ]

    mapa_viz_b = {
        tuple(sorted((b, p))): viz_p_b,
        tuple(sorted((q, b))): viz_q_b,
        tuple(sorted((p, q))): tri_a_id,
    }
    novo_vertices_b = (q, b, p)
    if orientacao(pontos[novo_vertices_b[0]], pontos[novo_vertices_b[1]], pontos[novo_vertices_b[2]]) <= 0.0:
        novo_vertices_b = (q, p, b)
    tri_b.vertices = novo_vertices_b
    tri_b.vizinhos = [
        mapa_viz_b.get(tuple(sorted((novo_vertices_b[(i + 1) % 3], novo_vertices_b[(i + 2) % 3]))))
        for i in range(3)
    ]

    atualizar_vizinho(triangulos, viz_q_a, tri_b_id, tri_a_id)
    atualizar_vizinho(triangulos, viz_p_b, tri_a_id, tri_b_id)

    indice_compartilhado_a = tri_a.indice_do_vizinho(tri_b_id)
    indice_compartilhado_b = tri_b.indice_do_vizinho(tri_a_id)

    indices: List[Tuple[int, int]] = []
    for i in range(3):
        if indice_compartilhado_a is None or i != indice_compartilhado_a:
            indices.append((tri_a_id, i))
    for i in range(3):
        if indice_compartilhado_b is None or i != indice_compartilhado_b:
            indices.append((tri_b_id, i))
    return indices


def aplicar_flips(
    candidatos: List[Tuple[int, int]],
    triangulos: Dict[int, Triangulo],
    pontos: Sequence[Ponto],
) -> None:
    """Aplica flips enquanto existirem violações do critério de Delaunay."""
    pilha = list(candidatos)
    while pilha:
        tri_id, indice = pilha.pop()
        tri = triangulos.get(tri_id)
        if tri is None or not tri.ativo:
            continue
        viz_id = tri.vizinhos[indice]
        if viz_id is None:
            continue
        viz = triangulos.get(viz_id)
        if viz is None or not viz.ativo:
            continue
        indice_viz = viz.indice_do_vizinho(tri_id)
        if indice_viz is None:
            continue
        a = tri.vertices[(indice + 1) % 3]
        b = tri.vertices[(indice + 2) % 3]
        p = tri.vertices[indice]
        q = viz.vertices[indice_viz]
        if orientacao(pontos[a], pontos[b], pontos[p]) <= 0.0:
            continue
        if orientacao(pontos[a], pontos[b], pontos[q]) <= 0.0:
            continue
        if teste_circulo_vazio(pontos[a], pontos[b], pontos[p], pontos[q]) > 0.0:
            novos = realizar_flip(tri_id, indice, triangulos, pontos)
            pilha.extend(novos)


class TrianguladorDelaunay:
    """Algoritmo incremental de triangulação de Delaunay."""

    def __init__(self, pontos: Sequence[Ponto]) -> None:
        self.pontos: List[Ponto] = list(pontos)
        self.qtd_originais: int = len(self.pontos)
        self.triangulos: Dict[int, Triangulo] = {}
        self.triangulos_ativos: Set[int] = set()
        self.proximo_id: int = 0
        self.indices_super: Tuple[int, int, int] = ()
        self._construido: bool = False
        self._criar_triangulo_envolvente()

    def _registrar_triangulo(self, triangulo: Triangulo) -> int:
        tri_id = self.proximo_id
        self.proximo_id += 1
        self.triangulos[tri_id] = triangulo
        if triangulo.ativo:
            self.triangulos_ativos.add(tri_id)
        return tri_id

    def _criar_triangulo_envolvente(self) -> None:
        """Cria o triângulo envolvente."""
        # Calcular M baseado na distribuição dos pontos
        xs = [p[0] for p in self.pontos]
        ys = [p[1] for p in self.pontos]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        alcance = max(max_x - min_x, max_y - min_y)
        if alcance < 1.0:
            alcance = 1.0
        
        # M é o tamanho da unidade de distância
        M = alcance * ESCALA_TRIANGULO_ENVOLVENTE
        
        # Triângulo envolvente conforme material da aula: P-1, P-2, P-3
        pontos_envolvente = [
            (-3 * M, -3 * M),  # P-1: Vértice inferior esquerdo
            (0, 3 * M),        # P-2: Vértice superior
            (3 * M, 0),        # P-3: Vértice inferior direito
        ]
        
        indices_envolvente: List[int] = []
        for ponto in pontos_envolvente:
            self.pontos.append(ponto)
            indices_envolvente.append(len(self.pontos) - 1)
        
        # Verificar orientação (deve ser anti-horária)
        if orientacao(
            self.pontos[indices_envolvente[0]],
            self.pontos[indices_envolvente[1]],
            self.pontos[indices_envolvente[2]],
        ) < 0.0:
            indices_envolvente[1], indices_envolvente[2] = indices_envolvente[2], indices_envolvente[1]
        
        tri_envolvente = Triangulo(vertices=tuple(indices_envolvente))
        self._registrar_triangulo(tri_envolvente)
        self.indices_super = tuple(indices_envolvente)

    def construir(self) -> None:
        """Constrói a triangulação inserindo os pontos em ordem sequencial."""
        for indice in range(self.qtd_originais):
            self.inserir_ponto(indice)
        self._construido = True
    

    def inserir_ponto(self, indice_ponto: int) -> None:
        """Insere um ponto na triangulação."""
        ponto = self.pontos[indice_ponto]
        tri_id = localizar_triangulo(ponto, self.triangulos, self.triangulos_ativos, self.pontos)
        arestas_fronteira, triangulos_violadores = encontrar_triangulos_violadores(ponto, tri_id, self.triangulos, self.pontos)
        if not triangulos_violadores:
            return

        adj = defaultdict(list)
        info_por_aresta: Dict[Tuple[int, int], Dict[str, Optional[int]]] = {}
        for info in arestas_fronteira:
            a = info["a"]
            b = info["b"]
            if b not in adj[a]:
                adj[a].append(b)
            if a not in adj[b]:
                adj[b].append(a)
            info_por_aresta[tuple(sorted((a, b)))] = info

        ordem_vertices = ordenar_vertices_fronteira(adj, self.pontos)

        dados_novos: List[Dict[str, Optional[int]]] = []
        for i, a in enumerate(ordem_vertices):
            b = ordem_vertices[(i + 1) % len(ordem_vertices)]
            chave = tuple(sorted((a, b)))
            info = info_por_aresta[chave]
            viz_externo = info["vizinho"]
            vertices = (a, b, indice_ponto)
            if orientacao(self.pontos[a], self.pontos[b], ponto) <= 0.0:
                vertices = (b, a, indice_ponto)
            tri = Triangulo(vertices=vertices)
            tri_id_novo = self._registrar_triangulo(tri)
            self.triangulos_ativos.add(tri_id_novo)
            dados_novos.append(
                {
                    "id": tri_id_novo,
                    "vizinho_externo": viz_externo,
                    "tri_violador": info["triangulo"],
                }
            )

        total = len(dados_novos)
        for i, dados in enumerate(dados_novos):
            tri = self.triangulos[dados["id"]]
            proximo = dados_novos[(i + 1) % total]
            anterior = dados_novos[(i - 1) % total]
            tri.vizinhos[0] = proximo["id"]
            tri.vizinhos[1] = anterior["id"]
            tri.vizinhos[2] = dados["vizinho_externo"]
            viz_externo = dados["vizinho_externo"]
            if viz_externo is not None:
                tri_viz = self.triangulos[viz_externo]
                indice = tri_viz.indice_do_vizinho(dados["tri_violador"])
                if indice is not None:
                    tri_viz.vizinhos[indice] = dados["id"]

        # Desativar triângulos violadores
        for tri_viol in triangulos_violadores:
            tri = self.triangulos[tri_viol]
            tri.ativo = False
            self.triangulos_ativos.discard(tri_viol)

        candidatos: List[Tuple[int, int]] = []
        for dados in dados_novos:
            tri = self.triangulos[dados["id"]]
            indice_p = tri.vertices.index(indice_ponto)
            for i in range(3):
                if i != indice_p:
                    candidatos.append((dados["id"], i))
        aplicar_flips(candidatos, self.triangulos, self.pontos)

    def triangulos_atuais(self) -> Dict[int, Triangulo]:
        """Retorna cópia dos triângulos ativos."""
        return {tri_id: self.triangulos[tri_id] for tri_id in self.triangulos_ativos}

    def triangulos_para_indices(self) -> List[TrianguloIndices]:
        """Lista os triângulos ativos que não usam vértices do supertriângulo."""
        super_vertices = set(self.indices_super)
        retorno: List[TrianguloIndices] = []
        for tri_id in sorted(self.triangulos_ativos):
            tri = self.triangulos[tri_id]
            if any(v in super_vertices for v in tri.vertices):
                continue
            retorno.append(tri.vertices)
        return retorno

def executar_todos_os_testes(num_execucoes: Optional[int] = None) -> None:
    """Roda todos os testes de performance e gera artefatos."""
    valores_n = VALORES_N_PARA_TESTE
    execucoes = num_execucoes if num_execucoes is not None else NUM_EXECUCOES_POR_TESTE

    print("=" * 80)
    print(f"EXECUTANDO TESTES DE PERFORMANCE ({execucoes} EXECUCOES POR TESTE)")
    print("=" * 80)

    tempos_medios: List[float] = []
    desvios: List[float] = []
    tempos_minimos: List[float] = []
    triangulos_count: List[int] = []


    for n in valores_n:
        # Teste integrado para n pontos
        print(f"Testando com {n} pontos ({execucoes} execuções)...")

        tempos: List[float] = []
        triangulos_count_n = 0

        for i in range(execucoes):
            pontos = gerar_pontos_aleatorios(n, LIMITE_QUADRADO)
            triangulador = TrianguladorDelaunay(pontos)

            inicio = time.perf_counter()
            triangulador.construir()
            tempo = time.perf_counter() - inicio


            tempos.append(tempo)
            triangulos_count_n = len(triangulador.triangulos_para_indices())

            if (i + 1) % 10 == 0:
                media_atual = sum(tempos) / len(tempos)
                print(f"  Execução {i + 1}/{execucoes} - Tempo médio atual: {media_atual:.6f}s")

        tempo_medio = sum(tempos) / len(tempos)
        tempo_desvio = (sum((t - tempo_medio) ** 2 for t in tempos) / len(tempos)) ** 0.5
        tempo_min = min(tempos)

        print(f"  Tempo medio: {tempo_medio:.6f}s +- {tempo_desvio:.6f}s")
        print(f"  Triangulos: {triangulos_count_n}")

        # Salvar gráfico individual
        import matplotlib.pyplot as plt  # type: ignore

        plt.figure(figsize=(10, 8))
        xs, ys = zip(*pontos)
        plt.scatter(xs, ys, color="blue", s=20, alpha=0.7, zorder=3)

        triangulos_indices = triangulador.triangulos_para_indices()
        for tri in triangulos_indices:
            pts = [pontos[i] for i in tri] + [pontos[tri[0]]]
            xs_tri, ys_tri = zip(*pts)
            plt.plot(xs_tri, ys_tri, color="black", linewidth=0.8, alpha=0.6, zorder=2)

        plt.gca().set_aspect("equal", adjustable="box")
        plt.grid(True, alpha=0.3)
        plt.title(f"Triangulação de Delaunay com {n} pontos", fontsize=14, fontweight='bold')
        plt.xlabel("X", fontsize=12)
        plt.ylabel("Y", fontsize=12)
        plt.text(
            0.02,
            0.98,
            f"Triangulos: {triangulos_count_n}\nTempo medio: {tempo_medio:.6f}s",
            transform=plt.gca().transAxes,
            fontsize=10,
            verticalalignment='top',
            bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8),
        )
        plt.tight_layout()
        nome_arquivo = f"triangulacao_delaunay_{n}.png"
        plt.savefig(nome_arquivo, dpi=300, bbox_inches='tight')
        print(f"  Plot salvo: {nome_arquivo}")
        plt.close()

        tempos_medios.append(tempo_medio)
        desvios.append(tempo_desvio)
        tempos_minimos.append(tempo_min)
        triangulos_count.append(triangulos_count_n)

    if not tempos_medios:
        return

    import matplotlib.pyplot as plt
    import numpy as np
    from scipy.optimize import curve_fit

    print("Gerando grafico de performance...")

    fig, ax = plt.subplots(1, 1, figsize=(10, 8))

    tempos_superior = [tempos_medios[i] + desvios[i] for i in range(len(tempos_medios))]
    tempos_inferior = [max(0.0, tempos_medios[i] - desvios[i]) for i in range(len(tempos_medios))]

    n_array = np.array(valores_n)
    tempos_array = np.array(tempos_medios)
    log_n = np.log(n_array)
    log_tempo = np.log(tempos_array)

    def modelo_linear_log(x, a, b):
        return a + b * x

    popt, _ = curve_fit(modelo_linear_log, log_n, log_tempo)
    log_c, melhor_x = popt
    melhor_c = np.exp(log_c)

    tempos_preditos_log = modelo_linear_log(log_n, log_c, melhor_x)
    ss_res = np.sum((log_tempo - tempos_preditos_log) ** 2)
    ss_tot = np.sum((log_tempo - np.mean(log_tempo)) ** 2)
    melhor_r2 = 1 - (ss_res / ss_tot)

    ax.fill_between(valores_n, tempos_inferior, tempos_superior, alpha=0.3, color="gray", label="Desvio padrao")
    ax.loglog(valores_n, tempos_medios, "bo-", linewidth=2, markersize=8, label="Tempo medio")

    def modelo_nlogn(n, c):
        return c * n * np.log2(n)

    def modelo_log_nlogn(x_val, a):
        return a + np.log(modelo_nlogn(np.exp(x_val), 1.0))

    popt_nlogn, _ = curve_fit(modelo_log_nlogn, log_n, log_tempo)
    log_c_nlogn = popt_nlogn[0]
    c_nlogn = np.exp(log_c_nlogn)

    tempos_preditos_nlogn = modelo_nlogn(n_array, c_nlogn)
    log_tempos_preditos_nlogn = np.log(tempos_preditos_nlogn)
    ss_res_nlogn = np.sum((log_tempo - log_tempos_preditos_nlogn) ** 2)
    r2_nlogn = 1 - (ss_res_nlogn / ss_tot)

    n_teorico = np.logspace(np.log10(min(valores_n)), np.log10(max(valores_n)), 100)
    tempo_teorico_nlogn = modelo_nlogn(n_teorico, c_nlogn)
    ax.loglog(
        n_teorico,
        tempo_teorico_nlogn,
        color="red",
        linestyle="--",
        linewidth=2,
        label=f"O(n log n) (R^2={r2_nlogn:.3f})",
    )

    def modelo_melhor(n, c):
        return c * n ** melhor_x

    tempo_teorico_melhor = modelo_melhor(n_teorico, melhor_c)
    ax.loglog(
        n_teorico,
        tempo_teorico_melhor,
        color="green",
        linestyle="--",
        linewidth=2,
        label=f"O(n^{melhor_x:.1f}) (R^2={melhor_r2:.3f})",
    )

    ax.set_xlabel("Numero de pontos (n)", fontsize=12)
    ax.set_ylabel("Tempo (segundos)", fontsize=12)
    ax.set_title("Analise de Complexidade: Comparacao de Modelos", fontsize=14, fontweight="bold")
    ax.grid(True, alpha=0.3)
    ax.legend()
    ax.set_xscale("log")
    ax.set_yscale("log")
    plt.tight_layout()

    plt.savefig("performance_triangulacao.png", dpi=300, bbox_inches="tight")
    print("Grafico de performance salvo: performance_triangulacao.png")
    plt.close()

    salvar_relatorio_txt(
        valores_n,
        tempos_medios,
        desvios,
        tempos_minimos,
        triangulos_count,
        melhor_x,
        melhor_c,
        melhor_r2,
        c_nlogn,
        r2_nlogn,
    )

    salvar_dados_csv(
        valores_n,
        tempos_medios,
        desvios,
        tempos_minimos,
        triangulos_count,
        execucoes,
    )

    print("" + "=" * 100)
    print(f"RESUMO DOS RESULTADOS ({execucoes} EXECUCOES POR TESTE)")
    print("=" * 100)
    print(
        f"{'n':>6} | {'Tempo medio (s)':>15} | {'Desvio (s)':>12} | {'Tempo min (s)':>13} | "
        f"{'Triangulos':>11} | {'Tempo/(n log n)':>15}"
    )
    print("-" * 100)
    for i, n in enumerate(valores_n):
        fator = tempos_medios[i] / (n * math.log2(n)) if n > 1 else 0.0
        print(
            f"{n:6d} | {tempos_medios[i]:15.6f} | {desvios[i]:12.6f} | {tempos_minimos[i]:13.6f} | "
            f"{triangulos_count[i]:11d} | {fator:15.6e}"
        )

    print("" + "=" * 60)
    print("ANALISE ESTATISTICA")
    print("=" * 60)
    print(f"Tempo total de execucao: {sum(tempos_medios):.2f}s")
    print(f"Tempo medio por ponto: {sum(tempos_medios) / len(tempos_medios):.6f}s")
    print(f"Maior desvio padrao: {max(desvios):.6f}s (n={valores_n[desvios.index(max(desvios))]})")
    print(f"Menor desvio padrao: {min(desvios):.6f}s (n={valores_n[desvios.index(min(desvios))]})")

    print("ANALISE DE COMPLEXIDADE:")
    print(f"Modelo otimo: O(n^{melhor_x:.3f})")
    print(f"Coeficiente: {melhor_c:.2e}")
    print(f"Qualidade do ajuste (R^2): {melhor_r2:.3f}")
    print("Comparacao com O(n log n):")
    print(f"O(n log n) R^2: {r2_nlogn:.3f}")
    print(f"Diferenca: {melhor_r2 - r2_nlogn:.3f}")


def salvar_relatorio_txt(
    valores_n: List[int],
    tempos_medios: Sequence[float],
    desvios: Sequence[float],
    tempos_minimos: Sequence[float],
    triangulos_count: Sequence[int],
    melhor_x: float,
    melhor_c: float,
    melhor_r2: float,
    c_nlogn: float,
    r2_nlogn: float,
) -> None:
    """Salva um resumo em texto com os resultados do benchmark."""
    with open('relatorio.txt', 'w', encoding='utf-8') as f:
        f.write("RELATORIO DE PERFORMANCE - TRIANGULACAO DE DELAUNAY\n")
        f.write("=" * 80 + "\n")
        f.write(f"Valores de n testados: {valores_n}\n\n")

        f.write("RESULTADOS POR TAMANHO\n")
        f.write("-" * 80 + "\n")
        f.write(
            f"{'n':>6} | {'tempo medio (s)':>15} | {'desvio (s)':>12} | "
            f"{'tempo min (s)':>13} | {'triangulos':>11}\n"
        )
        f.write("-" * 80 + "\n")
        for i, n in enumerate(valores_n):
            f.write(
                f"{n:6d} | {tempos_medios[i]:15.6f} | {desvios[i]:12.6f} | "
                f"{tempos_minimos[i]:13.6f} | {triangulos_count[i]:11d}\n"
            )

        f.write("\nANALISE DE COMPLEXIDADE\n")
        f.write("-" * 80 + "\n")
        f.write(f"Melhor expoente ajustado: {melhor_x:.3f}\n")
        f.write(f"Coeficiente do melhor ajuste: {melhor_c:.2e}\n")
        f.write(f"R^2 do melhor ajuste: {melhor_r2:.3f}\n")
        f.write(f"Coeficiente para O(n log n): {c_nlogn:.2e}\n")
        f.write(f"R^2 para O(n log n): {r2_nlogn:.3f}\n")


def salvar_dados_csv(
    valores_n: Sequence[int],
    tempos_medios: Sequence[float],
    desvios: Sequence[float],
    tempos_minimos: Sequence[float],
    triangulos_count: Sequence[int],
    num_execucoes: int,
) -> None:
    """Salva dados do benchmark em formato CSV."""
    import csv

    with open('dados.csv', 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            'n',
            'tempo_medio_s',
            'desvio_padrao_s',
            'tempo_minimo_s',
            'triangulos',
            'tempo_por_n_logn',
        ])

        for i, n in enumerate(valores_n):
            fator = tempos_medios[i] / (n * math.log2(n)) if n > 1 else 0.0
            linha = [
                n,
                f"{tempos_medios[i]:.6f}",
                f"{desvios[i]:.6f}",
                f"{tempos_minimos[i]:.6f}",
                triangulos_count[i],
                f"{fator:.6e}",
            ]
            writer.writerow(linha)


def main() -> None:
    """Funcao principal - executa testes de triangulacao de Delaunay."""
    print("Iniciando testes de triangulacao de Delaunay...")
    executar_todos_os_testes(num_execucoes=None)


if __name__ == "__main__":
    main()

