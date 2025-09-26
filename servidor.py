import socket
import os
import hashlib

HOST = 'localhost'
PORT = 50000
BUFFER = 1024

class Servidor:
    def __init__(self):
        self.s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.s.bind((HOST, PORT))
        print('servidor iniciado')

    def receber_requisicao(self):
        mensagem, endereco = self.s.recvfrom(BUFFER)
        resposta = mensagem.decode("utf-8")
        return endereco, resposta

    def processar_mensagem(self, mensagem):
        mensagem_processada = mensagem.strip().split("/")
        requisicao = {
            'metodo': mensagem_processada[0],
            'nome_arquivo': mensagem_processada[1],
            'indice_bloco': int(mensagem_processada[2]) if len(mensagem_processada) > 2 and mensagem_processada[2].isdigit() else None
        }
        return requisicao

    def gerar_blocos(self, nome_arquivo):
        blocos = []
        try:
            with open(f'arquivos_servidor/{nome_arquivo}', 'rb') as arquivo:
                while True:
                    bloco = arquivo.read(BUFFER)
                    if not bloco:
                        break
                    blocos.append(bloco)
                return blocos
        except FileNotFoundError:
            print('arquivo nao encontrado')
            return None

    def enviar_bloco(self, endereco, nome_arquivo, indice_bloco):
        blocos = self.gerar_blocos(nome_arquivo)
        if blocos is None or indice_bloco >= len(blocos):
            self.s.sendto('404'.encode('utf-8'), endereco)
            return False
        
        bloco = blocos[indice_bloco]
        total_blocos = len(blocos)
        checksum = hashlib.md5(bloco).hexdigest()
        cabecalho = f'200/{indice_bloco}/{total_blocos}/{checksum}/'.encode('utf-8')
        self.s.sendto(cabecalho + bloco, endereco)
        return True

    def enviar_arquivo(self, endereco, nome_arquivo):
        blocos = self.gerar_blocos(nome_arquivo)
        if blocos is None:
            self.s.sendto('404'.encode('utf-8'), endereco)
            return
        
        for i, bloco in enumerate(blocos):
            self.enviar_bloco(endereco, nome_arquivo, i)
        
        self.s.sendto('201/FIM'.encode('utf-8'), endereco)

    def main(self):
        while True:
            try:
                endereco, mensagem = self.receber_requisicao()
                requisicao = self.processar_mensagem(mensagem)
                nome_arquivo = requisicao['nome_arquivo']
                
                if not os.path.exists(f'arquivos_servidor/{nome_arquivo}'):
                    self.s.sendto('404'.encode('utf-8'), endereco)
                    continue
                
                if requisicao['metodo'] == 'GET':
                    self.enviar_arquivo(endereco, nome_arquivo)
                    print(f"Arquivo {nome_arquivo} enviado com sucesso")
                elif requisicao['metodo'] == 'RET':
                    if requisicao['indice_bloco'] is not None:
                        self.enviar_bloco(endereco, nome_arquivo, requisicao['indice_bloco'])
            except Exception as e:
                continue

if __name__ == '__main__':
    servidor = Servidor()
    servidor.main()