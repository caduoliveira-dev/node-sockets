# Sistema Distribuído de Consulta de Nós Ativos

Sistema cliente-servidor usando sockets TCP em Python puro (apenas bibliotecas padrão), onde múltiplos clientes se registram como nós e o servidor mantém o controle de quais estão ativos.

## Demonstração

![Demo](demo.gif)

## Arquitetura

- **server.py** — Servidor central que aceita conexões TCP, processa comandos e mantém o registro dos nós em memória.
- **client.py** — Cliente que representa um nó distribuído. Conecta-se ao servidor, se registra e envia heartbeats automaticamente.

## Protocolo de Comunicação

Protocolo textual sobre TCP. Cada mensagem é uma linha de texto.

| Comando              | Descrição                        | Resposta esperada            |
|----------------------|----------------------------------|------------------------------|
| `REGISTER:<node_id>` | Registra um nó no servidor       | `OK:REGISTERED`              |
| `HEARTBEAT:<node_id>`| Informa que o nó continua ativo  | `OK:HEARTBEAT`               |
| `LIST`               | Consulta os nós ativos           | `NODES:node1,node2,...`      |
| `QUIT:<node_id>`     | Desconecta o nó                  | `OK:BYE`                     |
| (comando inválido)   | —                                | `ERROR:UNKNOWN_COMMAND`      |

## Regras de Negócio

- **Registro**: o servidor armazena o nó e o horário do último heartbeat.
- **Heartbeat**: o cliente envia automaticamente a cada 3 segundos. O servidor atualiza o timestamp.
- **Expiração**: nós que ficam mais de **10 segundos** sem enviar heartbeat são considerados inativos e removidos automaticamente pelo servidor.
- **Consulta (LIST)**: retorna apenas os nós ativos (dentro do prazo de heartbeat).
- **Desconexão (QUIT)**: remove o nó da lista imediatamente.

## Como Executar

### 1. Iniciar o servidor

```bash
python server.py
```

O servidor escuta em `127.0.0.1:5000`.

### 2. Conectar clientes

Em terminais separados:

```bash
python client.py node1
python client.py node2
python client.py node3
```

### 3. Comandos do cliente

Após conectar, o cliente exibe um menu interativo:

- `1` — Lista os nós ativos
- `2` — Desconecta e encerra

Os heartbeats são enviados automaticamente em segundo plano.

## Requisitos

- Python 3
- Nenhuma dependência externa
