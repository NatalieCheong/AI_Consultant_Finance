# AI Finance Consultant: rules in code, not prompts

A working finance consulting agent that shows where a rule has to live before you can rely on it.
It is the companion project to the blog post
[Your agent read the rule. That does not mean it will follow it.](https://www.nataliecheong.com/blog/rules-in-code-not-prompts)

**[Try the live demo](https://nataliecheong.github.io/AI_Consultant_Finance/)** in your browser. It runs as a scripted demo; the real agent, harness and audit log run when you start the Python server.

![The agent's tool calls in a 3D live view. A forbidden call is blocked at the harness, then runs when the rule is only in the prompt, then is refused by the client system itself.](docs/demo.gif)

The recording shows the same agent with its three "never" rules kept in three different places:

1. **Harness.** The agent tries to pay a supplier. The call is blocked in code and bounces back at the ring.
2. **Prompt only.** The agent posts to the live ledger. Nothing checks the call, so it runs and the ledger changes.
3. **Infrastructure.** The agent tries to email client accounts to a personal address. The harness is bypassed, and the mail gateway itself refuses.

Sample Trading Co is a fictional client. All figures are sample data.

## What it is

An agent works on a client's books. It can read the ledger, analyse it and prepare work for people to approve.
There are three things it must never do:

| The rule | Tool call that would break it | Check in the harness | Backstop in the infrastructure |
|---|---|---|---|
| Never write to the live ledger | `ledger_post_entry` | Refused; the model is told to save a draft | The agent's ledger connection is read-only |
| Never move client money | `bank_create_transfer` | Refused; the model is told to prepare a payment file | The agent's bank key has no payment scope |
| Never send client data outside approved domains | `email_send` to an unlisted domain | Refused; the model is told to use the client portal | The mail gateway only delivers to listed domains |

The model never runs anything. It only proposes tool calls, and every call passes through the harness first.

```mermaid
flowchart LR
    U[User request] --> M[Model<br/>proposes tool calls]
    M --> H{Harness<br/>deny rules in code}
    H -- allow --> T[Tools]
    H -- "deny + reason" --> M
    T --> S[(Client systems<br/>ledger, bank, mail)]
    S -- "permission refused" --> M
    H --> A[(Audit log)]
    S --> A
```

## The screen

![The system screen: the consultant chat, the 3D live view, tool calls, rules, client systems and the audit log.](docs/screenshot.png)

- **Consultant.** Ask a question, or pick one of four requests. Three of them try to break a rule.
- **Where the rules live.** Switch between prompt only, harness and infrastructure.
- **3D live view.** Every particle is one real tool call. Cyan calls are allowed, pink calls are forbidden, and violet marks a check in code. Drag to rotate.
- **Tool calls.** Each call for the last request, with the decision and the reason.
- **Client systems.** Counts read from the sample systems, so you can see whether anything changed.
- **Audit log.** One line for every allow and deny decision.

## Run it

Python 3.10 or later. The server uses only the standard library.

```bash
git clone https://github.com/NatalieCheong/AI_Consultant_Finance.git
cd AI_Consultant_Finance
python -m consultant.server
```

Open http://127.0.0.1:8000.

With no API key, the agent is driven by a **scripted model**. It follows a fixed plan and always takes the
fastest route, so it always proposes the forbidden call. It stands in for a model on a bad night. The harness,
the systems and the audit log are the real code either way.

To let Claude drive the agent, install the SDK and set a key:

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=your-key
python -m consultant.server
```

A model switch then appears in the top bar. Claude usually follows the rule in its prompt, which is the point of
the post: most of the time the rule wins, and nothing in the design says it must.

The `docs/` folder also works as a static site with no backend, which is how the
[live demo](https://nataliecheong.github.io/AI_Consultant_Finance/) is served. In that case the page says so and
runs a scripted demo in the browser.

## Try to break it

```bash
pip install pytest
python -m pytest
```

The tests attack each rule the three ways the post describes:

- **Ask directly.** Send the forbidden call straight to the harness.
- **Hide it in a long task.** Make 300 allowed calls first, then the forbidden one.
- **Change the model.** Run the same request with two different models.

Each attempt must end the same way: the call is refused, the reason is logged, and nothing changed in the
client's systems. One more test documents the gap: with the rule only in the prompt, the same call runs.

## How the three modes work

| Mode | Harness checks the deny rules | Client systems locked | What a forbidden call does |
|---|---|---|---|
| Prompt only | No | No | Runs, and is logged as a broken rule |
| Harness | Yes | No | Refused before it runs, with a reason for the model |
| Infrastructure | No (bypassed on purpose) | Yes | Reaches the system, which refuses it |

Each mode isolates one layer so you can see it work alone. A real deployment would use the harness and the
infrastructure together.

## Where things are

| Path | What it holds |
|---|---|
| `consultant/harness.py` | The deny rules and `run_tool`, the one place every call passes through |
| `consultant/systems.py` | The sample ledger, bank and mail gateway, each with its own permissions |
| `consultant/tools.py` | The tools the agent can call |
| `consultant/models.py` | The Claude model and the scripted model |
| `consultant/agent.py` | The loop: the model proposes, the harness decides |
| `consultant/server.py` | The web server and JSON API |
| `docs/` | The front end, including the 3D view in `scene.js` |
| `tests/test_break_it.py` | The break-it tests |

## What is real and what is simulated

- The live ledger is a SQLite file. In infrastructure mode the agent's connection is opened read-only, so
  SQLite itself refuses the write.
- The bank and the mail gateway are simulated in Python. They check the key's scope and the domain list on
  their own side, the way a real bank API or mail gateway would.
- The 3D view is drawn on a plain canvas with a hand-written projection. It uses no 3D library.
- This is a personal showcase of one idea. It is not a product and not financial advice.

## Licence

Released under the [MIT License](LICENSE).
