# Protocolo de Comunicação (TCP, textual)

Todas as mensagens são linhas de texto em UTF-8, terminadas com `\n`. Uma mensagem = uma linha.

## Comandos (cliente → servidor)

| Comando           | Descrição                                      | Exemplo        |
|-------------------|------------------------------------------------|----------------|
| `REGISTER:<id>`   | Registra o nó com o identificador dado         | `REGISTER:no1` |
| `HEARTBEAT:<id>`  | Atualiza o timestamp de atividade do nó        | `HEARTBEAT:no1`|
| `LIST`            | Solicita a lista de nós considerados ativos    | `LIST`         |
| `QUIT:<id>`       | Remove o nó e encerra a sessão                  | `QUIT:no1`     |

- `<id>` não deve conter `:` nem quebra de linha.
- O servidor considera um nó **ativo** se recebeu heartbeat nos últimos 10 segundos. Nós inativos não aparecem em `LIST`.

## Respostas (servidor → cliente)

| Resposta           | Significado                                    |
|--------------------|------------------------------------------------|
| `OK:REGISTERED`    | Nó registrado com sucesso                      |
| `OK:HEARTBEAT`     | Heartbeat recebido e timestamp atualizado     |
| `NODES:id1,id2,...`| Lista de nós ativos (vazia = `NODES:`)        |
| `OK:BYE`           | Nó removido; conexão pode ser fechada         |
| `ERROR:UNKNOWN_COMMAND` | Comando não reconhecido                  |
| `ERROR:INVALID_NODE_ID` | Identificador de nó ausente ou inválido   |
| `ERROR:NOT_REGISTERED`  | Heartbeat para nó não registrado          |

## Ordem típica

1. Cliente conecta (TCP).
2. Cliente envia `REGISTER:<id>` e recebe `OK:REGISTERED`.
3. Cliente envia `HEARTBEAT:<id>` periodicamente (ex.: a cada 3 s) e recebe `OK:HEARTBEAT`.
4. Cliente pode enviar `LIST` a qualquer momento e recebe `NODES:...`.
5. Para sair, cliente envia `QUIT:<id>`, recebe `OK:BYE` e fecha a conexão.

## Framing

- Uma mensagem = uma linha (terminada por `\n`).
- Não há length-prefix; o receptor lê até encontrar `\n`.
