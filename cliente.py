import socket
import hashlib
import random

BUFFER = 1024

class Cliente:
    def __init__(self):
        self.s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.s.settimeout(5)
        print('cliente iniciado')
    
    def menu(self):
        entrada = input('Faca uma requisicao (IP_Servidor:Porta_Servidor/nome_do_arquivo.ext): ')
        integridade = True if int(input('Deseja simular perda de pacote? 1-Sim 0-Não: ')) == 1 else False
        return entrada, integridade

    def enviar_requisicao(self, metodo, requisicao, indice_bloco=None):
        requisicao_processada = requisicao.split('/')
        ip = requisicao_processada[0].split(':')[0]
        porta = int(requisicao_processada[0].split(':')[1])
        nome_arquivo = requisicao_processada[1]
        
        if indice_bloco is not None:
            mensagem = f'{metodo}/{nome_arquivo}/{indice_bloco}'.encode('utf-8')
        else:
            mensagem = f'{metodo}/{nome_arquivo}'.encode('utf-8')
            
        self.s.sendto(mensagem, (ip, porta))

    def receber_resposta(self):
        resposta, endereco = self.s.recvfrom(BUFFER + 256)
        return resposta, endereco
    
    def extrair_dados_resposta(self, resposta_bytes):
        resposta_str = resposta_bytes.decode('utf-8', errors='ignore')
        partes = resposta_str.split('/', 4)
        
        if len(partes) < 4:
            return partes[0], None, None, None, None
        
        indice_ultimo_separador = resposta_bytes.rfind(b'/')
        if indice_ultimo_separador == -1:
            return partes[0], None, None, None, None
            
        cabecalho = resposta_bytes[:indice_ultimo_separador].decode('utf-8')
        dados = resposta_bytes[indice_ultimo_separador + 1:]
        
        partes_cabecalho = cabecalho.split('/')
        if len(partes_cabecalho) < 4:
            return partes[0], None, None, None, dados
            
        return (partes_cabecalho[0], 
                int(partes_cabecalho[1]) if partes_cabecalho[1].isdigit() else None,
                int(partes_cabecalho[2]) if partes_cabecalho[2].isdigit() else None,
                partes_cabecalho[3],
                dados)

    def main(self):
        requisicao_str, integridade = self.menu()
        self.enviar_requisicao('GET', requisicao_str)

        blocos_recebidos = {}
        total_blocos = None
        status_201 = False
        timeout_count = 0
        MAX_TIMEOUTS = 5

        while True:
            try:
                resposta_bytes, endereco = self.receber_resposta()
                status, indice, total, checksum, dados = self.extrair_dados_resposta(resposta_bytes)

                if status == '404':
                    print("Arquivo não encontrado no servidor.")
                    return

                elif status == '201':
                    print("Servidor sinalizou fim da transmissão.")
                    status_201 = True
                    continue

                elif status == '200':
                    if total_blocos is None:
                        total_blocos = total

                    print(f'Bloco {indice} recebido')

                    if integridade and random.random() < 0.1:
                        print(f"Simulando perda do bloco {indice}")
                        continue

                    if hashlib.md5(dados).hexdigest() == checksum:
                        blocos_recebidos[indice] = dados
                    else:
                        print(f"Checksum inválido para bloco {indice}")
                        continue

                if total_blocos and len(blocos_recebidos) == total_blocos:
                    print("Todos os blocos recebidos com sucesso.")
                    break

                if status_201 and total_blocos and len(blocos_recebidos) < total_blocos:
                    blocos_faltantes = [i for i in range(total_blocos) if i not in blocos_recebidos]
                    print(f"Faltam blocos: {blocos_faltantes}")
                    for bloco in blocos_faltantes:
                        self.enviar_requisicao('RET', requisicao_str, bloco)

            except socket.timeout:
                timeout_count += 1
                print(f"Timeout {timeout_count}/{MAX_TIMEOUTS}")
                if total_blocos:
                    blocos_faltantes = [i for i in range(total_blocos) if i not in blocos_recebidos]
                    if blocos_faltantes:
                        print(f"Solicitando retransmissão de bloco {blocos_faltantes[0]} após timeout.")
                        self.enviar_requisicao('RET', requisicao_str, blocos_faltantes[0])
                if timeout_count >= MAX_TIMEOUTS:
                    print("Número máximo de timeouts atingido. Finalizando.")
                    break

        if total_blocos and len(blocos_recebidos) == total_blocos:
            nome_arquivo = requisicao_str.split("/")[1]
            with open(f'arquivos_cliente/{nome_arquivo}', 'wb') as f:
                for i in range(total_blocos):
                    f.write(blocos_recebidos[i])
            print("Arquivo salvo com sucesso!")
        else:
            print("Erro: nem todos os blocos foram recebidos. Arquivo não salvo.")
            blocos_faltantes = [i for i in range(total_blocos)] if total_blocos else []
            blocos_faltantes = [i for i in blocos_faltantes if i not in blocos_recebidos]
            print(f"Blocos faltantes: {blocos_faltantes}")


if __name__ == '__main__':
    cliente = Cliente()
    cliente.main()