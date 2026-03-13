# Sistema Distribuído com Sockets em Python

Aplicação distribuída simples com **sockets TCP** em Python 3: um servidor central e múltiplos clientes (nós) que se registram, enviam heartbeats, consultam nós ativos e se desconectam.

## Requisitos

- Python 3.x
- Apenas bibliotecas padrão (sem frameworks de rede, HTTP, gRPC, etc.)

## Arquivos

| Arquivo        | Descrição                                                                 |
|----------------|----------------------------------------------------------------------------|
| `server.py`    | Servidor TCP: escuta conexões, processa comandos e mantém registro de nós |
| `client.py`    | Cliente interativo: REGISTER, HEARTBEAT, LIST, QUIT                        |
| `PROTOCOL.md`  | Especificação do protocolo textual de mensagens                           |

## Como executar

### 1. Iniciar o servidor

```bash
python server.py
```

O servidor fica escutando em `0.0.0.0:9999`. Nós que ficarem mais de **10 segundos** sem heartbeat são considerados inativos e não aparecem em `LIST`.

### 2. Conectar clientes

Em outros terminais:

```bash
python client.py
```

Ou em máquina/porta diferentes:

```bash
python client.py 192.168.1.10 9999
```

### 3. Comandos no cliente

- **REGISTER &lt;id&gt;** — Registra o nó (ex.: `REGISTER no1`). Após isso, heartbeats são enviados automaticamente a cada 3 segundos.
- **HEARTBEAT** — Envia um heartbeat manual (opcional; o automático já mantém o nó ativo).
- **LIST** — Lista os nós ativos no servidor.
- **QUIT** — Remove o nó e encerra a conexão.

## Exemplo de uso

**Terminal 1 (servidor):**
```
Servidor escutando em 0.0.0.0:9999
Nós expiram após 10s sem heartbeat.
[('127.0.0.1', 12345)] Nó registrado: no1
[('127.0.0.1', 12346)] Nó registrado: no2
[('127.0.0.1', 12345)] Nó desconectado: no1
```

**Terminal 2 (cliente no1):**
```
> REGISTER no1
Registrado com sucesso.
> LIST
Nós ativos: no1, no2
> QUIT
OK:BYE
```

**Terminal 3 (cliente no2):**
```
> REGISTER no2
Registrado com sucesso.
> LIST
Nós ativos: no1, no2
```

## Regras de negócio

- **Registro:** `REGISTER:<node_id>` grava o nó e o horário do último heartbeat.
- **Heartbeat:** `HEARTBEAT:<node_id>` atualiza o timestamp; o nó precisa estar registrado.
- **Listagem:** `LIST` retorna só nós com heartbeat nos últimos 10 segundos.
- **Desconexão:** `QUIT:<node_id>` remove o nó e o servidor encerra o atendimento daquele cliente.

## Concorrência e robustez

- O servidor usa **uma thread por cliente** para atender várias conexões em paralelo.
- O estado dos nós é protegido por **lock** no registro (heartbeat, lista, remoção).
- Mensagens são **texto em UTF-8**, uma por linha (`\n`), sem dependência de bibliotecas externas de serialização.
- Cliente usa **lock** para serializar envio/recebimento quando há thread de heartbeat e comandos do usuário no mesmo socket.

## Protocolo

Detalhes dos comandos e respostas estão em [PROTOCOL.md](PROTOCOL.md).
