import pandas as pd
from cryptography.fernet import Fernet 

# Criar classe banco
class Banco:
    def __init__(self):
        self.clientes = []
        self.contas = []

    def adicionar_cliente(self, cliente):
        self.clientes.append(cliente)

    def criar_conta(self, conta):
        self.contas.append(conta)

# Criar classe cliente
class Cliente:
    def __init__(self, nome, cpf):
        self.nome = nome
        self.cpf = cpf

# Criar classe conta
class Conta:
    def __init__(self, numero, cliente):
        self.numero = numero
        self.cliente = cliente
        self.saldo = 0.0

    def depositar(self, valor):
        self.saldo += valor

    def sacar(self, valor):
        if valor <= self.saldo:
            self.saldo -= valor
            return True
        else:
            return False

    def consultar_saldo(self):
        return self.saldo   
    
# Criar classe banco de dados
class BancoDeDados:
    def __init__(self):
        self.clientes = pd.DataFrame(columns=['nome', 'cpf'])
        self.contas = pd.DataFrame(columns=['numero', 'cpf_cliente', 'saldo'])

    def adicionar_cliente(self, cliente):
        self.clientes = pd.concat([self.clientes, pd.DataFrame({'nome': [cliente.nome], 'cpf': [cliente.cpf]})], ignore_index=True)

    def criar_conta(self, conta):
        self.contas = pd.concat([self.contas, pd.DataFrame({'numero': [conta.numero], 'cpf_cliente': [conta.cliente.cpf], 'saldo': [conta.saldo]})], ignore_index=True)

    def atualizar_saldo(self, numero_conta, novo_saldo):
        self.contas.loc[self.contas['numero'] == str(numero_conta), 'saldo'] = novo_saldo

    def consultar_saldo(self, numero_conta):
        saldo = self.contas.loc[self.contas['numero'] == str(numero_conta), 'saldo']
        if not saldo.empty:
            return float(saldo.values[0])
        else:
            return None

    def realizar_transacao(self, numero_conta, valor, tipo):
        if tipo == 'deposito':
            saldo_atual = self.consultar_saldo(numero_conta)
            if saldo_atual is not None:
                self.atualizar_saldo(numero_conta, saldo_atual + valor)
                return True
            return False
        elif tipo == 'saque':
            saldo_atual = self.consultar_saldo(numero_conta)
            if saldo_atual is not None and saldo_atual >= valor:
                self.atualizar_saldo(numero_conta, saldo_atual - valor)
                return True
            else:
                return False
        else:
            raise ValueError("Tipo de transação inválido. Use 'deposito' ou 'saque'.")
        
# Criar classe banco de dados com persistencia
class BancoDeDadosPersistente(BancoDeDados):
    def __init__(self, arquivo_clientes='clientes.csv', arquivo_contas='contas.csv'):
        super().__init__()
        self.arquivo_clientes = arquivo_clientes
        self.arquivo_contas = arquivo_contas
        self.carregar_dados()

    def carregar_dados(self):
        try:
            self.clientes = pd.read_csv(self.arquivo_clientes)
            self.contas = pd.read_csv(self.arquivo_contas)
        except FileNotFoundError:
            pass

    def salvar_dados(self):
        self.clientes.to_csv(self.arquivo_clientes, index=False)
        self.contas.to_csv(self.arquivo_contas, index=False)

    def adicionar_cliente(self, cliente):
        super().adicionar_cliente(cliente)
        self.salvar_dados()

    def criar_conta(self, conta):
        super().criar_conta(conta)
        self.salvar_dados()

    def atualizar_saldo(self, numero_conta, novo_saldo):
        super().atualizar_saldo(numero_conta, novo_saldo)
        self.salvar_dados()

# Criar classe banco de dados com persistencia e criptografia
class BancoDeDadosPersistenteCriptografado(BancoDeDadosPersistente):
    def __init__(self, arquivo_clientes='clientes.csv', arquivo_contas='contas.csv', chave=None):
        # ATENÇÃO: Usando uma chave estática gerada para testes para evitar quebrar o CSV ao reiniciar
        self.chave = chave or b'G685mY3S7LPhX_VjE6F9W4v7S_unbXw5Bw7e_Vun7ks='
        self.fernet = Fernet(self.chave)
        super().__init__(arquivo_clientes, arquivo_contas)

    def criptografar(self, dados):
        return self.fernet.encrypt(str(dados).encode()).decode()

    def descriptografar(self, dados):
        return self.fernet.decrypt(str(dados).encode()).decode()

    def salvar_dados(self):
        if self.clientes.empty and self.contas.empty:
            return
            
        clientes_criptografados = self.clientes.copy()
        contas_criptografadas = self.contas.copy()

        if not clientes_criptografados.empty:
            clientes_criptografados['nome'] = clientes_criptografados['nome'].astype(str).apply(self.criptografar)
            clientes_criptografados['cpf'] = clientes_criptografados['cpf'].astype(str).apply(self.criptografar)

        if not contas_criptografadas.empty:
            contas_criptografadas['numero'] = contas_criptografadas['numero'].astype(str).apply(self.criptografar)
            contas_criptografadas['cpf_cliente'] = contas_criptografadas['cpf_cliente'].astype(str).apply(self.criptografar)
            contas_criptografadas['saldo'] = contas_criptografadas['saldo'].apply(lambda x: self.criptografar(str(x)))

        clientes_criptografados.to_csv(self.arquivo_clientes, index=False)
        contas_criptografadas.to_csv(self.arquivo_contas, index=False)

    def carregar_dados(self):
        try:
            clientes_criptografados = pd.read_csv(self.arquivo_clientes)
            contas_criptografadas = pd.read_csv(self.arquivo_contas)

            self.clientes = clientes_criptografados.copy()
            self.contas = contas_criptografadas.copy()

            if not self.clientes.empty:
                self.clientes['nome'] = self.clientes['nome'].apply(self.descriptografar)
                self.clientes['cpf'] = self.clientes['cpf'].apply(self.descriptografar)

            if not self.contas.empty:
                self.contas['numero'] = self.contas['numero'].apply(self.descriptografar)
                self.contas['cpf_cliente'] = self.contas['cpf_cliente'].apply(self.descriptografar)
                self.contas['saldo'] = self.contas['saldo'].apply(lambda x: float(self.descriptografar(str(x))))
        except FileNotFoundError:
            pass

# Criar classe banco de dados com persistencia, criptografia e autenticação
class BancoDeDadosPersistenteCriptografadoAutenticação(BancoDeDadosPersistenteCriptografado):
    def __init__(self, arquivo_clientes='clientes.csv', arquivo_contas='contas.csv', chave=None, senha=None):
        self.senha = senha
        super().__init__(arquivo_clientes, arquivo_contas, chave)

    def autenticar(self, senha):
        return self.senha == senha
    
# Criar classe banco de dados com persistencia, criptografia, autenticação e autorização
class BancoDeDadosPersistenteCriptografadoAutenticadoAutorizado(BancoDeDadosPersistenteCriptografadoAutenticação):
    def __init__(self, arquivo_clientes='clientes.csv', arquivo_contas='contas.csv', chave=None, senha=None, autorizacoes=None):
        self.autorizacoes = autorizacoes or {}
        super().__init__(arquivo_clientes, arquivo_contas, chave, senha)

    def autorizar(self, usuario, acao):
        return self.autorizacoes.get(usuario) == acao
    
# Criar classe banco de dados com persistencia, criptografia, autenticação, autorização e auditoria
class BancoDeDadosPersistenteCriptografadoAutenticadoAutorizadoAuditoria(BancoDeDadosPersistenteCriptografadoAutenticadoAutorizado):
    def __init__(self, arquivo_clientes='clientes.csv', arquivo_contas='contas.csv', chave=None, senha=None, autorizacoes=None, auditoria=None):
        self.auditoria = auditoria or []
        super().__init__(arquivo_clientes, arquivo_contas, chave, senha, autorizacoes)

    def auditar(self, acao):
        self.auditoria.append(acao)

# Criar classe banco de dados com persistencia, criptografia, autenticação, autorização, auditoria e backup
class BancoDeDadosPersistenteCriptografadoAutenticadoAutorizadoAuditoriaBackup(BancoDeDadosPersistenteCriptografadoAutenticadoAutorizadoAuditoria):
    def __init__(self, arquivo_clientes='clientes.csv', arquivo_contas='contas.csv', chave=None, senha=None, autorizacoes=None, auditoria=None, backup=None):
        self.backup = backup or []
        super().__init__(arquivo_clientes, arquivo_contas, chave, senha, autorizacoes, auditoria)

    def fazer_backup(self):
        self.backup.append((self.clientes.copy(), self.contas.copy()))

# Criar classe banco de dados com persistencia, criptografia, autenticação, autorização, auditoria, backup e recuperação
class BancoDeDadosPersistenteCriptografadoAutenticadoAutorizadoAuditoriaBackupRecuperacao(BancoDeDadosPersistenteCriptografadoAutenticadoAutorizadoAuditoriaBackup):
    def __init__(self, arquivo_clientes='clientes.csv', arquivo_contas='contas.csv', chave=None, senha=None, autorizacoes=None, auditoria=None, backup=None):
        super().__init__(arquivo_clientes, arquivo_contas, chave, senha, autorizacoes, auditoria, backup)

    def recuperar_backup(self, indice):
        if 0 <= indice < len(self.backup):
            self.clientes, self.contas = self.backup[indice]
            self.salvar_dados()

# Criar classe banco de dados com persistencia, criptografia, autenticação, autorização, auditoria, backup, recuperação e monitoramento
class BancoDeDadosPersistenteCriptografadoAutenticadoAutorizadoAuditoriaBackupRecuperacaoMonitoramento(BancoDeDadosPersistenteCriptografadoAutenticadoAutorizadoAuditoriaBackupRecuperacao):
    def __init__(self, arquivo_clientes='clientes.csv', arquivo_contas='contas.csv', chave=None, senha=None, autorizacoes=None, auditoria=None, backup=None, monitoramento=None):
        self.monitoramento = monitoramento or []
        super().__init__(arquivo_clientes, arquivo_contas, chave, senha, autorizacoes, auditoria, backup)

    def monitorar(self, acao):
        self.monitoramento.append(acao)

# Criar classe banco de dados com persistencia, criptografia, autenticação, autorização, auditoria, backup, recuperação, monitoramento e análise
class BancoDeDadosPersistenteCriptografadoAutenticadoAutorizadoAuditoriaBackupRecuperacaoMonitoramentoAnalise(BancoDeDadosPersistenteCriptografadoAutenticadoAutorizadoAuditoriaBackupRecuperacaoMonitoramento):
    def __init__(self, arquivo_clientes='clientes.csv', arquivo_contas='contas.csv', chave=None, senha=None, autorizacoes=None, auditoria=None, backup=None, monitoramento=None, analise=None):
        self.analise = analise or []
        super().__init__(arquivo_clientes, arquivo_contas, chave, senha, autorizacoes, auditoria, backup, monitoramento)

    def analisar(self, acao):
        self.analise.append(acao)

# Criar classe banco de dados com persistencia, criptografia, autenticação, autorização, auditoria, backup, recuperação, monitoramento, análise e relatórios
class BancoDeDadosPersistenteCriptografadoAutenticadoAutorizadoAuditoriaBackupRecuperacaoMonitoramentoAnaliseRelatorios(BancoDeDadosPersistenteCriptografadoAutenticadoAutorizadoAuditoriaBackupRecuperacaoMonitoramentoAnalise):
    def __init__(self, arquivo_clientes='clientes.csv', arquivo_contas='contas.csv', chave=None, senha=None, autorizacoes=None, auditoria=None, backup=None, monitoramento=None, analise=None, relatorios=None):
        self.relatorios = relatorios or []
        super().__init__(arquivo_clientes, arquivo_contas, chave, senha, autorizacoes, auditoria, backup, monitoramento, analise)

    def gerar_relatorio(self, acao):
        self.relatorios.append(acao)

# Criar classe banco de dados com persistencia, criptografia, autenticação, autorização, auditoria, backup, recuperação, monitoramento, análise, relatórios e alertas
class BancoDeDadosPersistenteCriptografadoAutenticadoAutorizadoAuditoriaBackupRecuperacaoMonitoramentoAnaliseRelatoriosAlertas(BancoDeDadosPersistenteCriptografadoAutenticadoAutorizadoAuditoriaBackupRecuperacaoMonitoramentoAnaliseRelatorios):
    def __init__(self, arquivo_clientes='clientes.csv', arquivo_contas='contas.csv', chave=None, senha=None, autorizacoes=None, auditoria=None, backup=None, monitoramento=None, analise=None, relatorios=None, alertas=None):
        self.alertas = alertas or []
        super().__init__(arquivo_clientes, arquivo_contas, chave, senha, autorizacoes, auditoria, backup, monitoramento, analise, relatorios)

    def enviar_alerta(self, acao):
        self.alertas.append(acao)
    
# Criar classe banco de dados com persistencia, criptografia, autenticação, autorização, auditoria, backup, recuperação, monitoramento, análise, relatórios, alertas e notificações
class BancoDeDadosPersistenteCriptografadoAutenticadoAutorizadoAuditoriaBackupRecuperacaoMonitoramentoAnaliseRelatoriosAlertasNotificacoes(BancoDeDadosPersistenteCriptografadoAutenticadoAutorizadoAuditoriaBackupRecuperacaoMonitoramentoAnaliseRelatoriosAlertas):
    def __init__(self, arquivo_clientes='clientes.csv', arquivo_contas='contas.csv', chave=None, senha=None, autorizacoes=None, auditoria=None, backup=None, monitoramento=None, analise=None, relatorios=None, alertas=None, notificacoes=None):
        self.notificacoes = notificacoes or []
        super().__init__(arquivo_clientes, arquivo_contas, chave, senha, autorizacoes, auditoria, backup, monitoramento, analise, relatorios, alertas)

    def enviar_notificacao(self, acao):
        self.notificacoes.append(acao)

# Criar classe banco de dados com persistencia, criptografia, autenticação, autorização, auditoria, backup, recuperação, monitoramento, análise, relatórios, alertas, notificações e integração com API
class BancoDeDadosPersistenteCriptografadoAutenticadoAutorizadoAuditoriaBackupRecuperacaoMonitoramentoAnaliseRelatoriosAlertasNotificacoesIntegracaoAPI(BancoDeDadosPersistenteCriptografadoAutenticadoAutorizadoAuditoriaBackupRecuperacaoMonitoramentoAnaliseRelatoriosAlertasNotificacoes):
    def __init__(self, arquivo_clientes='clientes.csv', arquivo_contas='contas.csv', chave=None, senha=None, autorizacoes=None, auditoria=None, backup=None, monitoramento=None, analise=None, relatorios=None, alertas=None, notificacoes=None, integracao_api=None):
        self.integracao_api = integracao_api or []
        super().__init__(arquivo_clientes, arquivo_contas, chave, senha, autorizacoes, auditoria, backup, monitoramento, analise, relatorios, alertas, notificacoes)

    def integrar_api(self, acao):
        self.integracao_api.append(acao)

# Criar classe banco de dados com persistencia, criptografia, autenticação, autorização, auditoria, backup, recuperação, monitoramento, análise, relatórios, alertas, notificações, integração com API e aprendizado de máquina
class BancoDeDadosPersistenteCriptografadoAutenticadoAutorizadoAuditoriaBackupRecuperacaoMonitoramentoAnaliseRelatoriosAlertasNotificacoesIntegracaoAPIAprendizadoMaquina(BancoDeDadosPersistenteCriptografadoAutenticadoAutorizadoAuditoriaBackupRecuperacaoMonitoramentoAnaliseRelatoriosAlertasNotificacoesIntegracaoAPI):
    def __init__(self, arquivo_clientes='clientes.csv', arquivo_contas='contas.csv', chave=None, senha=None, autorizacoes=None, auditoria=None, backup=None, monitoramento=None, analise=None, relatorios=None, alertas=None, notificacoes=None, integracao_api=None, aprendizado_maquina=None):
        self.aprendizado_maquina = aprendzedo_maquina = aprendizado_maquina or []
        super().__init__(arquivo_clientes, arquivo_contas, chave, senha, autorizacoes, auditoria, backup, monitoramento, analise, relatorios, alertas, notificacoes, integracao_api)

    def treinar_modelo(self, acao):
        self.aprendizado_maquina.append(acao)

# Criar classe banco de dados com persistencia, criptografia, autenticação, autorização, auditoria, backup, recuperação, monitoramento, análise, relatórios, alertas, notificações, integração com API, aprendizado de máquina e inteligência artificial
class BancoDeDadosPersistenteCriptografadoAutenticadoAutorizadoAuditoriaBackupRecuperacaoMonitoramentoAnaliseRelatoriosAlertasNotificacoesIntegracaoAPIAprendizadoMaquinaInteligenciaArtificial(BancoDeDadosPersistenteCriptografadoAutenticadoAutorizadoAuditoriaBackupRecuperacaoMonitoramentoAnaliseRelatoriosAlertasNotificacoesIntegracaoAPIAprendizadoMaquina):
    def __init__(self, arquivo_clientes='clientes.csv', arquivo_contas='contas.csv', chave=None, senha=None, autorizacoes=None, auditoria=None, backup=None, monitoramento=None, analise=None, relatorios=None, alertas=None, notificacoes=None, integracao_api=None, aprendizado_maquina=None, inteligencia_artificial=None):
        self.inteligencia_artificial = inteligencia_artificial or []
        super().__init__(arquivo_clientes, arquivo_contas, chave, senha, autorizacoes, auditoria, backup, monitoramento, analise, relatorios, alertas, notificacoes, integracao_api, aprendizado_maquina)

    def aplicar_ia(self, acao):
        self.inteligencia_artificial.append(acao)

# Criar interação com o usuário para cadastro de clientes e contas
def main():
    banco = BancoDeDadosPersistenteCriptografadoAutenticadoAutorizadoAuditoriaBackupRecuperacaoMonitoramentoAnaliseRelatoriosAlertasNotificacoesIntegracaoAPIAprendizadoMaquinaInteligenciaArtificial(senha="senha123")

    while True:
        print("\n--- Sistema Bancário BankBrasil ---")
        print("1. Adicionar cliente")
        print("2. Criar conta")
        print("3. Consultar saldo")
        print("4. Transferência")
        print("5. Depositar")
        print("6. Sacar")
        print("7. Sair")
        opcao = input("Escolha uma opção: ")

        if opcao == "1":
            nome = input("Digite o nome do cliente: ")
            cpf = input("Digite o CPF do cliente: ")
            cliente = Cliente(nome, cpf)
            banco.adicionar_cliente(cliente)
            print("Cliente adicionado com sucesso!")

        elif opcao == "2":
            numero = input("Digite o número da conta: ")
            cpf_cliente = input("Digite o CPF do cliente: ")
            
            # Buscando corretamente no DataFrame
            cliente = next((c for c in banco.clientes.itertuples() if str(c.cpf) == str(cpf_cliente)), None)
            if cliente:
                conta = Conta(numero, Cliente(cliente.nome, cliente.cpf))
                banco.criar_conta(conta)
                print("Conta criada com sucesso!")
            else:
                print("Cliente não encontrado.")

        elif opcao == "3":
            numero_conta = input("Digite o número da conta: ")
            saldo = banco.consultar_saldo(numero_conta)
            if saldo is not None:
                print(f"Saldo da conta {numero_conta}: R${float(saldo):.2f}")
            else:
                print("Conta não encontrada.")

        elif opcao == "4":
            numero_conta_origem = input("Digite o número da conta de origem: ")
            try:
                valor = float(input("Digite o valor da transferência: "))
                numero_conta_destino = input("Digite o número da conta de destino: ")
                
                # Executa a lógica de saque da origem e depósito no destino
                if banco.realizar_transacao(numero_conta_origem, valor, 'saque'):
                    if banco.realizar_transacao(numero_conta_destino, valor, 'deposito'):
                        print("Transferência realizada com sucesso!")
                    else:
                        # Estorno caso a conta de destino não exista
                        banco.realizar_transacao(numero_conta_origem, valor, 'deposito')
                        print("Erro: Conta de destino não encontrada. Valor estornado.")
                else:
                    print("Saldo insuficiente ou conta de origem não encontrada.")
            except ValueError:
                print("Valor inválido inserido.")
                
        elif opcao == "5":
            numero_conta = input("Digite o número da conta: ")
            valor = float(input("Digite o valor do depósito: "))
            if banco.realizar_transacao(numero_conta, valor, 'deposito'):
                print("Depósito realizado com sucesso!")
            else:
                print("Conta não encontrada.")
        elif opcao == "6":
            numero_conta = input("Digite o número da conta: ")
            valor = float(input("Digite o valor do saque: "))
            if banco.realizar_transacao(numero_conta, valor, 'saque'):
                print("Saque realizado com sucesso!")
            else:
                print("Saldo insuficiente ou conta não encontrada.")
        elif opcao == "7":
            print("Saindo do sistema. Até logo!")               
            break       
        else:
            print("Opção inválida. Tente novamente.")

if __name__ == "__main__":
    main()