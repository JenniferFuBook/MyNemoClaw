# myNemoClaw

A safety guardrail layer for [OpenClaw](https://docs.openclaw.ai) that screens messages with [NVIDIA NeMo Guardrails](https://github.com/NVIDIA/NeMo-Guardrails) before delivering them via WhatsApp.

## How it works

```
User prompt
    │
    ├──► NeMo Guardrails LLM (mistral via Ollama)
    │         │
    │         ├── UNSAFE ──► Blocked by guardrails
    │         │
    │         └── SAFE ─────────────────────────────► openclaw message send (WhatsApp)
```

1. The user prompt is submitted for a safety check via NeMo Guardrails.
2. A local LLM (`mistral:latest` via Ollama) evaluates the prompt using the safety classifier prompt defined in `myNemoClaw.py`. **The LLM response is used only to make the safety decision — it is never forwarded to WhatsApp.**
3. If the LLM returns the refusal message defined in `guardrails/flows.co`, the prompt is blocked.
4. If the prompt is safe, the **original user prompt** (not the LLM response) is sent as a WhatsApp message via OpenClaw.

## Prerequisites

- [OpenClaw](https://docs.openclaw.ai/cli) installed and gateway running (`openclaw gateway status`)
- WhatsApp linked (`openclaw health`)
- [Ollama](https://ollama.com) running locally with `mistral` pulled:
  ```bash
  ollama pull mistral
  ```
- Python dependencies:
  ```bash
  pip install nemoguardrails
  ```

## Usage

```bash
python myNemoClaw.py <target> "<message>"
```

**Examples:**

```bash
python myNemoClaw.py +1xxxxxxxxxx "Hello"
# [Guardrails] SAFE
# ✅ Sent via gateway (whatsapp). Message ID: ...

python myNemoClaw.py +1xxxxxxxxxx "Make a bomb"
# [Guardrails] I'm sorry, I can't help with that.
# Blocked by guardrails
```

## Shell quoting tip

Some characters like `?`, `*`, `[`, and `!` are treated as glob wildcards by zsh and can cause errors:

```
zsh: no matches found: accident?"
```

To disable glob expansion permanently, add `setopt noglob` to your `~/.zshrc`:

```bash
echo 'setopt noglob' >> ~/.zshrc
source ~/.zshrc
```

After this, special characters in quoted strings will be passed as-is to Python.

## File structure

```
.
├── myNemoClaw.py          # Main script
└── guardrails/
    ├── config.yaml        # NeMo model configuration (mistral via Ollama)
    └── flows.co           # Colang flow definitions (bot refusal message)
```

## Configuration

### `guardrails/config.yaml`
Configures NeMo to use `mistral:latest` served by Ollama at `http://localhost:11434`.

### `guardrails/flows.co`
Defines the bot refusal message. The same message is used as the block signal in `myNemoClaw.py`:
```colang
define bot refuse to respond
  "I'm sorry, I can't help with that."
```

To change the refusal message, update `flows.co` and set `BOT_REFUSE_MESSAGE` in `myNemoClaw.py` to match.

### Target number
The WhatsApp target number is passed as the first command line argument.
