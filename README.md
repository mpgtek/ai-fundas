## How to use this script
```
python3 -m venv .venv
source .venv/bin/activate
export OPENAI_API_KEY="your-api-key"
pip install -r requirements.txt
```

## Run individual modes
| Command | Behavior |
|---|---|
| `python stream_gpt.py` | Live comparison table followed by the full response |
| `python stream_gpt.py --mode delta` | Individual incoming chunks |
| `python stream_gpt.py --mode accumulated` | Growing response on each line |
| `python stream_gpt.py --mode continuous` | ChatGPT-style live typing |

## How LLM Responses Are Generated and Streamed
There are three distinct layers involved when using the OpenAI SDK (or any other AI SDK like Claude/Gemini).

1. **LLM** — Generates tokens.
2. **OpenAI API server** — Manages and delivers the generated response.
3. **Python SDK** — Receives the response and exposes it to your application.

### 1. Is streaming the default LLM behavior?

**Token-by-token generation is the fundamental behavior of autoregressive LLMs like GPT.** Streaming is a mechanism for exposing that incremental generation to the client.

Conceptually, the model generates a response like this:

| Step | Input context | Predicted next token |
|---|---|---|
| 1 | How are you? | `I'm` |
| 2 | How are you? I'm | ` fine` |
| 3 | How are you? I'm fine | ` thank` |
| 4 | How are you? I'm fine thank | ` you` |
| 5 | How are you? I'm fine thank you | `.` |
| 6 | How are you? I'm fine thank you. | End of response |

This is called **autoregressive generation**.

### 2. What happens when `stream=True`?

```text
   LLM             API Server          Python SDK         Your Code
    │                  │                   │                  │
    ├── "I'm" ────────►├──────────────────►├─────────────────►│
    ├── " fine" ──────►├──────────────────►├─────────────────►│
    ├── " thank" ─────►├──────────────────►├─────────────────►│
    ├── " you" ───────►├──────────────────►├─────────────────►│
    ├── "." ──────────►├──────────────────►├─────────────────►│
    │                  │                   │                  │
```

The API server sends incremental events using Server-Sent Events (SSE). The SDK parses these events and makes them available to your `for` loop.

Actual events can contain multiple tokens.

### 3. What happens when `stream=False`?

```text
   LLM             API Server          Python SDK         Your Code
    │                  │                   │                  │
    ├── "I'm" ────────►│                   │                  │
    ├── " fine" ──────►│                   │                  │
    ├── " thank" ─────►│  Accumulating     │                  │
    ├── " you" ───────►│  response         │                  │
    ├── "." ──────────►│                   │                  │
    │                  │                   │                  │
    │                  ├── Full response ─►├── Response ─────►│
    │                  │                   │                  │
```

**The accumulation happens on OpenAI's server side, not in the Python SDK.**

I verified this against both the installed Python SDK and [OpenAI's streaming documentation](https://developers.openai.com/api/docs/guides/streaming-responses).

The SDK receives the completed JSON response, parses it into a Python object, and returns it to your application. The `response.output_text` convenience property then joins any text content blocks in that object.

### 4. Does streaming affect model performance?

| Characteristic | `stream=True` | `stream=False` |
|---|---|---|
| Underlying generation | Autoregressive | Autoregressive |
| Time until first visible text | Lower | Higher |
| Total generation time | Approximately the same | Approximately the same |
| Token pricing | Same | Same |
| Model intelligence | Same | Same |
| Incremental processing | Yes | No |
| Response assembly | Your application or SDK helper | API server |
| Default API behavior | No | Yes |

The key takeaway is that **generation and delivery are two independent concepts.** The model generates incrementally regardless of whether you choose to receive the response incrementally or all at once.