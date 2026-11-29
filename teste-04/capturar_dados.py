import csv
import sys
import time

import serial

porta = "COM10"
velocidade = 115200
duracao_s = 20
repeticoes = 3
cenario = "c2_agua"
altura = sys.argv[1] if len(sys.argv) > 1 else "0.70"
pdrs = []

for rep in range(1, repeticoes + 1):
    arquivo_saida = f"dados_{cenario}_h{altura}_rep{rep}.csv"
    conexao = serial.Serial(porta, velocidade, timeout=1)
    inicio = time.time()
    sequencias = []

    with open(arquivo_saida, "w", newline="") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(["sequencia", "rssi", "tempo_ms"])

        while time.time() - inicio < duracao_s:
            linha = conexao.readline().decode(errors="ignore").strip()
            if "," not in linha:
                continue
            partes = linha.split(",")
            if len(partes) != 3:
                continue
            escritor.writerow(partes)
            sequencias.append(int(partes[0]))

    conexao.close()

    if sequencias:
        recebidos = len(sequencias)
        esperados = max(sequencias) - min(sequencias) + 1
        pdr = recebidos / esperados * 100
        pdrs.append(pdr)
        print(f"rep {rep}: recebidos={recebidos} esperados={esperados} pdr={pdr:.1f}%")
    else:
        print(f"rep {rep}: nenhum pacote recebido")

    time.sleep(2)

if pdrs:
    media = sum(pdrs) / len(pdrs)
    print(f"pdr medio: {media:.1f}%")
