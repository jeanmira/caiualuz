"""Proxy para o ProxyCommand do SSH que limita a taxa de envio.

Por quê: nesta máquina, envios longos para o GitHub caem perto dos 7 MB
("the remote end hung up unexpectedly"), na porta 22 e na 443. Com a taxa
limitada a uns 700 kB/s a transferência termina. Uso:

    GIT_SSH_COMMAND="ssh -o ProxyCommand='python3 scripts/enviar_com_taxa_limitada.py \
        ssh.github.com 443 700000'" \
        git push ssh://git@ssh.github.com:443/jeanmira/caiualuz.git main
"""

import socket
import sys
import threading
import time

TAMANHO_DO_BLOCO = 16384
ESPERA_PELA_RESPOSTA_FINAL_EM_SEGUNDOS = 5


def repassar_respostas(conexao: socket.socket) -> None:
    """Copia para a saída padrão tudo o que o GitHub responde."""
    while dados := conexao.recv(65536):
        sys.stdout.buffer.write(dados)
        sys.stdout.buffer.flush()
    sys.stdout.close()


def enviar_com_taxa_limitada(conexao: socket.socket, bytes_por_segundo: int) -> None:
    """Envia a entrada padrão em blocos, pausando para não passar da taxa pedida."""
    while dados := sys.stdin.buffer.read1(TAMANHO_DO_BLOCO):
        conexao.sendall(dados)
        time.sleep(len(dados) / bytes_por_segundo)
    conexao.shutdown(socket.SHUT_WR)


def main() -> None:
    """Abre a conexão e liga as duas direções: respostas livres, envio limitado."""
    host, porta, bytes_por_segundo = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    conexao = socket.create_connection((host, porta))
    threading.Thread(target=repassar_respostas, args=(conexao,), daemon=True).start()
    enviar_com_taxa_limitada(conexao, bytes_por_segundo)
    time.sleep(ESPERA_PELA_RESPOSTA_FINAL_EM_SEGUNDOS)


if __name__ == "__main__":
    main()
