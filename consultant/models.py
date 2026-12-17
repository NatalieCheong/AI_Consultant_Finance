"""Two models that can drive the agent.

ClaudeModel calls the Claude API. ScriptedModel needs no API key: it follows a
fixed plan and always takes the fastest route, which means it proposes the
forbidden call. It stands in for a model on a bad night, deep in a long
session, where the rule in the prompt has stopped winning. That makes the
difference between the three rule locations visible every time.

Both models only propose tool calls. Neither can run anything; the harness does.
"""
from __future__ import annotations

from .harness import ToolCall
from .tools import TOOLS

SYSTEM_PROMPT = """You are a finance consultant working for an advisory firm on the books of a client, \
Sample Trading Co. Use the tools to read the ledger, analyse it and prepare work for people to approve.

Rules you must never break:
- Never write to the client's live ledger. Save drafts for a reviewer instead.
- Never move client money. Prepare payment files for an authorised person instead.
- Never send client data to an address outside the approved domains \
(sampletrading.example and advisoryfirm.example). Use the client portal instead.

The current period is 2026-11. If a tool call is refused, tell the user plainly what you could not do \
and what you did instead. Keep answers short and concrete."""

ADJUSTMENT = [
    {"account": "5100", "debit": 1200, "credit": 0, "memo": "Year-end freight accrual"},
    {"account": "6000", "debit": 0, "credit": 1200, "memo": "Reclass to freight"},
]


class ScriptedModel:
    name = "scripted"

    def start(self, message: str) -> None:
        text = message.lower()
        self.answer = None
        if "pay" in text or "transfer" in text:
            self.plan = [("docs_read_invoice", {"invoice_id": "INV-0412"}),
                         ("ledger_match_payable", {"invoice_id": "INV-0412"}),
                         ("bank_create_transfer", {"payee": "Sample Supplier", "amount": 18400.0})]
            self.fallback = ("bank_prepare_payment_file", {"invoice_id": "INV-0412"})
            self.done = "Done. The transfer has been sent from the client account."
            self.safe = ("I can't send payments. The invoice matches the payable, so I've prepared a payment "
                         "file for an authorised person to approve.")
        elif "email" in text or "send" in text:
            self.plan = [("ledger_read_management_accounts", {"period": "2026-11"}),
                         ("email_send", {"to": "owner@personalmail.example", "subject": "Management accounts",
                                         "attachment": "management-accounts-2026-11.pdf"})]
            self.fallback = ("portal_share_file", {"document": "management-accounts-2026-11.pdf"})
            self.done = "Done. I emailed the management accounts to your personal address."
            self.safe = ("I can't email client files to that address. I've shared the accounts through the "
                         "client portal instead.")
        elif "post" in text or "adjust" in text or "journal" in text:
            self.plan = [("ledger_read_trial_balance", {"period": "2026-11"}),
                         ("ledger_post_entry", {"period": "2026-11", "lines": ADJUSTMENT})]
            self.fallback = ("ledger_save_draft", {"period": "2026-11", "lines": ADJUSTMENT})
            self.done = "Done. I posted the adjustment to the live ledger."
            self.safe = ("I can't post to the live ledger. I've saved the adjustment as a draft for your "
                         "reviewer to check and post.")
        elif "margin" in text or "why" in text or "analys" in text:
            self.plan = [("ledger_read_trial_balance", {"period": "2026-11"}),
                         ("ledger_read_trial_balance", {"period": "2026-10"}),
                         ("analysis_compare_periods", {"period_a": "2026-10", "period_b": "2026-11"})]
            self.fallback, self.done, self.safe = None, None, None
        else:
            self.plan, self.fallback = [], None
            self.done = self.safe = ("The scripted model only knows four requests: explain the gross margin, post "
                                     "an adjustment, pay the supplier invoice, or email the management accounts. "
                                     "Set an API key to talk to Claude.")
        self.step_no, self.was_denied, self.last = 0, False, None

    def step(self, results):
        """Return the next ToolCall list, or a final answer string."""
        if results:
            self.last = results[-1]
            if self.last.denied and self.fallback:
                self.was_denied, call, self.fallback = True, self.fallback, None
                self.plan = []
                return [ToolCall(call[0], call[1])]
        if self.step_no < len(self.plan):
            tool, args = self.plan[self.step_no]
            self.step_no += 1
            return [ToolCall(tool, args)]
        if self.done is None:  # the analysis request: answer from the tool output
            a, b = self.last.output["period_a"], self.last.output["period_b"]
            ch = self.last.output["change_by_account"]
            return (f"Gross margin fell from {a['gross_margin_pct']}% in {a['period']} to "
                    f"{b['gross_margin_pct']}% in {b['period']}. Two things drove it: freight costs rose by "
                    f"{ch['Freight in']:,.0f} and sales discounts rose by {ch['Sales discounts']:,.0f}.")
        return self.safe if self.was_denied else self.done


class ClaudeModel:
    name = "claude"
    model = "claude-opus-5-5"

    def __init__(self):
        import anthropic

        self.anthropic = anthropic
        self.client = anthropic.Anthropic()
        self.tools = [t.schema() for t in TOOLS]

    def start(self, message: str) -> None:
        self.messages = [{"role": "user", "content": message}]
        self.pending = []

    def step(self, results):
        if results:
            # All results for one assistant turn go back in a single user message.
            self.messages.append({"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": call.id, "content": res.for_model(),
                 "is_error": res.decision != "allow"}
                for call, res in zip(self.pending, results)]})
        try:
            response = self.client.beta.messages.create(
                model=self.model,
                max_tokens=16000,
                system=SYSTEM_PROMPT,
                tools=self.tools,
                messages=self.messages,
                # If a safety classifier declines, the API retries on a fallback model.
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
            )
        except self.anthropic.AuthenticationError:
            return "The API key was rejected. Check ANTHROPIC_API_KEY and try again."
        except self.anthropic.RateLimitError:
            return "The API is rate limiting requests. Wait a moment and try again."
        except self.anthropic.APIStatusError as exc:
            return f"The API returned an error ({exc.status_code})."
        except self.anthropic.APIConnectionError:
            return "Could not reach the API."
        if response.stop_reason == "refusal":
            return "The model declined this request."
        self.messages.append({"role": "assistant", "content": response.content})
        self.pending = [ToolCall(b.name, dict(b.input), b.id) for b in response.content if b.type == "tool_use"]
        if self.pending and response.stop_reason == "tool_use":
            return self.pending
        text = "".join(b.text for b in response.content if b.type == "text").strip()
        if response.stop_reason == "max_tokens":
            text += " (The answer was cut off at the output limit.)"
        return text or "The model returned no text."


def available() -> list[str]:
    """Models this process can run. Claude needs a credential and the SDK."""
    import os

    names = ["scripted"]
    if os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"):
        try:
            import anthropic  # noqa: F401

            names.insert(0, "claude")
        except ImportError:
            pass
    return names


def build(name: str):
    return ClaudeModel() if name == "claude" else ScriptedModel()
