import glob
import json
import os
import sys
from decimal import Decimal, ROUND_HALF_UP

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

pasta_tcc = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

cenario = "c1_seco"
if len(sys.argv) > 1:
    cenario = sys.argv[1]

if cenario == "c1_seco":
    pasta_dados = os.path.join(pasta_tcc, "teste-03")
    pasta_saida = os.path.join(pasta_dados, "analise_c1")
    cenario_ref = None
else:
    pasta_dados = os.path.join(pasta_tcc, "teste-04")
    pasta_saida = os.path.join(pasta_dados, "analise_c2")
    cenario_ref = "c1_seco"
    pasta_ref = os.path.join(pasta_tcc, "teste-03")

if len(sys.argv) > 2:
    pasta_saida = sys.argv[2]

os.makedirs(pasta_saida, exist_ok=True)

d = 1.5
f = 2.412e9
k = 2 * np.pi * f / 3e8


def ler_dados(cenario, pasta):
    lista = []
    arquivos = sorted(glob.glob(pasta + "/dados_" + cenario + "_h*_rep*.csv"))
    for arquivo in arquivos:
        nome = os.path.basename(arquivo)
        dados = pd.read_csv(arquivo)
        if len(dados) == 0:
            continue

        dados = dados[abs(dados["sequencia"] - dados["sequencia"].median()) < 500]

        altura = float(nome.split("_h")[1].split("_rep")[0])
        rep = int(nome.split("_rep")[1].replace(".csv", ""))
        esperados = dados["sequencia"].max() - dados["sequencia"].min() + 1

        lista.append({
            "altura_m": altura,
            "rep": rep,
            "arquivo": nome,
            "pacotes": len(dados),
            "esperados": esperados,
            "pdr_pct": 100 * len(dados) / esperados,
            "rssi_medio": dados["rssi"].mean(),
            "rssi_desvio": dados["rssi"].std(),
            "rssi_min": dados["rssi"].min(),
            "rssi_max": dados["rssi"].max(),
            "duracao_s": (dados["tempo_ms"].iloc[-1] - dados["tempo_ms"].iloc[0]) / 1000,
            "rssi": list(dados["rssi"]),
        })
    return pd.DataFrame(lista)


def calcular_tabela(repeticoes):
    linhas = []
    for altura, grupo in repeticoes.groupby("altura_m"):
        todos = np.array(sum(grupo["rssi"], []))
        linhas.append({
            "altura_m": altura,
            "n_reps": len(grupo),
            "n_pacotes": int(grupo["pacotes"].sum()),
            "rssi_medio_dbm": todos.mean(),
            "rssi_desvio_db": todos.std(ddof=1),
            "rssi_desvio_entre_reps_db": grupo["rssi_medio"].std(),
            "pdr_medio_pct": grupo["pdr_pct"].mean(),
            "pdr_min_pct": grupo["pdr_pct"].min(),
        })
    return pd.DataFrame(linhas)


def dois_raios(h, gamma):
    r2 = np.sqrt(d**2 + 4 * h**2)
    soma = 1 / d + gamma * np.exp(-1j * k * (r2 - d)) / r2
    return 20 * np.log10(np.abs(soma) * d)


def virgula(x, casas=2):
    numero = Decimal(str(x)).quantize(Decimal(10) ** -casas, rounding=ROUND_HALF_UP)
    return str(numero).replace(".", ",").replace("-", "−")


def entre_parenteses(x, casas=2):
    if x < 0:
        return "(" + virgula(x, casas) + ")"
    return virgula(x, casas)


repeticoes = ler_dados(cenario, pasta_dados)
if len(repeticoes) == 0:
    print("nenhum arquivo encontrado em", pasta_dados)
    sys.exit()

tabela = calcular_tabela(repeticoes)

repeticoes.drop(columns=["rssi"]).round(3).to_csv(pasta_saida + "/repeticoes_" + cenario + ".csv", index=False)
tabela.round(3).to_csv(pasta_saida + "/tabela_" + cenario + ".csv", index=False)

h = tabela["altura_m"].values
rssi = tabela["rssi_medio_dbm"].values

ajuste = {"n_alturas": len(h), "d_m": d}

if len(h) >= 3:
    melhor_rmse = 1000
    for gamma in np.round(np.arange(-1, 1.0001, 0.01), 2):
        modelo = dois_raios(h, gamma)
        p0 = np.mean(rssi - modelo)
        rmse = np.sqrt(np.mean((rssi - modelo - p0)**2))
        if rmse < melhor_rmse:
            melhor_rmse = rmse
            melhor_gamma = gamma
            melhor_p0 = p0

    a, b = np.polyfit(h, rssi, 1)
    rmse_reta = np.sqrt(np.mean((rssi - (a * h + b))**2))

    ajuste["dois_raios"] = {"gamma": float(melhor_gamma), "p0_dbm": round(float(melhor_p0), 2), "rmse_db": round(float(melhor_rmse), 2)}
    ajuste["reta"] = {"inclinacao_db_por_m": round(float(a), 2), "intercepto_dbm": round(float(b), 2), "rmse_db": round(float(rmse_reta), 2)}
    ajuste["rmse_sem_modelo_db"] = round(float(np.std(rssi)), 2)

ajuste["alturas"] = [float(h.min()), float(h.max())]
ajuste["alturas_com_menos_de_3_reps"] = list(tabela[tabela["n_reps"] < 3]["altura_m"])

with open(pasta_saida + "/ajuste_" + cenario + ".json", "w", encoding="utf-8") as arquivo_json:
    json.dump(ajuste, arquivo_json, indent=4, ensure_ascii=False)

tabela_ref = None
if cenario_ref:
    repeticoes_ref = ler_dados(cenario_ref, pasta_ref)
    if len(repeticoes_ref) > 0:
        tabela_ref = calcular_tabela(repeticoes_ref)

if 0.5 in list(h):
    h_exemplo = 0.5
else:
    h_exemplo = h[len(h) // 2]

plt.figure(figsize=(9, 7.5))
if tabela_ref is not None:
    plt.plot(tabela_ref["altura_m"], tabela_ref["rssi_medio_dbm"], ".-", color="gray", label=cenario_ref)
plt.errorbar(h, rssi, yerr=tabela["rssi_desvio_db"], fmt="o", capsize=3, label=cenario + " (média e desvio)")
if "dois_raios" in ajuste:
    alturas_curva = np.linspace(h.min(), h.max(), 500)
    gamma_ajuste = ajuste["dois_raios"]["gamma"]
    p0_ajuste = ajuste["dois_raios"]["p0_dbm"]
    a_reta = ajuste["reta"]["inclinacao_db_por_m"]
    b_reta = ajuste["reta"]["intercepto_dbm"]
    plt.plot(alturas_curva, p0_ajuste + dois_raios(alturas_curva, gamma_ajuste), label="dois raios (RMSE " + virgula(ajuste["dois_raios"]["rmse_db"]) + " dB)")
    plt.plot(alturas_curva, a * alturas_curva + b, "--", label="reta (RMSE " + virgula(ajuste["reta"]["rmse_db"]) + " dB)")

    comprimento_onda = round(3e8 / f, 4)
    r_exemplo = round(np.sqrt(d**2 + 4 * h_exemplo**2), 4)
    delta_exemplo = round(r_exemplo - d, 4)
    soma = 1 + gamma_ajuste * (d / r_exemplo) * np.exp(-1j * 2 * np.pi * delta_exemplo / comprimento_onda)
    rssi_dois_raios = p0_ajuste + 20 * np.log10(abs(soma))
    rssi_reta = a_reta * h_exemplo + b_reta

    texto = "Dois raios:  RSSI(h) = P0 + 20·log10|1 + Γ·(d/r)·e^(−j·2π·Δ/λ)|,   r = √(d² + 4h²),   Δ = r − d\n"
    texto += "RSSI(" + virgula(h_exemplo) + ") = " + virgula(p0_ajuste) + " + 20·log10|1 + " + entre_parenteses(gamma_ajuste) + "·(" + virgula(d, 1) + "/" + virgula(r_exemplo, 4)
    texto += ")·e^(−j·2π·" + virgula(delta_exemplo, 4) + "/" + virgula(comprimento_onda, 4) + ")| = " + virgula(rssi_dois_raios) + " dBm\n\n"
    texto += "Reta:  RSSI(h) = a·h + b\n"
    texto += "RSSI(" + virgula(h_exemplo) + ") = " + virgula(a_reta) + "·" + virgula(h_exemplo) + " + " + entre_parenteses(b_reta) + " = " + virgula(rssi_reta) + " dBm"
    plt.figtext(0.06, 0.03, texto, fontsize=9, bbox=dict(facecolor="white", edgecolor="lightgray"))
plt.xlabel("altura (m)")
plt.ylabel("RSSI (dBm)")
plt.title("RSSI x altura - " + cenario)
plt.grid()
plt.legend()
plt.tight_layout(rect=(0, 0.22, 1, 1))
plt.savefig(pasta_saida + "/rssi_vs_altura_" + cenario + ".png")
plt.close()

rep_exemplo = repeticoes[repeticoes["altura_m"] == h_exemplo].iloc[0]
pdr_exemplo = 100 * rep_exemplo["pacotes"] / rep_exemplo["esperados"]

plt.figure(figsize=(9, 5))
plt.plot(h, tabela["pdr_medio_pct"], "o-", label="PDR médio")
plt.plot(h, tabela["pdr_min_pct"], "x", label="PDR mínimo")
plt.xlabel("altura (m)")
plt.ylabel("PDR (%)")
plt.title("PDR x altura - " + cenario)
plt.grid()
plt.legend()
texto = "PDR = recebidos / esperados × 100,   esperados = última sequência − primeira sequência + 1\n"
texto += "PDR(" + virgula(h_exemplo) + ", rep " + str(rep_exemplo["rep"]) + ") = " + str(rep_exemplo["pacotes"]) + " / " + str(rep_exemplo["esperados"]) + " × 100 = " + virgula(pdr_exemplo) + " %"
plt.figtext(0.06, 0.03, texto, fontsize=9, bbox=dict(facecolor="white", edgecolor="lightgray"))
plt.tight_layout(rect=(0, 0.14, 1, 1))
plt.savefig(pasta_saida + "/pdr_vs_altura_" + cenario + ".png")
plt.close()

if tabela_ref is not None:
    junto = tabela.merge(tabela_ref, on="altura_m", suffixes=("", "_ref"))
    comparacao = pd.DataFrame()
    comparacao["altura_m"] = junto["altura_m"]
    comparacao["rssi_" + cenario] = junto["rssi_medio_dbm"]
    comparacao["rssi_" + cenario_ref] = junto["rssi_medio_dbm_ref"]
    comparacao["delta_rssi_db"] = junto["rssi_medio_dbm"] - junto["rssi_medio_dbm_ref"]
    comparacao["pdr_" + cenario] = junto["pdr_medio_pct"]
    comparacao["pdr_" + cenario_ref] = junto["pdr_medio_pct_ref"]
    comparacao["delta_pdr_pp"] = junto["pdr_medio_pct"] - junto["pdr_medio_pct_ref"]
    comparacao.round(3).to_csv(pasta_saida + "/comparacao_" + cenario + "_vs_" + cenario_ref + ".csv", index=False)

    linha_exemplo = comparacao[comparacao["altura_m"] == h_exemplo].iloc[0]
    rssi_1 = round(linha_exemplo["rssi_" + cenario], 2)
    rssi_2 = round(linha_exemplo["rssi_" + cenario_ref], 2)
    pdr_1 = round(linha_exemplo["pdr_" + cenario], 2)
    pdr_2 = round(linha_exemplo["pdr_" + cenario_ref], 2)

    plt.figure(figsize=(9, 7.5))
    plt.subplot(2, 1, 1)
    plt.bar(comparacao["altura_m"], comparacao["delta_rssi_db"], width=0.007)
    plt.axhline(0, color="black", linewidth=0.8)
    plt.ylabel("diferença RSSI (dB)")
    plt.title(cenario + " - " + cenario_ref)
    plt.grid()
    plt.subplot(2, 1, 2)
    plt.bar(comparacao["altura_m"], comparacao["delta_pdr_pp"], width=0.007)
    plt.axhline(0, color="black", linewidth=0.8)
    plt.ylabel("diferença PDR (p.p.)")
    plt.xlabel("altura (m)")
    plt.grid()
    texto = "ΔRSSI(h) = RSSI " + cenario + "(h) − RSSI " + cenario_ref + "(h)\n"
    texto += "ΔRSSI(" + virgula(h_exemplo) + ") = " + virgula(rssi_1) + " − " + entre_parenteses(rssi_2) + " = " + virgula(rssi_1 - rssi_2) + " dB\n\n"
    texto += "ΔPDR(h) = PDR " + cenario + "(h) − PDR " + cenario_ref + "(h)\n"
    texto += "ΔPDR(" + virgula(h_exemplo) + ") = " + virgula(pdr_1) + " − " + entre_parenteses(pdr_2) + " = " + virgula(pdr_1 - pdr_2) + " p.p."
    plt.figtext(0.06, 0.03, texto, fontsize=9, bbox=dict(facecolor="white", edgecolor="lightgray"))
    plt.tight_layout(rect=(0, 0.2, 1, 1))
    plt.savefig(pasta_saida + "/comparacao_" + cenario + "_vs_" + cenario_ref + ".png")
    plt.close()

    print("diferenca media de RSSI:", round(comparacao["delta_rssi_db"].mean(), 2), "dB")
    print("diferenca media de PDR:", round(comparacao["delta_pdr_pp"].mean(), 2), "p.p.")

print(cenario, "-", len(repeticoes), "arquivos,", len(tabela), "alturas")
if "dois_raios" in ajuste:
    print("dois raios:", ajuste["dois_raios"])
    print("reta:", ajuste["reta"])
    print("sem modelo:", ajuste["rmse_sem_modelo_db"], "dB")
print("salvo em", pasta_saida)
