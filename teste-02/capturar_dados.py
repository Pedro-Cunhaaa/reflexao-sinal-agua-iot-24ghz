import csv
import os
import time

import serial

porta = "COM10"
velocidade = 115200
duracao_s = 20
cenario = "calibragem_04"
altura = "0.46"

arquivo_saida = f"dados_{cenario}_h{altura}.csv"
arquivo_novo = not os.path.exists(arquivo_saida)

conexao = serial.Serial(porta, velocidade, timeout=1)
inicio = time.time()

with open(arquivo_saida, "a", newline="") as arquivo:
    escritor = csv.writer(arquivo)
    if arquivo_novo:
        escritor.writerow(["sequencia", "rssi", "tempo_ms"])

    sequencias = []
    while time.time() - inicio < duracao_s:
        linha = conexao.readline().decode(errors="ignore").strip()
        if "," not in linha:
            continue
        partes = linha.split(",")
        if len(partes) != 3:
            continue
        escritor.writerow(partes)
        sequencias.append(int(partes[0]))
        print(linha)

conexao.close()

if sequencias:
    recebidos = len(sequencias)
    esperados = max(sequencias) - min(sequencias) + 1
    pdr = recebidos / esperados * 100
    print(f"recebidos: {recebidos}")
    print(f"esperados: {esperados}")
    print(f"pdr: {pdr:.1f}%")

print(f"captura finalizada: {arquivo_saida}")
