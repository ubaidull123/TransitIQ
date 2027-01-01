"""Offline demonstration of tool calling. No model weights or network access."""

import json
from uuid import uuid4

from langchain.messages import AIMessage, ToolMessage
from langchain_core.language_models import BaseChatModel
from langchain_core.outputs import ChatGeneration, ChatResult


class DemoModel(BaseChatModel):
    @property
    def _llm_type(self):
        return "transitiq-demo"

    def bind_tools(self, tools, **kwargs):
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        if isinstance(messages[-1], ToolMessage):
            reply = AIMessage(content="Demo analysis recorded.")
        else:
            case = json.loads(messages[0].content.split(
                "Current persisted shipment case:\n", 1
            )[1])
            customs = "customs" in case["raw_text"].lower()
            args = {
                "exception_type": "customs_hold" if customs else "manual_review",
                "severity": "high" if customs else "medium",
                "missing_information": ["Clearance ETA" if customs else "Updated ETA"],
                "recommended_actions": [
                    "Confirm required documents with the broker" if customs
                    else "Review the latest carrier update"
                ],
            }
            reply = AIMessage(content="", tool_calls=[{
                "name": "analyze_case", "args": args, "id": uuid4().hex,
            }])
        return ChatResult(generations=[ChatGeneration(message=reply)])
